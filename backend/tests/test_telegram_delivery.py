import json
from http.client import HTTPException
from typing import NamedTuple

import pytest

from app.modules.delivery import TelegramSender


class Reply(NamedTuple):
    status: int
    body: object

    def read(self, limit: int) -> bytes:
        assert limit == 32769
        return self.body if isinstance(self.body, bytes) else json.dumps(self.body).encode()


@pytest.mark.parametrize(
    ("reply", "outcome", "code", "retry"),
    [
        (Reply(200, {"ok": True, "result": {"message_id": 7}}), "accepted", None, 0),
        (
            Reply(429, {"parameters": {"retry_after": 300}}),
            "transient",
            "provider_rate_limited",
            300,
        ),
        (Reply(429, {"parameters": []}), "transient", "provider_rate_limited", 0),
        (Reply(403, {"ok": False}), "permanent", "provider_rejected", 0),
        (Reply(503, {}), "transient", "provider_unavailable", 0),
        (Reply(200, b"x" * 32769), "unknown", "invalid_provider_response", 0),
        (Reply(200, []), "unknown", "invalid_provider_response", 0),
        (Reply(200, {"ok": False}), "unknown", "invalid_provider_response", 0),
        (Reply(200, b"invalid"), "unknown", "provider_response_unknown", 0),
        (HTTPException(), "unknown", "provider_response_unknown", 0),
    ],
)
def test_r04_telegram_adapter_redacts_and_classifies(
    monkeypatch: pytest.MonkeyPatch,
    reply: Reply | HTTPException,
    outcome: str,
    code: str | None,
    retry: int,
) -> None:
    closed = []

    class Connection:
        def __init__(self, host: str, timeout: int) -> None:
            assert (host, timeout) == ("api.telegram.org", 8)

        def request(self, method: str, path: str, body: bytes, headers: dict[str, str]) -> None:
            assert (method, path, headers["Content-Type"]) == (
                "POST",
                "/botfixture/sendMessage",
                "application/json",
            )
            assert json.loads(body)["text"] == "Reminder\n\nhttps://example.invalid"

        def getresponse(self) -> Reply:
            if isinstance(reply, HTTPException):
                raise reply
            return reply

        def close(self) -> None:
            closed.append(True)

    monkeypatch.setattr("app.modules.delivery.HTTPSConnection", Connection)
    result = TelegramSender("fixture", "https://example.invalid").send("29", "Reminder")
    assert (result.outcome, result.error, result.retry_after) == (outcome, code, retry)
    assert closed == [True]


@pytest.mark.parametrize(
    "values",
    [
        {"telegram_bot_token": "invalid"},
        {"telegram_bot_username": "bad/name"},
        {"telegram_webhook_secret": "short"},
        {"telegram_app_url": "http://example.invalid"},
    ],
)
def test_r04_invalid_telegram_settings(values: dict[str, str]) -> None:
    from pydantic import ValidationError

    from app.core.config import Settings

    with pytest.raises(ValidationError):
        Settings.model_validate(values)


def test_r04_worker_refuses_incomplete_runtime_configuration() -> None:
    from app.worker import main

    with pytest.raises(SystemExit, match="worker database"):
        main()
