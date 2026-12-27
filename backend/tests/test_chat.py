"""R03 real graph, fake generation and restricted database writes."""

from datetime import UTC, datetime
from unittest.mock import Mock

import httpx
import pytest
from pydantic import SecretStr
from sqlalchemy.engine import URL

from app.api import assistant
from app.core.errors import ApplicationError
from app.modules.assistant import groq
from tests.http_client import open_client
from tests.test_core_postgres import application, idempotent, onboard
from tests.test_postgres_profiles import Owners
from tests.test_postgres_profiles import owners as owners


@pytest.mark.postgres
@pytest.mark.anyio
async def test_r03_tools(
    postgres: tuple[URL, URL], owners: Owners, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, (first, second) = application(postgres, monkeypatch, owners)
    app.state.settings = app.state.settings.model_copy(
        update={"groq_api_key": SecretStr("test"), "groq_model": "fixture"}
    )
    provider = Mock()
    monkeypatch.setattr(assistant, "groq", provider)
    async with open_client(app) as c:
        await onboard(c, first)
        await onboard(c, second)
        url = "/api/v1/assistant/messages"
        payload = {"message": "Remind me once tomorrow at 10 PM to soak almonds"}
        assert (await c.post(url, headers=idempotent(first), json=payload)).status_code == 403
        provider.assert_not_called()
        await c.patch(
            "/api/v1/me",
            headers=first,
            json={"expected_version": 1, "changes": {"ai_consent": True}},
        )
        provider.return_value = '{"tool":"reminder","title":"soak almonds","clock":"22:00","day":"tomorrow","repeat":"once"}'
        draft = await c.post(url, headers=idempotent(first), json=payload)
        assert draft.status_code == 200, draft.text
        assert (await c.get("/api/v1/reminders", headers=first)).json()["items"] == []
        confirm = {"action_id": draft.json()["action_id"]}
        assert (
            await c.post("/api/v1/reminders", headers=idempotent(second), json=confirm)
        ).status_code == 404
        assert (
            await c.post("/api/v1/reminders", headers=idempotent(first), json=confirm)
        ).status_code == 201
        for raw, status in [
            ('{"tool":"water"}', "needs_clarification"),
            ('{"tool":"journal","title":"not present"}', "needs_clarification"),
            ('{"tool":"memory","title":"soak almonds"}', "memory"),
            ('{"tool":"clarify"}', "needs_clarification"),
        ]:
            assistant.recent.clear()
            provider.return_value = raw
            response = await c.post(url, headers=idempotent(first), json=payload)
            assert response.json()["status"] == status
        assert (await c.post(url, headers=idempotent(first), json=payload)).status_code == 429


def test_r03_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    transport = Mock()
    client = httpx.Client
    monkeypatch.setattr(
        httpx, "Client", lambda **kw: client(transport=httpx.MockTransport(transport), **kw)
    )
    now = datetime.now(UTC)
    transport.side_effect = [
        httpx.Response(429),
        httpx.Response(200, json={"data": []}),
        httpx.Response(200, json={"data": [{"id": "fixture"}]}),
        httpx.Response(429),
    ]
    for status in (429, 503, 429):
        with pytest.raises(ApplicationError) as failure:
            groq("hello", "fixture", "test", now)
        assert failure.value.status == status
    transport.side_effect = [
        httpx.Response(200, json={"data": [{"id": "fixture"}]}),
        httpx.Response(200, json={"choices": [{"message": {"content": "reply"}}]}),
    ]
    assert groq("hello", "fixture", "test", now) == "reply"
