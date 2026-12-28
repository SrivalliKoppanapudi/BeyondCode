"""R03 allowlisted tools with a deterministic provider."""

from datetime import UTC, datetime
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from app.core.errors import ApplicationError
from app.modules.assistant import Choice, interpret


def test_allowlist() -> None:
    with pytest.raises(ValidationError):
        Choice.model_validate({"tool": "sql", "statement": "untrusted"})
    with pytest.raises(ValidationError):
        Choice.model_validate({"tool": "water", "user_id": "other"})


def test_graph() -> None:
    now = datetime(2026, 12, 27, 15, tzinfo=UTC)
    provider = Mock(
        return_value='{"tool":"reminder","title":"Soak almonds","clock":"22:00","day":"today","repeat":"once"}'
    )
    result = interpret("Remind me once today at 10 pm to Soak almonds", now, provider)
    assert result.tool == "reminder" and result.clock == "22:00"
    provider.return_value = '{"tool":"reminder","title":"Soak almonds"}'
    assert interpret("Soak almonds", now, provider).tool == "clarify"
    provider.return_value = '{"tool":"raw"}'
    with pytest.raises(ApplicationError):
        interpret("invalid", now, provider)
    provider.side_effect = TimeoutError
    with pytest.raises(ApplicationError):
        interpret("timeout", now, provider)


@pytest.mark.parametrize(
    "message",
    [
        "Remind me to soak almonds at 10 PM",
        "Remind me once tomorrow at 10 PM to soak almonds",
        "Remind me once today at 10 AM to soak almonds",
    ],
)
def test_r03_model_cannot_supply_missing_or_conflicting_schedule(message: str) -> None:
    provider = Mock(
        return_value='{"tool":"reminder","title":"soak almonds","clock":"22:00","day":"today","repeat":"once"}'
    )
    assert interpret(message, datetime(2026, 12, 27, 15, tzinfo=UTC), provider).tool == "clarify"


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("Busy until 21:00 today", "plan"),
        ("Busy until 9 pm", "plan"),
        ("Busy until 9 pm tomorrow", "clarify"),
        ("Busy until 8 pm", "clarify"),
        ("Busy until 8 pm or 9 pm", "clarify"),
        ("Busy until later", "clarify"),
        ("Busy until 21 pm", "clarify"),
    ],
)
def test_r03_disruption_clock(message: str, expected: str) -> None:
    provider = Mock(return_value='{"tool":"plan","day":"today","clock":"21:00"}')
    assert interpret(message, datetime(2026, 12, 27, 15, tzinfo=UTC), provider).tool == expected
