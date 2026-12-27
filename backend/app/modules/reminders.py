from datetime import date, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, StrictBool, ValidationError, model_validator
from sqlalchemy import insert, select, update
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session

from app.core.errors import ApplicationError
from app.db.schema import (
    assistant_actions,
    habits,
    plan_items,
    reminder_definitions,
    reminder_occurrences,
    routine_groups,
)
from app.modules.habits import record_habit
from app.modules.owned import (
    OwnedService,
    Page,
    Title,
    Version,
    check_version,
    owned_row,
    page,
    profile,
    wire,
    zone,
)
from app.modules.profiles.schemas import Input, LocalTime
from app.modules.scheduling import (
    OCCURRENCE_FIELDS,
    UNSENT,
    cancel_future,
    habit_progress,
    materialize,
    occurrence_slots,
    quiet_end,
    reconcile_owner,
)


class Once(Input):
    kind: Literal["once"]
    at: AwareDatetime


class Daily(Input):
    kind: Literal["daily"]
    local_time: LocalTime
    timezone: Annotated[str, Field(min_length=1, max_length=128)]
    starts_on: date
    ends_on: date | None = None


Recurrence = Annotated[Once | Daily, Field(discriminator="kind")]
Category = Literal["work", "personal"]


class ReminderInput(Input):
    plan_item_id: UUID | None = None
    title: Title
    category: Category
    recurrence: Recurrence
    urgent: StrictBool = False
    habit_id: UUID | None = None
    group_id: UUID | None = None


class ReminderPreview(Input):
    reminders: Annotated[list[ReminderInput], Field(min_length=1, max_length=10)]
    group_title: Title | None = None
    reminder_id: UUID | None = None
    expected_version: Version | None = None

    @model_validator(mode="after")
    def validate_edit(self) -> ReminderPreview:
        if (self.reminder_id is None) != (self.expected_version is None) or (
            self.reminder_id is not None
            and (len(self.reminders) != 1 or self.group_title is not None)
        ):
            raise ValueError("An edit preview needs one reminder and its version.")
        return self


class Confirm(Input):
    action_id: UUID


class ReminderChanges(Input):
    title: Title | None = None
    category: Category | None = None
    recurrence: Recurrence | None = None
    urgent: StrictBool | None = None
    habit_id: UUID | None = None
    group_id: UUID | None = None


class ReminderEdit(Input):
    expected_version: Version
    changes: ReminderChanges
    action_id: UUID | None = None


class SnoozePreview(Input):
    expected_version: Version
    snooze_until: AwareDatetime


class OccurrenceAction(Input):
    expected_version: Version
    action: Literal["complete", "dismiss", "snooze"]
    snooze_until: AwareDatetime | None = None
    preview_due_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_snooze(self) -> OccurrenceAction:
        required = self.action == "snooze"
        if required != (self.snooze_until is not None) or required != (
            self.preview_due_at is not None
        ):
            raise ValueError("Only snooze takes a future time.")
        return self


def reminder_view(row: RowMapping) -> dict[str, object]:
    recurrence = (
        {"kind": "once", "at": row["once_at"]}
        if row["recurrence"] == "once"
        else {
            "kind": "daily",
            "local_time": row["local_time"].isoformat(timespec="minutes"),
            "timezone": row["timezone"],
            "starts_on": row["starts_on"],
            "ends_on": row["ends_on"],
        }
    )
    return wire(
        row,
        "title",
        "category",
        "urgent",
        "habit_id",
        "group_id",
        "id",
        "active",
        "version",
        "generation",
    ) | {"recurrence": recurrence}


def reminder_values(
    session: Session, owner: UUID, body: ReminderInput, now: datetime
) -> dict[str, object]:
    result = body.model_dump(exclude={"recurrence", "plan_item_id"})
    if body.plan_item_id is not None:
        item = owned_row(session, plan_items, owner, body.plan_item_id)
        if (
            not isinstance(body.recurrence, Once)
            or item["status"] != "planned"
            or item["starts_at"] != body.recurrence.at
            or item["category"] != body.category
        ):
            raise ApplicationError(409, "plan_changed", "Refresh the activity before linking.")
    for table, identifier in ((habits, body.habit_id), (routine_groups, body.group_id)):
        if identifier is not None:
            owned_row(session, table, owner, identifier)
    rule = body.recurrence
    if isinstance(rule, Once):
        if rule.at <= now:
            raise ApplicationError(422)
        return result | {
            "recurrence": "once",
            "once_at": rule.at,
            "timezone": None,
            "local_time": None,
            "starts_on": None,
            "ends_on": None,
        }
    zone(rule.timezone)
    if rule.ends_on is not None and (
        rule.ends_on < rule.starts_on or rule.ends_on < now.astimezone(zone(rule.timezone)).date()
    ):
        raise ApplicationError(422)
    return result | {
        "recurrence": "daily",
        "once_at": None,
        "timezone": rule.timezone,
        "local_time": rule.local_time,
        "starts_on": rule.starts_on,
        "ends_on": rule.ends_on,
    }


def confirmation(
    session: Session, owner: UUID, identifier: UUID, kind: str, account: RowMapping, now: datetime
) -> ReminderPreview:
    action = owned_row(session, assistant_actions, owner, identifier)
    if (
        action["kind"] != kind
        or action["status"] != "awaiting_confirmation"
        or action["expires_at"] <= now
        or action["base_versions"] != {"preferences": account["preferences_version"]}
    ):
        raise ApplicationError(409, "stale_preview", "Refresh and preview again.")
    return ReminderPreview.model_validate(action["validated_payload"])


def consume(session: Session, owner: UUID, identifier: UUID, now: datetime) -> None:
    session.execute(
        update(assistant_actions)
        .where(
            assistant_actions.c.id == identifier,
            assistant_actions.c.user_id == owner,
        )
        .values(status="committed", updated_at=now)
    )


def occurrence_view(row: RowMapping) -> dict[str, object]:
    return wire(row, *OCCURRENCE_FIELDS)


class ReminderService(OwnedService):
    def preview(self, owner: UUID, key: UUID, body: ReminderPreview) -> dict[str, object]:
        def operation(session: Session, account: RowMapping, now: datetime) -> dict[str, object]:
            if body.reminder_id is not None and body.expected_version is not None:
                check_version(
                    owned_row(session, reminder_definitions, owner, body.reminder_id),
                    body.expected_version,
                )
            if body.group_title and any(item.group_id for item in body.reminders):
                raise ApplicationError(422)
            slots = [
                occurrence_slots(reminder_values(session, owner, item, now), account, now)
                for item in body.reminders
            ]
            expires = now + timedelta(minutes=10)
            identifier = session.scalar(
                insert(assistant_actions)
                .values(
                    user_id=owner,
                    kind="reminder_edit" if body.reminder_id else "reminder_batch",
                    status="awaiting_confirmation",
                    validated_payload=body.model_dump(mode="json"),
                    base_versions={"preferences": account["preferences_version"]},
                    expires_at=expires,
                )
                .returning(assistant_actions.c.id)
            )
            return {
                "action_id": identifier,
                "expires_at": expires,
                "reminders": body.model_dump(mode="json")["reminders"],
                "resolved_occurrences": slots,
                "conflicts": [],
                "requires_confirmation": True,
            }

        return self.post(owner, "reminders.preview", key, body, 200, operation)

    def confirm(self, owner: UUID, key: UUID, body: Confirm) -> dict[str, object]:
        def operation(session: Session, account: RowMapping, now: datetime) -> dict[str, object]:
            preview = confirmation(session, owner, body.action_id, "reminder_batch", account, now)
            group = None
            if preview.group_title:
                group = session.scalar(
                    insert(routine_groups)
                    .values(
                        user_id=owner,
                        title=preview.group_title,
                    )
                    .returning(routine_groups.c.id)
                )
            reminders: list[dict[str, object]] = []
            created_ids: list[UUID] = []
            for item in preview.reminders:
                values = reminder_values(session, owner, item, now)
                if group is not None:
                    values["group_id"] = group
                row = (
                    session.execute(
                        insert(reminder_definitions)
                        .values(
                            **values,
                            user_id=owner,
                        )
                        .returning(reminder_definitions)
                    )
                    .mappings()
                    .one()
                )
                reminders.append(reminder_view(row))
                new_ids = [slot["id"] for slot in materialize(session, owner, row, account, now)]
                if item.plan_item_id is not None:
                    session.execute(
                        update(reminder_occurrences)
                        .where(
                            reminder_occurrences.c.user_id == owner,
                            reminder_occurrences.c.id.in_(new_ids),
                        )
                        .values(plan_item_id=item.plan_item_id)
                    )
                created_ids.extend(new_ids)
            consume(session, owner, body.action_id, now)
            reconcile_owner(session, owner, account, now)
            occurrences = [
                occurrence_view(owned_row(session, reminder_occurrences, owner, item_id))
                for item_id in created_ids
            ]
            return {"group_id": group, "reminders": reminders, "occurrences": occurrences}

        return self.post(owner, "reminders.confirm", key, body, 201, operation)

    def list(self, owner: UUID, active: bool | None, limit: int, cursor: UUID | None) -> Page:
        table = reminder_definitions
        with self.database.transaction(owner) as session:
            profile(session, owner)
            query = select(table).where(table.c.user_id == owner)
            if active is not None:
                query = query.where(table.c.active == active)
            return page(session, table, query, limit, cursor, reminder_view)

    def get(self, owner: UUID, identifier: UUID) -> dict[str, object]:
        with self.database.transaction(owner) as session:
            profile(session, owner)
            return reminder_view(owned_row(session, reminder_definitions, owner, identifier))

    def edit(self, owner: UUID, identifier: UUID, body: ReminderEdit) -> dict[str, object]:
        now = self.clock()
        table = reminder_definitions
        changes = body.changes.model_dump(exclude_unset=True)
        if not changes:
            raise ApplicationError(422)
        with self.database.transaction(owner) as session:
            account = profile(session, owner, lock=True)
            previous = owned_row(session, table, owner, identifier)
            check_version(previous, body.expected_version)
            if not previous["active"]:
                raise ApplicationError(409)
            try:
                updated = ReminderInput.model_validate(
                    reminder_view(previous) | changes, extra="ignore"
                )
            except ValidationError:
                raise ApplicationError(422) from None
            affects_schedule = set(changes) != {"title"}
            if affects_schedule:
                if body.action_id is None:
                    raise ApplicationError(
                        409, "preview_required", "Preview the reminder change first."
                    )
                proposed = confirmation(
                    session, owner, body.action_id, "reminder_edit", account, now
                )
                if (proposed.reminder_id, proposed.expected_version, proposed.reminders[0]) != (
                    identifier,
                    body.expected_version,
                    updated,
                ):
                    raise ApplicationError(409, "stale_preview", "Refresh and preview again.")
                consume(session, owner, body.action_id, now)
                fields = reminder_values(session, owner, updated, now)
                fields["generation"] = previous["generation"] + 1
            else:
                fields = {"title": updated.title}
            row = (
                session.execute(
                    update(table)
                    .where(
                        table.c.id == identifier,
                        table.c.user_id == owner,
                    )
                    .values(**fields, version=body.expected_version + 1, updated_at=now)
                    .returning(table)
                )
                .mappings()
                .one()
            )
            affected = 0
            if affects_schedule:
                affected = cancel_future(session, owner, identifier, now)
                affected += len(materialize(session, owner, row, account, now))
                reconcile_owner(session, owner, account, now)
            return {"reminder": reminder_view(row), "affected_occurrences": affected}

    def cancel(self, owner: UUID, identifier: UUID, expected: int) -> None:
        table = reminder_definitions
        now = self.clock()
        with self.database.transaction(owner) as session:
            profile(session, owner, lock=True)
            previous = owned_row(session, table, owner, identifier)
            check_version(previous, expected)
            if previous["active"]:
                session.execute(
                    update(table)
                    .where(
                        table.c.id == identifier,
                        table.c.user_id == owner,
                    )
                    .values(
                        active=False,
                        generation=table.c.generation + 1,
                        version=expected + 1,
                        updated_at=now,
                    )
                )
                cancel_future(session, owner, identifier, now)

    def occurrences(
        self, owner: UUID, start: datetime, end: datetime, limit: int, cursor: UUID | None
    ) -> Page:
        if start >= end or end - start > timedelta(days=7):
            raise ApplicationError(422)
        table = reminder_occurrences
        with self.database.transaction(owner) as session:
            profile(session, owner)
            return page(
                session,
                table,
                select(table).where(
                    table.c.user_id == owner,
                    table.c.due_at >= start,
                    table.c.due_at < end,
                ),
                limit,
                cursor,
                occurrence_view,
            )

    def preview_snooze(
        self, owner: UUID, identifier: UUID, body: SnoozePreview
    ) -> dict[str, object]:
        now = self.clock()
        with self.database.transaction(owner) as session:
            account = profile(session, owner)
            current = owned_row(session, reminder_occurrences, owner, identifier)
            check_version(current, body.expected_version)
            if current["status"] not in (*UNSENT, "delivered"):
                raise ApplicationError(409)
            due = snooze_due(body.snooze_until, now, current, account)
            return {"due_at": due, "requires_confirmation": True}

    def act(
        self, owner: UUID, identifier: UUID, key: UUID, body: OccurrenceAction
    ) -> dict[str, object]:
        table = reminder_occurrences

        def operation(session: Session, account: RowMapping, now: datetime) -> dict[str, object]:
            current = owned_row(session, table, owner, identifier)
            target = {"complete": "completed", "dismiss": "dismissed", "snooze": "pending"}[
                body.action
            ]
            if current["status"] == target and body.action != "snooze":
                return {"occurrence": occurrence_view(current), "progress": None}
            check_version(current, body.expected_version)
            if current["status"] not in (*UNSENT, "delivered"):
                raise ApplicationError(409)
            definition = owned_row(session, reminder_definitions, owner, current["definition_id"])
            if not definition["active"] or definition["generation"] != current["generation"]:
                raise ApplicationError(409)
            progress = None
            fields: dict[str, object] = {"status": target, "skip_reason": None}
            if body.snooze_until is not None:
                due = snooze_due(body.snooze_until, now, current, account)
                if due != body.preview_due_at:
                    raise ApplicationError(409, "stale_preview", "Preview the snooze again.")
                fields.update(due_at=due, next_attempt_at=due, skip_reason="snoozed")
            elif body.action == "complete":
                fields["completed_at"] = now
                if definition["habit_id"] is not None:
                    habit = owned_row(session, habits, owner, definition["habit_id"])
                    day = now.astimezone(zone(account["timezone"])).date()
                    if habit["kind"] == "daily":
                        record_habit(session, owner, habit, now, day, account["timezone"], None)
                    progress = habit_progress(session, owner, habit, day)
            result = (
                session.execute(
                    update(table)
                    .where(
                        table.c.id == identifier,
                        table.c.user_id == owner,
                        table.c.version == body.expected_version,
                    )
                    .values(
                        **fields,
                        version=body.expected_version + 1,
                        updated_at=now,
                        lease_token=None,
                        lease_until=None,
                    )
                    .returning(table)
                )
                .mappings()
                .one_or_none()
            )
            if result is None:
                raise ApplicationError(409)
            reconcile_owner(session, owner, account, now)
            return {"occurrence": occurrence_view(result), "progress": progress}

        return self.post(owner, f"occurrences.action.{identifier}", key, body, 200, operation)


def snooze_due(
    requested: datetime, now: datetime, occurrence: RowMapping, account: RowMapping
) -> datetime:
    due = quiet_end(requested, account) or requested
    if not now < requested or due >= occurrence["expires_at"]:
        raise ApplicationError(422)
    return due
