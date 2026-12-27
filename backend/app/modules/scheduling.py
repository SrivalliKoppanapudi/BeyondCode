from collections.abc import Mapping
from datetime import UTC, date, datetime, time, timedelta
from typing import cast
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session

from app.db.schema import habit_logs, habits, reminder_definitions, reminder_occurrences

UNSENT = ("pending", "claimed", "retry_wait")
RESTORABLE = ("quiet_hours", "habit_target", "personal_mode", "reminders_disabled", "habit_paused")
OCCURRENCE_FIELDS = (
    "id",
    "definition_id",
    "scheduled_at",
    "due_at",
    "expires_at",
    "status",
    "skip_reason",
    "version",
)


def cancel_future(session: Session, owner: UUID, definition: UUID, now: datetime) -> int:
    table = reminder_occurrences
    return len(
        session.scalars(
            update(table)
            .where(
                table.c.user_id == owner,
                table.c.definition_id == definition,
                table.c.expires_at > now,
                table.c.status.in_((*UNSENT, "skipped")),
            )
            .values(
                status="cancelled",
                lease_token=None,
                lease_until=None,
                updated_at=now,
                version=table.c.version + 1,
            )
            .returning(table.c.id)
        ).all()
    )


def local_instant(day: date, local: time, timezone: ZoneInfo) -> datetime:
    # The pre-transition offset moves gaps forward and selects the first instant of a fold.
    return datetime.combine(day, local).replace(tzinfo=timezone, fold=0).astimezone(UTC)


def quiet_end(at: datetime, profile: RowMapping | Mapping[str, object]) -> datetime | None:
    start, end = cast(time | None, profile["quiet_start"]), cast(time | None, profile["quiet_end"])
    if start is None or end is None:
        return None
    timezone = ZoneInfo(str(profile["timezone"]))
    local = at.astimezone(timezone)
    wall, day = local.time(), local.date()
    if start < end:
        inside = start <= wall < end
    else:
        inside = wall >= start or wall < end
        if wall >= start:
            day += timedelta(days=1)
    if not inside:
        return None
    boundary = local_instant(day, end, timezone)
    # When a quiet window ends inside a repeated hour, a second fold may still be quiet.
    if boundary <= at:
        boundary = datetime.combine(day, end).replace(tzinfo=timezone, fold=1).astimezone(UTC)
    return boundary if boundary > at else None


def occurrence_slots(
    definition: RowMapping | Mapping[str, object],
    profile: RowMapping | Mapping[str, object],
    now: datetime,
) -> list[dict[str, object]]:
    recurrence = definition["recurrence"]
    timezone = ZoneInfo(
        str(definition["timezone"] if recurrence == "daily" else profile["timezone"])
    )
    today = now.astimezone(timezone).date()
    if recurrence == "once":
        at = cast(datetime, definition["once_at"])
        slots = [("once", at.astimezone(timezone).date(), at, at + timedelta(days=1))]
    else:
        first = cast(date, definition["starts_on"])
        last = cast(date | None, definition["ends_on"])
        slots = []
        for offset in range(7):
            day = today + timedelta(days=offset)
            if day >= first and (last is None or day <= last):
                at = local_instant(day, cast(time, definition["local_time"]), timezone)
                expires = local_instant(day + timedelta(days=1), time(), timezone)
                slots.append((day.isoformat(), day, at, expires))
    result = []
    for slot, day, at, end in slots:
        if now <= at < end:
            due = quiet_end(at, profile) or at
            result.append(
                {
                    "slot_key": slot,
                    "local_date": day,
                    "scheduled_at": at,
                    "due_at": min(due, end),
                    "expires_at": end,
                    "timezone": timezone.key,
                    "status": "skipped" if due >= end else "pending",
                    "skip_reason": "quiet_hours" if due != at else None,
                    "next_attempt_at": min(due, end),
                }
            )
    return result


def materialize(
    session: Session, owner: UUID, definition: RowMapping, account: RowMapping, now: datetime
) -> list[RowMapping]:
    table = reminder_occurrences
    slots = occurrence_slots(definition, account, now)
    if not slots:
        return []
    return list(
        session.execute(
            insert(table)
            .values(
                [
                    dict(
                        slot,
                        user_id=owner,
                        definition_id=definition["id"],
                        generation=definition["generation"],
                    )
                    for slot in slots
                ]
            )
            .on_conflict_do_nothing(
                index_elements=[
                    table.c.user_id,
                    table.c.definition_id,
                    table.c.generation,
                    table.c.slot_key,
                ]
            )
            .returning(table)
        ).mappings()
    )


def habit_progress(
    session: Session, owner: UUID, habit: RowMapping, day: date
) -> dict[str, object]:
    hydration = habit["kind"] == "hydration"
    total, count = session.execute(
        select(
            func.coalesce(func.sum(habit_logs.c.amount_ml), 0),
            func.count(),
        ).where(
            habit_logs.c.user_id == owner,
            habit_logs.c.habit_id == habit["id"],
            habit_logs.c.undone_at.is_(None),
            habit_logs.c.local_date == day,
        )
    ).one()
    target = habit["target_ml"] if hydration else None
    return {
        "habit_id": habit["id"],
        "local_date": day,
        "title": habit["title"],
        "kind": habit["kind"],
        "logged_ml": total if hydration else None,
        "target_ml": target,
        "remaining_ml": max(0, target - total) if target is not None else None,
        "completed": total >= target if target is not None else count > 0,
    }


def suppression(
    session: Session,
    owner: UUID,
    occurrence: RowMapping,
    definition: RowMapping,
    account: RowMapping | Mapping[str, object],
    now: datetime,
) -> str | None:
    if occurrence["expires_at"] <= now:
        return "expired"
    if not definition["active"] or occurrence["generation"] != definition["generation"]:
        return "stale"
    if account["deleting_at"] or not account["reminders_enabled"]:
        return "reminders_disabled"
    if (
        account["mode"] == "personal"
        and definition["category"] == "work"
        and not definition["urgent"]
    ):
        return "personal_mode"
    if definition["habit_id"] is None:
        return None
    habit = (
        session.execute(
            select(habits).where(
                habits.c.id == definition["habit_id"],
                habits.c.user_id == owner,
            )
        )
        .mappings()
        .one_or_none()
    )
    if habit is None or not habit["active"]:
        return "habit_paused"
    scheduled = cast(datetime, occurrence["scheduled_at"])
    day = scheduled.astimezone(ZoneInfo(str(account["timezone"]))).date()
    return "habit_target" if habit_progress(session, owner, habit, day)["completed"] else None


def reconcile_owner(
    session: Session,
    owner: UUID,
    account: RowMapping | Mapping[str, object],
    now: datetime,
    *,
    only_reason: str | None = None,
    preview: list[dict[str, object]] | None = None,
) -> int:
    """Recompute future unsent decisions without replacing delivered history or snoozed slots."""
    table, definitions = reminder_occurrences, reminder_definitions
    rows = session.execute(
        select(table)
        .where(
            table.c.user_id == owner,
            table.c.expires_at > now,
            table.c.due_at >= now,
            table.c.status.in_((*UNSENT, "skipped")),
        )
        .with_for_update()
    ).mappings()
    affected = 0
    for occurrence in rows:
        if occurrence["status"] == "skipped" and occurrence["skip_reason"] not in RESTORABLE:
            continue
        definition = (
            session.execute(
                select(definitions).where(
                    definitions.c.id == occurrence["definition_id"],
                    definitions.c.user_id == owner,
                )
            )
            .mappings()
            .one()
        )
        reason = suppression(session, owner, occurrence, definition, account, now)
        base = (
            occurrence["scheduled_at"]
            if occurrence["skip_reason"] == "quiet_hours" and occurrence["plan_item_id"] is None
            else occurrence["due_at"]
        )
        base = max(base, now)
        due = quiet_end(base, account) or base
        state = "skipped" if reason or due >= occurrence["expires_at"] else "pending"
        reason = reason or (
            "snoozed"
            if occurrence["skip_reason"] == "snoozed"
            else "quiet_hours"
            if due != base
            else None
        )
        due = min(due, occurrence["expires_at"])
        if (due, reason) == (occurrence["due_at"], occurrence["skip_reason"]) and (
            state == occurrence["status"] or (state == "pending" and occurrence["status"] in UNSENT)
        ):
            continue
        if preview is not None:
            preview.append(
                {"id": occurrence["id"], "due_at": due, "status": state, "skip_reason": reason}
            )
            continue
        session.execute(
            update(table)
            .where(
                table.c.id == occurrence["id"],
                table.c.user_id == owner,
            )
            .values(
                status=state,
                skip_reason=reason,
                due_at=due,
                next_attempt_at=due,
                lease_token=None,
                lease_until=None,
                updated_at=now,
                version=table.c.version + 1,
            )
        )
        if only_reason is None or reason == only_reason:
            affected += 1
    return affected
