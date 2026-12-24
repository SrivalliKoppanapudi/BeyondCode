import json
from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from pytest import CaptureFixture

from app.core import observability
from app.core.config import Settings
from app.main import create_app
from tests.http_client import open_client

CANARY = "synthetic-private-payload"
ORIGIN = "http://127.0.0.1:5173"


class Payload(BaseModel):
    quantity: int


@pytest.mark.anyio
async def test_r15_unavailable_stdout_does_not_break_requests(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unavailable(*_args: object, **_kwargs: object) -> None:
        raise BrokenPipeError

    monkeypatch.setattr(observability, "print", unavailable, raising=False)
    async with open_client(create_app(Settings())) as client:
        response = await client.get("/api/v1/health")
        assert response.status_code == 200
        assert UUID(response.headers["x-request-id"]).version == 4


@pytest.mark.anyio
async def test_r15_http_and_validation_errors_are_correlated_and_redacted(
    capsys: CaptureFixture[str],
) -> None:
    app = create_app(Settings())

    @app.post("/test/{item_id}")
    async def validate(item_id: str, payload: Payload) -> None:
        raise HTTPException(401, detail=CANARY, headers={"WWW-Authenticate": "Bearer"})

    async with open_client(app) as client:
        invalid = await client.post(
            f"/test/{CANARY}?token={CANARY}",
            json={"quantity": CANARY},
            headers={
                "Authorization": f"Bearer {CANARY}",
                "Cookie": f"session={CANARY}",
                "X-Request-ID": CANARY,
            },
        )
        unauthorized = await client.post(f"/test/{CANARY}", json={"quantity": 1})
        missing = await client.get(f"/unknown/{CANARY}")
        method = await client.get(f"/test/{CANARY}")

    assert unauthorized.headers["www-authenticate"] == "Bearer"
    assert method.headers["allow"] == "POST"
    assert invalid.headers["x-request-id"] != unauthorized.headers["x-request-id"]
    output = capsys.readouterr()
    assert CANARY not in output.out + output.err
    events = [json.loads(line) for line in output.out.splitlines()]
    assert events[0]["event"] == "api_started"
    assert events[-1]["event"] == "api_stopped"
    for response, status, code, message, route in (
        (
            invalid,
            422,
            "validation_failed",
            "The request did not pass validation.",
            "/test/{item_id}",
        ),
        (unauthorized, 401, "invalid_token", "Authentication is required.", "/test/{item_id}"),
        (missing, 404, "not_found", "The resource was not found.", None),
        (method, 405, "method_not_allowed", "This method is not allowed.", "/test/{item_id}"),
    ):
        request_id = response.headers["x-request-id"]
        assert UUID(request_id).version == 4
        assert response.status_code == status
        assert CANARY not in response.text
        assert response.json()["error"] == {
            "code": code,
            "message": message,
            "fields": {},
            "request_id": request_id,
        }
        matching = [event for event in events if event.get("request_id") == request_id]
        assert len(matching) == 1
        event = matching[0]
        assert event["status"] == status
        assert event["error_code"] == code
        assert event.get("route_template") == route
        assert event["duration_ms"] >= 0


@pytest.mark.anyio
async def test_r15_internal_error_is_safe_and_keeps_cors(capsys: CaptureFixture[str]) -> None:
    app = create_app(Settings(allowed_origins=(ORIGIN,)))

    @app.get("/test-crash")
    async def crash() -> None:
        raise ValueError(CANARY)

    async with open_client(app) as client:
        response = await client.get("/test-crash", headers={"Origin": ORIGIN})
        assert (await client.get("/api/v1/health")).status_code == 200

    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == ORIGIN
    request_id = response.headers["x-request-id"]
    assert response.json() == {
        "error": {
            "code": "internal_error",
            "message": "An internal error occurred.",
            "fields": {},
            "request_id": request_id,
        }
    }
    output = capsys.readouterr()
    assert CANARY not in output.out + output.err
    event = next(
        event
        for line in output.out.splitlines()
        if (event := json.loads(line)).get("request_id") == request_id
    )
    assert event["status"] == 500
    assert event["error_code"] == "internal_error"


@pytest.mark.anyio
async def test_r15_late_error_preserves_response_boundary_and_redacts(
    capsys: CaptureFixture[str],
) -> None:
    app = create_app(Settings())

    @app.get("/test-stream")
    async def broken_stream() -> StreamingResponse:
        async def chunks() -> AsyncIterator[bytes]:
            yield b"first"
            raise RuntimeError(CANARY)

        return StreamingResponse(chunks())

    async with open_client(app) as client:
        with pytest.raises(RuntimeError, match=r"^HTTP response interrupted\.$"):
            await client.get("/test-stream")

    output = capsys.readouterr()
    assert CANARY not in output.out + output.err
    events = [json.loads(line) for line in output.out.splitlines()]
    assert events[1]["status"] == 200
    assert events[1]["error_code"] == "internal_error"
