"""Opt-in loopback demo. Run explicitly via pytest with TEST_POSTGRES_URL."""

from pathlib import Path
from uuid import uuid4

import jwt
import psycopg
import pytest
import uvicorn
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import Response
from fastapi.staticfiles import StaticFiles
from pydantic import SecretStr
from sqlalchemy.engine import URL
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core.auth import SupabaseAuth
from app.core.config import Settings
from app.main import create_app
from tests.postgres import dsn
from tests.test_postgres_profiles import PROJECT, token


@pytest.mark.postgres
def test_serve_local_demo(postgres: tuple[URL, URL], monkeypatch: pytest.MonkeyPatch) -> None:
    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    assert (dist / "index.html").is_file(), "Build the frontend first"
    owner = uuid4()
    with psycopg.connect(dsn(postgres[0])) as admin:
        admin.execute("INSERT INTO auth.users VALUES (%s)", (owner,))
    key = ec.generate_private_key(ec.SECP256R1())
    raw = jwt.algorithms.ECAlgorithm.to_jwk(key.public_key(), as_dict=True)
    public = jwt.PyJWK({**raw, "kid": "test-key", "alg": "ES256"})
    monkeypatch.setattr(SupabaseAuth, "_resolve_key", lambda _self, _kid, _alg: public)
    app = create_app(
        Settings(
            environment="testing",
            supabase_url=PROJECT,
            database_url=SecretStr(postgres[1].render_as_string(hide_password=False)),
        )
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])

    @app.get("/sandbox/session")
    def session(response: Response) -> dict[str, str]:
        response.headers["Cache-Control"] = "no-store"
        return {"token": token(owner, key)}

    app.mount("/", StaticFiles(directory=dist, html=True))
    uvicorn.run(app, host="127.0.0.1", port=8017, access_log=False)
