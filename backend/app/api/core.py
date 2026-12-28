from datetime import date
from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import AwareDatetime

from app.api.profiles import IdempotencyKey, Owner
from app.core.errors import ApplicationError
from app.db.session import Database
from app.modules.adaptive import Decision, Disruption, Planner
from app.modules.habits import HabitEdit, HabitService, LogEdit, LogInput
from app.modules.journal import EditNote, JournalService, NoteInput, SummaryInput
from app.modules.owned import Page
from app.modules.profiles.schemas import HabitInput
from app.modules.reminders import (
    Confirm,
    OccurrenceAction,
    ReminderEdit,
    ReminderPreview,
    ReminderService,
    SnoozePreview,
)
from app.modules.today import ModeInput, PlanItemCreate, PlanItemEdit, TodayService

router = APIRouter(tags=["core"])
Limit = Annotated[int, Query(ge=1, le=100)]
Expected = Annotated[int, Query(alias="expected_version", ge=1, lt=2147483647)]
Start = Annotated[date | None, Query(alias="from")]
End = Annotated[date | None, Query(alias="to")]
StartsAt = Annotated[AwareDatetime, Query(alias="from")]
EndsAt = Annotated[AwareDatetime, Query(alias="to")]


def database(request: Request) -> Database:
    value = cast(Database | None, request.app.state.database)
    if value is None:
        raise ApplicationError(503)
    return value


DB = Annotated[Database, Depends(database)]


@router.post("/plans/{day}/proposals", status_code=201)
def propose(
    day: date, owner: Owner, db: DB, key: IdempotencyKey, body: Disruption
) -> dict[str, object]:
    return Planner(db).propose(owner, day, key, body)


@router.post("/plan-proposals/{identifier}/decisions")
def decide(
    identifier: UUID, owner: Owner, db: DB, key: IdempotencyKey, body: Decision
) -> dict[str, object]:
    return Planner(db).decide(owner, identifier, key, body)


@router.get("/today")
def today(owner: Owner, db: DB, date: date | None = None) -> dict[str, object]:
    return TodayService(db).today(owner, date)


@router.post("/mode")
def mode(owner: Owner, db: DB, key: IdempotencyKey, body: ModeInput) -> dict[str, object]:
    return TodayService(db).mode(owner, key, body)


@router.get("/plans/{day}")
def plan(owner: Owner, db: DB, day: date) -> dict[str, object]:
    return TodayService(db).plan(owner, day)


@router.post("/plans/{day}/items", status_code=201)
def add_item(
    owner: Owner, db: DB, key: IdempotencyKey, day: date, body: PlanItemCreate
) -> dict[str, object]:
    return TodayService(db).add_item(owner, day, key, body)


@router.patch("/plan-items/{identifier}")
def edit_item(
    owner: Owner, db: DB, identifier: UUID, body: PlanItemEdit
) -> dict[str, object] | None:
    return TodayService(db).change_item(owner, identifier, body.expected_plan_version, body.changes)


@router.delete("/plan-items/{identifier}", status_code=204)
def delete_item(
    owner: Owner,
    db: DB,
    identifier: UUID,
    expected_plan_version: Annotated[int, Query(ge=1, lt=2147483647)],
) -> Response:
    TodayService(db).change_item(owner, identifier, expected_plan_version, None)
    return Response(status_code=204)


@router.get("/work-notes")
def notes(
    owner: Owner,
    db: DB,
    start: Start = None,
    end: End = None,
    limit: Limit = 20,
    cursor: UUID | None = None,
) -> Page:
    return JournalService(db).list(owner, start, end, limit, cursor)


@router.get("/work-notes/{identifier}")
def note(owner: Owner, db: DB, identifier: UUID) -> dict[str, object]:
    return JournalService(db).get(owner, identifier)


@router.post("/work-notes", status_code=201)
def add_note(owner: Owner, db: DB, key: IdempotencyKey, body: NoteInput) -> dict[str, object]:
    return JournalService(db).create(owner, key, body)


@router.patch("/work-notes/{identifier}")
def edit_note(owner: Owner, db: DB, identifier: UUID, body: EditNote) -> dict[str, object]:
    return JournalService(db).edit(owner, identifier, body)


@router.delete("/work-notes/{identifier}", status_code=204)
def remove_note(owner: Owner, db: DB, identifier: UUID, expected: Expected) -> Response:
    JournalService(db).delete(owner, identifier, expected)
    return Response(status_code=204)


@router.post("/journal/summaries")
def summary(owner: Owner, db: DB, body: SummaryInput) -> dict[str, object]:
    return JournalService(db).summarize(owner, body)


@router.get("/habits")
def habits(owner: Owner, db: DB, limit: Limit = 20, cursor: UUID | None = None) -> Page:
    return HabitService(db).list(owner, limit, cursor)


@router.post("/habits", status_code=201)
def add_habit(owner: Owner, db: DB, key: IdempotencyKey, body: HabitInput) -> dict[str, object]:
    return HabitService(db).create(owner, key, body)


@router.patch("/habits/{identifier}")
def edit_habit(owner: Owner, db: DB, identifier: UUID, body: HabitEdit) -> dict[str, object]:
    return HabitService(db).update(owner, identifier, body)


@router.delete("/habits/{identifier}", status_code=204)
def remove_habit(owner: Owner, db: DB, identifier: UUID) -> Response:
    HabitService(db).delete(owner, identifier)
    return Response(status_code=204)


@router.get("/habit-logs")
def logs(
    owner: Owner, db: DB, habit_id: UUID, date: date, limit: Limit = 20, cursor: UUID | None = None
) -> Page:
    return HabitService(db).logs(owner, habit_id, date, limit, cursor)


@router.post("/habit-logs", status_code=201)
def add_log(owner: Owner, db: DB, key: IdempotencyKey, body: LogInput) -> dict[str, object]:
    return HabitService(db).log(owner, key, body)


@router.patch("/habit-logs/{identifier}")
def edit_log(owner: Owner, db: DB, identifier: UUID, body: LogEdit) -> dict[str, object]:
    return HabitService(db).edit_log(owner, identifier, body)


@router.delete("/habit-logs/{identifier}", status_code=204)
def undo_log(owner: Owner, db: DB, identifier: UUID, expected: Expected) -> Response:
    HabitService(db).undo(owner, identifier, expected)
    return Response(status_code=204)


@router.post("/reminder-previews")
def preview(owner: Owner, db: DB, key: IdempotencyKey, body: ReminderPreview) -> dict[str, object]:
    return ReminderService(db).preview(owner, key, body)


@router.post("/reminders", status_code=201)
def confirm(owner: Owner, db: DB, key: IdempotencyKey, body: Confirm) -> dict[str, object]:
    return ReminderService(db).confirm(owner, key, body)


@router.get("/reminders")
def reminders(
    owner: Owner, db: DB, active: bool | None = None, limit: Limit = 20, cursor: UUID | None = None
) -> Page:
    return ReminderService(db).list(owner, active, limit, cursor)


@router.get("/reminders/{identifier}")
def reminder(owner: Owner, db: DB, identifier: UUID) -> dict[str, object]:
    return ReminderService(db).get(owner, identifier)


@router.patch("/reminders/{identifier}")
def edit_reminder(owner: Owner, db: DB, identifier: UUID, body: ReminderEdit) -> dict[str, object]:
    return ReminderService(db).edit(owner, identifier, body)


@router.delete("/reminders/{identifier}", status_code=204)
def cancel_reminder(owner: Owner, db: DB, identifier: UUID, expected: Expected) -> Response:
    ReminderService(db).cancel(owner, identifier, expected)
    return Response(status_code=204)


@router.get("/occurrences")
def occurrences(
    owner: Owner,
    db: DB,
    start: StartsAt,
    end: EndsAt,
    limit: Limit = 20,
    cursor: UUID | None = None,
) -> Page:
    return ReminderService(db).occurrences(owner, start, end, limit, cursor)


@router.post("/occurrences/{identifier}/actions")
def act(
    owner: Owner, db: DB, identifier: UUID, key: IdempotencyKey, body: OccurrenceAction
) -> dict[str, object]:
    return ReminderService(db).act(owner, identifier, key, body)


@router.post("/occurrences/{identifier}/snooze-preview")
def preview_snooze(
    owner: Owner, db: DB, identifier: UUID, body: SnoozePreview
) -> dict[str, object]:
    return ReminderService(db).preview_snooze(owner, identifier, body)
