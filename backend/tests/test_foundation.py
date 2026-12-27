from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app
from tests.http_client import open_client

HEALTH = "/api/v1/health"
ORIGIN = "http://127.0.0.1:5173"


@pytest.mark.anyio
async def test_r15_liveness_and_dependency_readiness() -> None:
    async with open_client(create_app(Settings())) as client:
        live = await client.get(HEALTH)
        ready = await client.get(f"{HEALTH}/ready")
    assert live.status_code == 200
    assert live.json() == {"status": "ok"}
    assert ready.status_code == 503
    assert ready.json() == {"status": "not_ready"}
    assert ready.headers["cache-control"] == "no-store"


@pytest.mark.anyio
async def test_r15_openapi_version_and_paths() -> None:
    async with open_client(create_app(Settings())) as client:
        schema = (await client.get("/openapi.json")).json()
        assert schema["info"]["title"] == "BeyondCode API"
        assert {
            HEALTH,
            f"{HEALTH}/ready",
            "/api/v1/me",
            "/api/v1/onboarding",
            "/api/v1/settings/previews",
            "/api/v1/today",
            "/api/v1/reminders",
            "/api/v1/habits",
            "/api/v1/work-notes",
            "/api/v1/mode",
        } <= set(schema["paths"])
        assert set(schema["paths"][f"{HEALTH}/ready"]["get"]["responses"]) == {"200", "503"}
        assert (await client.get("/docs")).status_code == 200
        assert (await client.get("/health")).status_code == 404


def test_r15_dotenv_and_environment_precedence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "BEYONDCODE_ENVIRONMENT=development\n"
        'BEYONDCODE_ALLOWED_ORIGINS=["http://127.0.0.1:5173"]\n',
        encoding="utf-8",
    )
    assert Settings().allowed_origins == (ORIGIN,)
    monkeypatch.setenv("BEYONDCODE_ENVIRONMENT", "testing")
    monkeypatch.setenv("BEYONDCODE_ALLOWED_ORIGINS", '["https://app.example.test"]')
    settings = Settings()
    assert settings.environment == "testing"
    assert settings.allowed_origins == ("https://app.example.test",)


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "null",
        "https://user:password@example.test",
        "https://example.test/path",
        "https://example.test?value=1",
        "https://example.test:99999",
        "file://example.test",
    ],
)
def test_r15_reject_non_origins(origin: str) -> None:
    with pytest.raises(ValidationError):
        Settings(allowed_origins=(origin,))


@pytest.mark.anyio
async def test_r15_production_rejects_http_and_allows_same_origin() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="production", allowed_origins=(ORIGIN,))
    assert Settings(environment="production").allowed_origins == ()
    production = Settings(environment="production", allowed_origins=("https://app.example.test",))
    async with open_client(create_app(production)) as client:
        assert (await client.get("/docs")).status_code == 404
        assert (await client.get("/openapi.json")).status_code == 404


@pytest.mark.parametrize(
    ("name", "value"),
    [("BEYONDCODE_ENVIRONMENT", "canary-config"), ("BEYONDCODE_ALLOWED_ORIGINS", "canary-config")],
)
def test_r15_invalid_startup_settings_fail_safely(
    name: str, value: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(RuntimeError, match="Invalid BeyondCode configuration") as error:
        create_app()
    assert value not in str(error.value)
    assert error.value.__suppress_context__


@pytest.mark.anyio
async def test_r15_cors_allows_configured_origin_only() -> None:
    async with open_client(create_app(Settings(allowed_origins=(ORIGIN,)))) as client:
        preflight = {
            "Origin": ORIGIN,
            "Access-Control-Request-Method": "GET",
        }
        allowed = await client.options(HEALTH, headers=preflight)
        assert allowed.status_code == 200
        assert allowed.headers["access-control-allow-origin"] == ORIGIN
        assert "access-control-allow-credentials" not in allowed.headers
        assert "x-request-id" in allowed.headers
        preflight["Origin"] = "https://unlisted.example.test"
        denied = await client.options(HEALTH, headers=preflight)
        assert denied.status_code == 400
        assert "access-control-allow-origin" not in denied.headers
        actual = await client.get(HEALTH, headers={"Origin": ORIGIN})
        assert actual.headers["access-control-allow-origin"] == ORIGIN
        assert "x-request-id" in actual.headers["access-control-expose-headers"].lower()
