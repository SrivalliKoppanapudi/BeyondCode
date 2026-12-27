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
