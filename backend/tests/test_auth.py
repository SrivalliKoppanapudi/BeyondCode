from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from jwt.exceptions import PyJWKClientConnectionError
from pydantic import ValidationError
from starlette.exceptions import HTTPException

from app.core.auth import SupabaseAuth
from app.core.config import Settings
from app.main import create_app
from tests.http_client import open_client

PROJECT = "https://test-project.supabase.co"


@pytest.fixture
def signing_key() -> ec.EllipticCurvePrivateKey:
    return ec.generate_private_key(ec.SECP256R1())


@pytest.fixture
def verifier(
    signing_key: ec.EllipticCurvePrivateKey, monkeypatch: pytest.MonkeyPatch
) -> SupabaseAuth:
    verifier = SupabaseAuth(PROJECT)
    raw_key = jwt.algorithms.ECAlgorithm.to_jwk(signing_key.public_key(), as_dict=True)
    key = jwt.PyJWK({**raw_key, "kid": "test-key", "alg": "ES256"})
    monkeypatch.setattr(verifier.keys, "get_signing_keys", lambda refresh=False: [key])
    return verifier


def claims() -> dict[str, object]:
    now = datetime.now(UTC)
    return {
        "sub": str(uuid4()),
        "iss": f"{PROJECT}/auth/v1",
        "aud": "authenticated",
        "role": "authenticated",
        "iat": now,
        "exp": now + timedelta(minutes=5),
    }


def test_r01_accepts_verified_subject(
    verifier: SupabaseAuth, signing_key: ec.EllipticCurvePrivateKey
) -> None:
    data = claims()
    token = jwt.encode(data, signing_key, algorithm="ES256", headers={"kid": "test-key"})
    assert str(verifier.verify(token)) == data["sub"]


@pytest.mark.parametrize(
    ("claim", "value"),
    [
        ("iss", "https://other.example/auth/v1"),
        ("aud", "another"),
        ("sub", "invalid"),
        ("sub", "00000000-0000-0000-0000-000000000000"),
        ("role", "service_role"),
        ("exp", 1),
    ],
)
def test_r01_rejects_invalid_claims(
    verifier: SupabaseAuth, signing_key: ec.EllipticCurvePrivateKey, claim: str, value: object
) -> None:
    token = jwt.encode(
        claims() | {claim: value}, signing_key, algorithm="ES256", headers={"kid": "test-key"}
    )
    with pytest.raises(HTTPException) as error:
        verifier.verify(token)
    assert error.value.status_code == 401


def test_r01_rejects_wrong_key_missing_exp_and_untrusted_algorithm(
    verifier: SupabaseAuth, signing_key: ec.EllipticCurvePrivateKey
) -> None:
    wrong_key = ec.generate_private_key(ec.SECP256R1())
    missing_exp = claims()
    del missing_exp["exp"]
    for token in (
        jwt.encode(claims(), wrong_key, algorithm="ES256", headers={"kid": "test-key"}),
        jwt.encode(missing_exp, signing_key, algorithm="ES256", headers={"kid": "test-key"}),
        jwt.encode(claims(), signing_key, algorithm="ES256", headers={"kid": "missing"}),
        jwt.encode(claims(), signing_key, algorithm="ES256"),
        jwt.encode(claims(), "synthetic-test-secret".ljust(32), algorithm="HS256"),
        "not-a-token",
        "a" * 8193,
    ):
        with pytest.raises(HTTPException) as error:
            verifier.verify(token)
        assert error.value.status_code == 401


def test_r01_key_service_failure_is_temporary(
    verifier: SupabaseAuth, signing_key: ec.EllipticCurvePrivateKey, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unavailable() -> None:
        raise PyJWKClientConnectionError("synthetic-private-message")

    monkeypatch.setattr(verifier.keys, "get_signing_keys", unavailable)
    token = jwt.encode(claims(), signing_key, algorithm="ES256", headers={"kid": "test-key"})
    with pytest.raises(HTTPException) as error:
        verifier.verify(token)
    assert error.value.status_code == 503
    assert "synthetic-private-message" not in str(error.value)


@pytest.mark.anyio
async def test_r01_missing_settings_fail_closed(
    verifier: SupabaseAuth, signing_key: ec.EllipticCurvePrivateKey
) -> None:
    token = jwt.encode(claims(), signing_key, algorithm="ES256", headers={"kid": "test-key"})
    headers = {"Authorization": f"Bearer {token}"}
    app = create_app(Settings())
    async with open_client(app) as client:
        assert (await client.get("/api/v1/me", headers=headers)).status_code == 503
        app.state.auth = verifier
        assert (await client.get("/api/v1/me", headers=headers)).status_code == 503


@pytest.mark.parametrize(
    ("environment", "url", "supabase_url"),
    [
        ("development", "not-a-dsn", None),
        ("development", "sqlite:///local.sqlite", None),
        ("production", "postgresql+psycopg://user@localhost/postgres?sslmode=require", None),
        ("production", "postgresql+psycopg://user@localhost/postgres?sslmode=verify-full", None),
        ("development", None, "http://localhost"),
    ],
)
def test_r01_rejects_unsafe_connection_configuration(
    environment: str, url: str | None, supabase_url: str | None
) -> None:
    with pytest.raises(ValidationError):
        Settings.model_validate(
            {
                "environment": environment,
                "database_url": url,
                "supabase_url": supabase_url,
            }
        )
