from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

from app.modules.scheduling import local_instant, quiet_end


def test_r04_resolves_dst_gap_and_fold() -> None:
    zone = ZoneInfo("America/New_York")
    assert local_instant(date(2026, 3, 8), time(2, 30), zone) == datetime(
        2026, 3, 8, 7, 30, tzinfo=UTC
    )
    assert local_instant(date(2026, 11, 1), time(1, 30), zone) == datetime(
        2026, 11, 1, 5, 30, tzinfo=UTC
    )


def test_r04_quiet_hours_cross_midnight() -> None:
    profile = {"timezone": "UTC", "quiet_start": time(22), "quiet_end": time(7)}
    assert quiet_end(datetime(2026, 12, 25, 23, tzinfo=UTC), profile) == datetime(
        2026, 12, 26, 7, tzinfo=UTC
    )
    assert quiet_end(datetime(2026, 12, 26, 7, tzinfo=UTC), profile) is None
