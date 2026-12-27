"""R12–R14 real MiniLM and pgvector. Use only synthetic text."""

from datetime import UTC, datetime

import pytest
from sqlalchemy.engine import URL

from app.db.session import Database
from app.modules.embeddings import encoder
from app.modules.search import Query, search
from tests.http_client import open_client
from tests.test_core_postgres import application, idempotent, onboard
from tests.test_postgres_profiles import Owners
from tests.test_postgres_profiles import api_database as api_database
from tests.test_postgres_profiles import owners as owners


@pytest.mark.postgres
@pytest.mark.anyio
async def test_search(
    postgres: tuple[URL, URL],
    api_database: Database,
    owners: Owners,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app, (first, second) = application(postgres, monkeypatch, owners)
    async with open_client(app) as c:
        await onboard(c, first)
        await onboard(c, second)
        url = "/api/v1/work-notes"
        body = {
            "body": "Optimized PostgreSQL queries with a database index",
            "occurred_at": datetime.now(UTC).isoformat(),
        }
        saved = (await c.post(url, headers=idempotent(first), json=body)).json()["id"]
        await c.post(
            url,
            headers=idempotent(first),
            json=body | {"body": "Designed a mobile navigation menu"},
        )
        q = Query(query="SQL database performance")
        results = search(api_database, owners["first"], "note", q)
        assert str(results[0]["source_id"]) == saved
        assert search(api_database, owners["second"], "note", q) == []
        assert (
            await c.patch(
                url + "/" + saved,
                headers=first,
                json={"expected_version": 1, "body": "Chose purple icons"},
            )
        ).status_code == 200
        assert not any(
            str(x["source_id"]) == saved for x in search(api_database, owners["first"], "note", q)
        )
        await c.patch(
            "/api/v1/me",
            headers=first,
            json={
                "expected_version": 1,
                "changes": {"memory_consent": True, "memory_retrieval_enabled": True},
            },
        )
        memory = (
            await c.post(
                "/api/v1/memories",
                headers=idempotent(first),
                json={"confirmed": True, "content": "Practice guitar after dinner"},
            )
        ).json()
        question = Query(query="guitar practice")
        assert (
            search(api_database, owners["first"], "memory", question)[0]["excerpt"]
            == memory["content"]
        )
        await c.delete("/api/v1/memories/" + memory["id"] + "?expected_version=1", headers=first)
        assert search(api_database, owners["first"], "memory", question) == []
        assert (
            search(
                api_database, owners["second"], "resource", Query(query="learn python programming")
            )[0]["url"]
            == "https://docs.python.org/3/tutorial/"
        )
        assert len(encoder()("testing " * 420)) >= 3
