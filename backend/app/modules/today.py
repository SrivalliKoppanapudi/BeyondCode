from datetime import date, datetime, timedelta
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, StrictBool
from sqlalchemy import delete, insert, select, update
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session

from app.core.errors import ApplicationError
from app.db.schema import (
    daily_plans,
    habits,
    plan_items,
    profiles,
    reminder_definitions,
    reminder_occurrences,
    telegram_connections,
    worker_heartbeats,
)
from app.modules.journal import journal_sources, note_view, recorded_summary
from app.modules.owned import (
    OwnedService,
    Title,
    Version,
    check_version,
    owned_row,
    profile,
    wire,
    zone,
)
from app.modules.profiles.schemas import Input, Profile
from app.modules.profiles.service import ensure_version
from app.modules.reminders import Category, occurrence_view
from app.modules.scheduling import (
    RESTORABLE,
    UNSENT,
    habit_progress,
    quiet_end,
    reconcile_owner,
    suppression,
)


class ModeInput(Input):
    mode: Literal["work", "personal"]
    expected_version: Version


class PlanItemInput(Input):
    title: Title
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    fixed: StrictBool = False
    category: Category
    status: Literal["planned", "completed", "cancelled"] = "planned"
    earliest_at: AwareDatetime | None = None
    latest_end_at: AwareDatetime | None = None


class PlanItemCreate(Input):
    expected_plan_version: Version
    item: PlanItemInput


class PlanItemChanges(Input):
    title: Title | None = None
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    fixed: StrictBool | None = None
    category: Category | None = None
    status: Literal["planned", "completed", "cancelled"] | None = None
    earliest_at: AwareDatetime | None = None
    latest_end_at: AwareDatetime | None = None


class PlanItemEdit(Input):
    expected_plan_version: Version
    changes: PlanItemChanges


def item_view(row: RowMapping) -> dict[str, object]:
    return wire(
        row,
        "id",
        "title",
        "starts_at",
        "ends_at",
        "fixed",
        "category",
        "status",
        "earliest_at",
        "latest_end_at",
    )


def find_plan(session: Session, owner: UUID, day: date) -> RowMapping | None:
    return (
        session.execute(
            select(daily_plans).where(
                daily_plans.c.user_id == owner,
                daily_plans.c.local_date == day,
            )
        )
        .mappings()
        .one_or_none()
    )


def plan_view(session: Session, owner: UUID, day: date, timezone: str) -> dict[str, object]:
    plan = find_plan(session, owner, day)
    if plan is None:
        return {"id": None, "version": 1, "timezone": timezone, "local_date": day, "items": []}
    rows = session.execute(
        select(plan_items)
        .where(
            plan_items.c.user_id == owner,
            plan_items.c.plan_id == plan["id"],
        )
        .order_by(plan_items.c.starts_at, plan_items.c.id)
    ).mappings()
    return wire(plan, "id", "version", "timezone", "local_date") | {
        "items": [item_view(item) for item in rows],
    }


def next_reminders(
    session: Session, owner: UUID, account: RowMapping, now: datetime
) -> list[dict[str, object]]:
    table = reminder_occurrences
    selected = []
    for item in session.execute(
        select(table)
        .where(
            table.c.user_id == owner,
            table.c.expires_at > now,
            table.c.status.in_(UNSENT),
        )
        .order_by(table.c.due_at, table.c.id)
        .limit(100)
    ).mappings():
        definition = owned_row(session, reminder_definitions, owner, item["definition_id"])
        if not suppression(session, owner, item, definition, account, now):
            selected.append(occurrence_view(item))
            if len(selected) == 10:
                break
    return selected


class TodayService(OwnedService):
    def today(self, owner: UUID, requested: date | None) -> dict[str, object]:
        now = self.clock()
        with self.database.transaction(owner) as session:
            account = profile(session, owner)
            timezone = account["timezone"]
            day = requested or now.astimezone(zone(timezone)).date()
            activity = journal_sources(session, owner, day, day)
            progress = [
                habit_progress(session, owner, habit, day)
                for habit in session.execute(
                    select(habits)
                    .where(habits.c.user_id == owner, habits.c.active)
                    .order_by(habits.c.id)
                ).mappings()
            ]
            upcoming = next_reminders(session, owner, account, now)
            connection = session.scalar(
                select(telegram_connections.c.linked_at).where(
                    telegram_connections.c.user_id == owner,
                    telegram_connections.c.disabled_at.is_(None),
                )
            )
            heartbeat = session.scalar(
                select(worker_heartbeats.c.last_seen_at).where(
                    worker_heartbeats.c.role == "reminders",
                )
            )
            limitations = ["best_effort"]
            if not connection:
                limitations.append("telegram_disconnected")
            if not heartbeat or heartbeat + timedelta(minutes=2) < now:
                limitations.append("worker_unavailable")
            return {
                "date": day,
                "timezone": timezone,
                "mode": account["mode"],
                "plan": plan_view(session, owner, day, timezone),
                "habit_progress": progress,
                "work_notes": [note_view(note) for note in activity[:100]],
                "activity_summary": recorded_summary(activity),
                "upcoming_reminders": upcoming,
                "next_reminder": upcoming[0] if upcoming else None,
                "delivery_status": {
                    "channel_connected": connection is not None,
                    "worker_last_seen_at": heartbeat,
                    "limitations": limitations,
                },
            }

    def mode(self, owner: UUID, key: UUID, body: ModeInput) -> dict[str, object]:
        def operation(session: Session, account: RowMapping, now: datetime) -> dict[str, object]:
            ensure_version(account, body.expected_version)
            updated = (
                session.execute(
                    update(profiles)
                    .where(profiles.c.id == owner)
                    .values(
                        mode=body.mode,
                        preferences_version=body.expected_version + 1,
                        updated_at=now,
                    )
                    .returning(profiles)
                )
                .mappings()
                .one()
            )
            count = (
                reconcile_owner(session, owner, updated, now, only_reason="personal_mode")
                if body.mode == "personal"
                else 0
            )
            if body.mode == "work":
                reconcile_owner(session, owner, updated, now)
            interests = updated["interests"]
            suggestion = (
                {"text": interests[0], "source": "preferences"}
                if body.mode == "personal" and interests
                else None
            )
            return {
                "profile": Profile.model_validate(updated).model_dump(mode="json"),
                "suppressed_count": count,
                "suggestion": suggestion,
            }

        return self.post(owner, "profile.mode", key, body, 200, operation)

    def plan(self, owner: UUID, day: date) -> dict[str, object]:
        with self.database.transaction(owner) as session:
            account = profile(session, owner)
            return plan_view(session, owner, day, account["timezone"])

    def add_item(
        self, owner: UUID, day: date, key: UUID, body: PlanItemCreate
    ) -> dict[str, object]:
        def operation(session: Session, account: RowMapping, now: datetime) -> dict[str, object]:
            plan = find_plan(session, owner, day)
            if plan is None:
                plan = (
                    session.execute(
                        insert(daily_plans)
                        .values(
                            user_id=owner,
                            local_date=day,
                            timezone=account["timezone"],
                        )
                        .returning(daily_plans)
                    )
                    .mappings()
                    .one()
                )
            check_version(plan, body.expected_plan_version)
            validate_item(session, owner, plan, body.item, now)
            row = (
                session.execute(
                    insert(plan_items)
                    .values(
                        **body.item.model_dump(),
                        user_id=owner,
                        plan_id=plan["id"],
                    )
                    .returning(plan_items)
                )
                .mappings()
                .one()
            )
            return {"item": item_view(row), "plan_version": bump_plan(session, owner, plan, now)}

        return self.post(owner, f"plans.create.{day}", key, body, 201, operation)

    def change_item(
        self, owner: UUID, identifier: UUID, expected: int, body: PlanItemChanges | None
    ) -> dict[str, object] | None:
        now = self.clock()
        with self.database.transaction(owner) as session:
            account = profile(session, owner, lock=True)
            row = owned_row(session, plan_items, owner, identifier)
            plan = owned_row(session, daily_plans, owner, row["plan_id"])
            check_version(plan, expected)
            if row["starts_at"] <= now or row["status"] != "planned":
                raise ApplicationError(409)
            version = bump_plan(session, owner, plan, now)
            predicate = (plan_items.c.user_id == owner, plan_items.c.id == identifier)
            if body is None:
                sync_linked(session, owner, identifier, account, now, None)
                session.execute(delete(plan_items).where(*predicate))
                return None
            fields = body.model_dump(exclude_unset=True)
            if not fields or any(
                val is None
                for key, val in fields.items()
                if key not in {"latest_end_at", "earliest_at"}
            ):
                raise ApplicationError(422)
            candidate = PlanItemInput.model_validate(item_view(row) | fields, extra="ignore")
            validate_item(session, owner, plan, candidate, now, identifier)
            updated = (
                session.execute(
                    update(plan_items)
                    .where(*predicate)
                    .values(
                        **fields,
                        updated_at=now,
                    )
                    .returning(plan_items)
                )
                .mappings()
                .one()
            )
            shift = candidate.starts_at - row["starts_at"]
            if shift or candidate.status != "planned":
                sync_linked(
                    session,
                    owner,
                    identifier,
                    account,
                    now,
                    shift if candidate.status == "planned" else None,
                    detach=False,
                )
                reconcile_owner(session, owner, account, now)
            return {"item": item_view(updated), "plan_version": version}


def sync_linked(
    session: Session,
    owner: UUID,
    identifier: UUID,
    account: RowMapping,
    now: datetime,
    shift: timedelta | None,
    *,
    detach: bool = True,
) -> None:
    table = reminder_occurrences
    owned = (table.c.user_id == owner, table.c.plan_item_id == identifier)
    future = (
        *owned,
        table.c.scheduled_at > now,
        table.c.status.in_(UNSENT)
        | ((table.c.status == "skipped") & table.c.skip_reason.in_(RESTORABLE)),
    )
    if shift is None:
        session.execute(
            update(table)
            .where(*future)
            .values(
                status="cancelled",
                lease_token=None,
                lease_until=None,
                version=table.c.version + 1,
                updated_at=now,
            )
        )
        if detach:
            session.execute(update(table).where(*owned).values(plan_item_id=None))
        return
    for occurrence in session.execute(select(table).where(*future).with_for_update()).mappings():
        proposed = occurrence["due_at"] + shift
        expires = occurrence["expires_at"]
        if not now < proposed < expires:
            raise ApplicationError(
                409, "linked_schedule", "A linked reminder would move outside its delivery window."
            )
        due = quiet_end(proposed, account) or proposed
        session.execute(
            update(table)
            .where(*owned, table.c.id == occurrence["id"])
            .values(
                due_at=min(due, expires),
                next_attempt_at=min(due, expires),
                status="pending" if due < expires else "skipped",
                skip_reason="quiet_hours" if due != proposed else occurrence["skip_reason"],
                lease_token=None,
                lease_until=None,
                updated_at=now,
                version=table.c.version + 1,
            )
        )


def bump_plan(session: Session, owner: UUID, plan: RowMapping, now: datetime) -> int:
    version = int(plan["version"]) + 1
    session.execute(
        update(daily_plans)
        .where(
            daily_plans.c.user_id == owner,
            daily_plans.c.id == plan["id"],
        )
        .values(version=version, updated_at=now)
    )
    return version


def validate_item(
    session: Session,
    owner: UUID,
    plan: RowMapping,
    item: PlanItemInput,
    now: datetime,
    omit: UUID | None = None,
) -> None:
    timezone = zone(plan["timezone"])
    if (
        not now < item.starts_at < item.ends_at
        or item.starts_at.astimezone(timezone).date() != plan["local_date"]
        or (item.ends_at - timedelta(microseconds=1)).astimezone(timezone).date()
        != plan["local_date"]
        or (item.earliest_at is not None and item.starts_at < item.earliest_at)
        or (item.latest_end_at is not None and item.ends_at > item.latest_end_at)
    ):
        raise ApplicationError(422)
    if item.status == "cancelled":
        return
    query = select(plan_items.c.id).where(
        plan_items.c.user_id == owner,
        plan_items.c.plan_id == plan["id"],
        plan_items.c.status != "cancelled",
        plan_items.c.starts_at < item.ends_at,
        plan_items.c.ends_at > item.starts_at,
    )
    if omit is not None:
        query = query.where(plan_items.c.id != omit)
    if session.scalar(query.limit(1)) is not None:
        raise ApplicationError(409, "plan_overlap", "The item overlaps an existing commitment.")
