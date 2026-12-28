import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import TypedDict
from uuid import UUID, uuid4

import jwt
import psycopg
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.engine import URL

from app.core.auth import SupabaseAuth
from app.core.config import Settings
from app.db.session import Database
from app.main import create_app
from app.modules.retrieval import rank
from tests.http_client import open_client
from tests.postgres import dsn

pytestmark = pytest.mark.postgres
PROJECT = "https://disposable-project.supabase.co"
ONBOARD = {
    "timezone": "Asia/Kolkata",
    "work_days": [0, 1, 2, 3, 4],
    "work_start": "09:00",
    "work_end": "18:00",
    "bedtime": "23:30",
    "ai_consent": False,
    "journal_indexing_enabled": True,
    "indexing_consent": True,
    "habits": [{"kind": "hydration", "title": "Water", "target_ml": 1400, "serving_ml": 200}],
}


class Owners(TypedDict):
    first: UUID
    second: UUID


@pytest.fixture
def owners(postgres: tuple[URL, URL]) -> Owners:
    owner = Owners(first=uuid4(), second=uuid4())
    with psycopg.connect(dsn(postgres[0])) as conn:
        conn.execute("INSERT INTO auth.users VALUES (%s), (%s)", (owner["first"], owner["second"]))
    return owner


@pytest.fixture
def api_database(postgres: tuple[URL, URL]) -> Iterator[Database]:
    db = Database(postgres[1].render_as_string(hide_password=False), pool_size=1)
    try:
        yield db
    finally:
        db.engine.dispose()


def token(owner: UUID, key: ec.EllipticCurvePrivateKey) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": str(owner),
            "iss": f"{PROJECT}/auth/v1",
            "aud": "authenticated",
            "role": "authenticated",
            "iat": now,
            "exp": now + timedelta(minutes=5),
        },
        key,
        algorithm="ES256",
        headers={"kid": "test-key"},
    )


@pytest.mark.anyio
async def test_r01_onboarding_idempotency_settings_and_cross_user_denial(
    postgres: tuple[URL, URL],
    owners: Owners,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = create_app(
        Settings(
            environment="testing",
            supabase_url=PROJECT,
            database_url=SecretStr(postgres[1].render_as_string(hide_password=False)),
        )
    )
    key = ec.generate_private_key(ec.SECP256R1())
    raw = jwt.algorithms.ECAlgorithm.to_jwk(key.public_key(), as_dict=True)
    public = jwt.PyJWK({**raw, "kid": "test-key", "alg": "ES256"})
    monkeypatch.setattr(SupabaseAuth, "_resolve_key", lambda self, kid, algorithm: public)
    first = {"Authorization": f"Bearer {token(owners['first'], key)}"}
    second = {"Authorization": f"Bearer {token(owners['second'], key)}"}
    create_headers = {**first, "Idempotency-Key": str(uuid4())}
    async with open_client(app) as client:
        assert (await client.get("/api/v1/health/ready")).json() == {"status": "ready"}
        missing = await client.get("/api/v1/me")
        assert missing.status_code == 401 and missing.headers["www-authenticate"] == "Bearer"
        assert (await client.get("/api/v1/me", headers=first)).status_code == 404
        invalid = await client.post(
            "/api/v1/onboarding",
            headers=create_headers,
            json={**ONBOARD, "user_id": str(owners["second"])},
        )
        assert invalid.status_code == 422
        created, replay = await asyncio.gather(
            client.post("/api/v1/onboarding", headers=create_headers, json=ONBOARD),
            client.post("/api/v1/onboarding", headers=create_headers, json=ONBOARD),
        )
        assert created.status_code == 201, created.text
        assert created.json()["profile"]["preferences_version"] == 1
        assert created.json()["profile"]["work_start"] == "09:00"
        assert created.json()["plan"]["items"] == []
        assert replay.status_code == 201
        assert replay.json() == created.json()
        conflict = await client.post(
            "/api/v1/onboarding", headers=create_headers, json={**ONBOARD, "interests": ["changed"]}
        )
        assert conflict.json()["error"]["code"] == "idempotency_conflict"
        assert (await client.get("/api/v1/me", headers=second)).status_code == 404
        second_created = await client.post(
            "/api/v1/onboarding",
            headers={**second, "Idempotency-Key": str(uuid4())},
            json={**ONBOARD, "habits": []},
        )
        assert second_created.status_code == 201
        missing_subject = await client.post(
            "/api/v1/onboarding",
            headers={
                "Authorization": f"Bearer {token(uuid4(), key)}",
                "Idempotency-Key": str(uuid4()),
            },
            json=ONBOARD,
        )
        assert missing_subject.status_code == 401
        duplicate = await client.post(
            "/api/v1/onboarding", headers={**first, "Idempotency-Key": str(uuid4())}, json=ONBOARD
        )
        assert duplicate.json()["error"]["code"] == "already_onboarded"

        change = {"expected_version": 1, "changes": {"bedtime": "22:00"}}
        without_preview = await client.patch("/api/v1/me", headers=first, json=change)
        assert without_preview.json()["error"]["code"] == "preview_required"
        preview_headers = {**first, "Idempotency-Key": str(uuid4())}
        preview = await client.post(
            "/api/v1/settings/previews", headers=preview_headers, json=change
        )
        assert preview.status_code == 200, preview.text
        assert preview.json()["changes"] == {"bedtime": "22:00"}
        replay_preview = await client.post(
            "/api/v1/settings/previews", headers=preview_headers, json=change
        )
        assert replay_preview.json() == preview.json()
        request = {**change, "preview_id": preview.json()["preview_id"]}
        denied = await client.patch("/api/v1/me", headers=second, json=request)
        assert denied.json()["error"]["code"] == "stale_preview"
        changed = await client.patch("/api/v1/me", headers=first, json=request)
        assert changed.status_code == 200, changed.text
        assert changed.json()["bedtime"] == "22:00" and changed.json()["preferences_version"] == 2
        stale = await client.patch("/api/v1/me", headers=first, json=request)
        assert stale.json()["error"]["code"] == "stale_version"
        second_profile = await client.get("/api/v1/me", headers=second)
        assert second_profile.json()["bedtime"] == "23:30"
        with psycopg.connect(dsn(postgres[0])) as conn:
            conn.execute(
                """
                INSERT INTO beyondcode.reminder_definitions
                (user_id,title,category,recurrence,once_at)
                VALUES (%s,'synthetic reminder','personal','once',now()+interval '1 day')
            """,
                (owners["first"],),
            )
            note_id = uuid4()
            conn.execute(
                """
                INSERT INTO beyondcode.work_notes
                (id,user_id,body,occurred_at,local_date,timezone_at_log)
                VALUES (%s,%s,'fixture note',now(),current_date,'UTC')
            """,
                (note_id, owners["first"]),
            )
            conn.execute(
                """
                INSERT INTO beyondcode.embedding_jobs
                (user_id,scope,source_type,note_id,model_revision,next_attempt_at)
                VALUES (%s,'private','note',%s,'test-encoder',now())
            """,
                (owners["first"], note_id),
            )
        blocked_change = {"expected_version": 2, "changes": {"bedtime": "21:00"}}
        blocked = await client.post(
            "/api/v1/settings/previews",
            headers={**first, "Idempotency-Key": str(uuid4())},
            json=blocked_change,
        )
        assert blocked.status_code == 200 and blocked.json()["conflicts"] == []
        refused = await client.patch(
            "/api/v1/me",
            headers=first,
            json={
                **blocked_change,
                "preview_id": blocked.json()["preview_id"],
            },
        )
        assert refused.status_code == 200 and refused.json()["preferences_version"] == 3
        missing_consent = await client.patch(
            "/api/v1/me",
            headers=first,
            json={
                "expected_version": 3,
                "changes": {"memory_retrieval_enabled": True},
            },
        )
        assert missing_consent.json()["error"]["code"] == "consent_required"
        settings = await client.patch(
            "/api/v1/me",
            headers=first,
            json={
                "expected_version": 3,
                "changes": {"interests": ["Databases"], "indexing_consent": False},
            },
        )
        assert settings.status_code == 200, settings.text
        assert settings.json()["interests"] == ["Databases"]
        assert not settings.json()["journal_indexing_enabled"]
        assert settings.json()["indexing_consent_at"] is None
    with psycopg.connect(dsn(postgres[0])) as conn:
        assert conn.execute(
            "SELECT count(*) FROM beyondcode.profiles WHERE id = %s", (owners["first"],)
        ).fetchone() == (1,)
        assert conn.execute(
            "SELECT count(*) FROM beyondcode.habits WHERE user_id = %s", (owners["first"],)
        ).fetchone() == (1,)
        assert conn.execute(
            "SELECT count(*) FROM beyondcode.embedding_jobs WHERE user_id = %s", (owners["first"],)
        ).fetchone() == (0,)


def test_r01_r12_migrations_constraints_pool_context_and_rollback(
    postgres: tuple[URL, URL],
    owners: Owners,
    api_database: Database,
) -> None:
    first, second = owners["first"], owners["second"]
    with psycopg.connect(dsn(postgres[0])) as admin:
        assert admin.execute("SELECT extname FROM pg_extension WHERE extname = 'vector'").fetchone()
        assert admin.execute(
            "SELECT count(*) FROM pg_tables WHERE schemaname='beyondcode' AND rowsecurity"
        ).fetchone() == (21,)
        for owner in (first, second):
            admin.execute(
                """
                INSERT INTO beyondcode.profiles (id, timezone, work_days, work_start, work_end,
                    bedtime, journal_indexing_enabled, indexing_consent_at)
                VALUES (%s, 'UTC', ARRAY[0,1], '09:00', '18:00', '23:00', true, now())
            """,
                (owner,),
            )
        vector = "[" + ",".join(["1"] + ["0"] * 383) + "]"
        note = uuid4()
        admin.execute(
            """
            INSERT INTO beyondcode.work_notes (id,user_id,body,occurred_at,local_date,timezone_at_log)
            VALUES (%s,%s,'fixture note',now(),current_date,'UTC')
        """,
            (note, first),
        )
        chunk_sql = """
            INSERT INTO beyondcode.retrieval_chunks
              (scope,user_id,source_type,note_id,chunk_index,content,content_hash,embedding,model_revision)
            VALUES ('private',%s,'note',%s,0,'fixture excerpt','fixture',
                    CAST(%s AS extensions.vector),'test-encoder')
        """
        with pytest.raises(psycopg.errors.ForeignKeyViolation), admin.transaction():
            admin.execute(chunk_sql, (second, note, vector))
        with pytest.raises(psycopg.errors.DataException), admin.transaction():
            admin.execute(chunk_sql, (first, note, "[1,0]"))
        admin.execute(chunk_sql, (first, note, vector))
        assert admin.execute("""
            SELECT has_schema_privilege('anon', 'beyondcode', 'USAGE'),
                   has_table_privilege('authenticated', 'beyondcode.profiles', 'SELECT'),
                   has_table_privilege('beyondcode_api', 'auth.users', 'SELECT')
        """).fetchone() == (False, False, False)
    assert api_database.ready()
    assert api_database.ready()  # Cached capability check.
    query = [1.0] + [0.0] * 383
    assert rank(api_database, first, "note", query, "test-encoder")[0]["source_id"] == note
    assert rank(api_database, second, "note", query, "test-encoder") == []
    assert rank(api_database, first, "note", query, "different") == []
    with pytest.raises(ValueError):
        rank(api_database, first, "note", [1.0], "test-encoder")
    with api_database.transaction(first) as session:
        pid = session.scalar(text("SELECT pg_backend_pid()"))
        assert session.scalars(text("SELECT id FROM beyondcode.profiles")).all() == [first]
        assert (
            session.scalar(
                text("""
            SELECT embedding OPERATOR(extensions.<=>) CAST(:embedding AS extensions.vector)
            FROM beyondcode.retrieval_chunks WHERE scope='private'
        """),
                {"embedding": vector},
            )
            == 0
        )
        assert not session.scalars(
            text("""
            UPDATE beyondcode.profiles SET interests=ARRAY['forbidden']
            WHERE id=:id RETURNING id
        """),
            {"id": second},
        ).all()
    with api_database.engine.connect() as connection:
        assert connection.scalar(text("SELECT pg_backend_pid()")) == pid
        assert connection.scalar(text("SELECT beyondcode.request_owner()")) is None
        assert connection.scalar(text("SELECT count(*) FROM beyondcode.profiles")) == 0
    with (
        pytest.raises(RuntimeError, match="rollback sentinel"),
        api_database.transaction(first) as session,
    ):
        session.execute(text("UPDATE beyondcode.profiles SET interests=ARRAY['rollback']"))
        raise RuntimeError("rollback sentinel")
    with api_database.transaction(second) as session:
        assert session.scalar(text("SELECT pg_backend_pid()")) == pid
        assert session.scalars(text("SELECT id FROM beyondcode.profiles")).all() == [second]
        assert (
            session.scalar(
                text("SELECT count(*) FROM beyondcode.retrieval_chunks WHERE scope='private'")
            )
            == 0
        )
        assert (
            session.scalar(
                text("SELECT count(*) FROM beyondcode.retrieval_chunks WHERE scope='public'")
            )
            >= 2
        )
    with api_database.transaction(first) as session:
        assert session.scalar(text("SELECT interests FROM beyondcode.profiles")) == []
    with psycopg.connect(dsn(postgres[0])) as admin:
        admin.execute("UPDATE beyondcode.work_notes SET version=2 WHERE id=%s", (note,))
    assert rank(api_database, first, "note", query, "test-encoder") == []
    with api_database.transaction(first) as session:
        assert (
            session.scalar(
                text("SELECT count(*) FROM beyondcode.retrieval_chunks WHERE scope='private'")
            )
            == 0
        )
