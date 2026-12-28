from datetime import date, datetime
from typing import cast
from uuid import UUID

from pydantic import AwareDatetime, StrictBool, ValidationError
from sqlalchemy import delete, insert, select, update
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session

from app.core.errors import ApplicationError
from app.db.schema import habit_logs, habits, reminder_definitions
from app.modules.owned import (
    Amount,
    OwnedService,
    Page,
    Title,
    Version,
    check_version,
    logged_day,
    owned_row,
    page,
    profile,
    row_id,
    wire,
    zone,
)
from app.modules.profiles.schemas import HabitInput, Input
from app.modules.scheduling import cancel_future, habit_progress, reconcile_owner


class HabitEdit(Input):
    expected_version: Version
    title: Title | None = None
    target_ml: Amount | None = None
    serving_ml: Amount | None = None
    active: StrictBool | None = None


class LogInput(Input):
    habit_id: UUID
    occurred_at: AwareDatetime
    amount_ml: Amount | None = None


class LogEdit(Input):
    expected_version: Version
    occurred_at: AwareDatetime | None = None
    amount_ml: Amount | None = None


def habit_view(row: RowMapping) -> dict[str, object]:
    return wire(row, "id", "title", "kind", "target_ml", "serving_ml", "active", "version")


def log_view(row: RowMapping) -> dict[str, object]:
    return wire(
        row, "id", "habit_id", "occurred_at", "local_date", "amount_ml", "undone_at", "version"
    )


def ensure_hydration_slot(session: Session, owner: UUID, exclude: UUID | None = None) -> None:
    query = select(habits.c.id).where(
        habits.c.user_id == owner, habits.c.kind == "hydration", habits.c.active
    )
    if exclude:
        query = query.where(habits.c.id != exclude)
    if session.scalar(query.limit(1)) is not None:
        raise ApplicationError(
            409, "hydration_habit_exists", "An active hydration goal already exists."
        )


def daily_log(session: Session, owner: UUID, habit: UUID, day: date) -> RowMapping | None:
    return (
        session.execute(
            select(habit_logs).where(
                habit_logs.c.user_id == owner,
                habit_logs.c.habit_id == habit,
                habit_logs.c.local_date == day,
                habit_logs.c.undone_at.is_(None),
                habit_logs.c.amount_ml.is_(None),
            )
        )
        .mappings()
        .one_or_none()
    )


def record_habit(
    session: Session,
    owner: UUID,
    habit: RowMapping,
    at: datetime,
    day: date,
    timezone: str,
    amount: int | None,
) -> RowMapping:
    if not habit["active"]:
        raise ApplicationError(409, "habit_paused", "The habit is paused.")
    if habit["kind"] == "daily":
        if amount is not None:
            raise ApplicationError(422)
        existing = daily_log(session, owner, row_id(habit), day)
        if existing is not None:
            return existing
    else:
        amount = amount if amount is not None else habit["serving_ml"]
        if amount is None:
            raise ApplicationError(422)
    return (
        session.execute(
            insert(habit_logs)
            .values(
                user_id=owner,
                habit_id=habit["id"],
                occurred_at=at,
                local_date=day,
                timezone_at_log=timezone,
                amount_ml=amount,
            )
            .returning(habit_logs)
        )
        .mappings()
        .one()
    )


class HabitService(OwnedService):
    def list(self, owner: UUID, limit: int, cursor: UUID | None) -> Page:
        with self.database.transaction(owner) as session:
            profile(session, owner)
            return page(
                session,
                habits,
                select(habits).where(habits.c.user_id == owner),
                limit,
                cursor,
                habit_view,
            )

    def create(self, owner: UUID, key: UUID, body: HabitInput) -> dict[str, object]:
        def operation(session: Session, _account: RowMapping, _now: datetime) -> dict[str, object]:
            if body.kind == "hydration":
                ensure_hydration_slot(session, owner)
            return habit_view(
                session.execute(
                    insert(habits)
                    .values(
                        **body.model_dump(),
                        user_id=owner,
                    )
                    .returning(habits)
                )
                .mappings()
                .one()
            )

        return self.post(owner, "habits.create", key, body, 201, operation)

    def update(self, owner: UUID, identifier: UUID, body: HabitEdit) -> dict[str, object]:
        changes = body.model_dump(exclude_unset=True, exclude={"expected_version"})
        if not changes or None in changes.values():
            raise ApplicationError(422)
        now = self.clock()
        with self.database.transaction(owner) as session:
            current = profile(session, owner, lock=True)
            previous = owned_row(session, habits, owner, identifier)
            check_version(previous, body.expected_version)
            try:
                HabitInput.model_validate(
                    {
                        **wire(previous, "title", "kind", "target_ml", "serving_ml"),
                        **{name: value for name, value in changes.items() if name != "active"},
                    }
                )
            except ValidationError:
                raise ApplicationError(422) from None
            if previous["kind"] == "hydration" and changes.get("active") is True:
                ensure_hydration_slot(session, owner, identifier)
            if "active" in changes:
                changes["paused_at"] = None if changes["active"] else now
            row = (
                session.execute(
                    update(habits)
                    .where(
                        habits.c.user_id == owner,
                        habits.c.id == identifier,
                    )
                    .values(**changes, version=body.expected_version + 1, updated_at=now)
                    .returning(habits)
                )
                .mappings()
                .one()
            )
            day = now.astimezone(zone(current["timezone"])).date()
            return {
                "habit": habit_view(row),
                "progress": habit_progress(session, owner, row, day),
                "affected_occurrences": reconcile_owner(session, owner, current, now),
            }

    def delete(self, owner: UUID, identifier: UUID) -> None:
        now = self.clock()
        defs = reminder_definitions
        with self.database.transaction(owner) as session:
            profile(session, owner, lock=True)
            owned_row(session, habits, owner, identifier)
            linked = session.scalars(
                update(defs)
                .where(
                    defs.c.user_id == owner,
                    defs.c.habit_id == identifier,
                )
                .values(
                    habit_id=None,
                    active=False,
                    version=defs.c.version + 1,
                    generation=defs.c.generation + 1,
                    updated_at=now,
                )
                .returning(defs.c.id)
            ).all()
            for definition in linked:
                cancel_future(session, owner, definition, now)
            session.execute(
                delete(habits).where(habits.c.id == identifier, habits.c.user_id == owner)
            )

    def logs(
        self, owner: UUID, identifier: UUID, day: date, limit: int, cursor: UUID | None
    ) -> Page:
        with self.database.transaction(owner) as session:
            profile(session, owner)
            owned_row(session, habits, owner, identifier)
            return page(
                session,
                habit_logs,
                select(habit_logs).where(
                    habit_logs.c.user_id == owner,
                    habit_logs.c.habit_id == identifier,
                    habit_logs.c.local_date == day,
                ),
                limit,
                cursor,
                log_view,
            )

    def log(self, owner: UUID, key: UUID, body: LogInput) -> dict[str, object]:
        def operation(session: Session, account: RowMapping, now: datetime) -> dict[str, object]:
            habit = owned_row(session, habits, owner, body.habit_id)
            day = logged_day(body.occurred_at, now, account["timezone"])
            record = record_habit(
                session, owner, habit, body.occurred_at, day, account["timezone"], body.amount_ml
            )
            reconcile_owner(session, owner, account, now)
            return {"log": log_view(record), "progress": habit_progress(session, owner, habit, day)}

        return self.post(owner, "habits.log", key, body, 201, operation)

    def edit_log(self, owner: UUID, identifier: UUID, body: LogEdit) -> dict[str, object]:
        now = self.clock()
        if body.occurred_at is None and body.amount_ml is None:
            raise ApplicationError(422)
        with self.database.transaction(owner) as session:
            account = profile(session, owner, lock=True)
            row = owned_row(session, habit_logs, owner, identifier)
            check_version(row, body.expected_version)
            habit = owned_row(session, habits, owner, row["habit_id"])
            if row["undone_at"] is not None or (
                body.amount_ml is not None and habit["kind"] != "hydration"
            ):
                raise ApplicationError(422)
            occurred = body.occurred_at or cast(datetime, row["occurred_at"])
            day = logged_day(occurred, now, row["timezone_at_log"])
            if (
                habit["kind"] == "daily"
                and day != row["local_date"]
                and daily_log(session, owner, row_id(habit), day) is not None
            ):
                raise ApplicationError(409)
            saved = (
                session.execute(
                    update(habit_logs)
                    .where(
                        habit_logs.c.user_id == owner,
                        habit_logs.c.id == identifier,
                    )
                    .values(
                        occurred_at=occurred,
                        local_date=day,
                        amount_ml=body.amount_ml or row["amount_ml"],
                        version=body.expected_version + 1,
                        updated_at=now,
                    )
                    .returning(habit_logs)
                )
                .mappings()
                .one()
            )
            reconcile_owner(session, owner, account, now)
            return {"log": log_view(saved), "progress": habit_progress(session, owner, habit, day)}

    def undo(self, owner: UUID, identifier: UUID, expected: int) -> None:
        now = self.clock()
        with self.database.transaction(owner) as session:
            account = profile(session, owner, lock=True)
            row = owned_row(session, habit_logs, owner, identifier)
            check_version(row, expected)
            if row["undone_at"] is None:
                session.execute(
                    update(habit_logs)
                    .where(
                        habit_logs.c.user_id == owner,
                        habit_logs.c.id == identifier,
                    )
                    .values(undone_at=now, version=expected + 1, updated_at=now)
                )
                reconcile_owner(session, owner, account, now)
