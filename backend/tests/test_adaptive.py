"""R07 protect fixed commitments and bedtime."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.core.errors import ApplicationError
from app.modules.adaptive import Slot, revise


def test_shift_preserves_duration_and_fixed() -> None:
    now = datetime(2026, 12, 27, 17, tzinfo=UTC)
    hour = timedelta(hours=1)
    gym = Slot(
        id=uuid4(), title="Gym", starts_at=now + hour, ends_at=now + 2 * hour, category="personal"
    )
    dinner = gym.model_copy(
        update=dict(id=uuid4(), fixed=True, starts_at=now + 3 * hour, ends_at=now + 4 * hour)
    )
    assert (
        revise([gym, dinner], now, now + 2.5 * hour, now + 6 * hour)[0].starts_at == dinner.ends_at
    )
    assert gym.starts_at == now + hour
    for until, bed in [(3.5, 6), (2.5, 4.5)]:
        with pytest.raises(ApplicationError):
            revise([gym, dinner], now, now + until * hour, now + bed * hour)
