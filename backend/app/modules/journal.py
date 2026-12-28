from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import AwareDatetime, Field, StrictInt, model_validator
from sqlalchemy import delete, insert, select, update
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session

from app.db.schema import work_notes
from app.modules.owned import (
    OwnedService,
    Page,
    Version,
    check_version,
    date_bounds,
    logged_day,
    owned_row,
    page,
    profile,
    wire,
)
from app.modules.profiles.schemas import Input

Body = Annotated[str, Field(min_length=1, max_length=4000, pattern=r"\S")]
Duration = Annotated[StrictInt, Field(ge=1, le=1440)]


class NoteInput(Input):
    body: Body
    occurred_at: AwareDatetime
    duration_minutes: Duration | None = None


class EditNote(Input):
    expected_version: Version
    body: Body | None = None
    occurred_at: AwareDatetime | None = None
    duration_minutes: Duration | None = None

    @model_validator(mode="after")
    def validate_changes(self) -> EditNote:
        fields = self.model_fields_set - {"expected_version"}
        if not fields or any(getattr(self, key) is None for key in fields - {"duration_minutes"}):
            raise ValueError("Provide valid note changes.")
        return self


class SummaryInput(Input):
    start: Annotated[date, Field(alias="from")]
    end: Annotated[date, Field(alias="to")]
    ai_consent: Annotated[bool, Field(strict=True)] = False


def note_view(row: RowMapping) -> dict[str, object]:
    return wire(row, "id", "body", "occurred_at", "local_date", "duration_minutes", "version") | {
        "indexing_status": "disabled",
    }


def journal_sources(session: Session, owner: UUID, start: date, end: date) -> list[RowMapping]:
    date_bounds(start, end, 7)
    return list(
        session.execute(
            select(work_notes)
            .where(
                work_notes.c.user_id == owner,
                work_notes.c.local_date.between(start, end),
            )
            .order_by(work_notes.c.local_date, work_notes.c.occurred_at, work_notes.c.id)
        ).mappings()
    )


def recorded_summary(rows: list[RowMapping]) -> dict[str, object]:
    durations = [row["duration_minutes"] for row in rows if row["duration_minutes"] is not None]
    return {
        "status": "generated" if rows else "empty",
        "text": "\n".join(f"{row['local_date']}: {row['body']}" for row in rows),
        "source_note_ids": [row["id"] for row in rows],
        "explicit_duration_minutes": sum(durations) if durations else None,
    }


class JournalService(OwnedService):
    def create(self, owner: UUID, key: UUID, body: NoteInput) -> dict[str, object]:
        def operation(session: Session, account: RowMapping, now: datetime) -> dict[str, object]:
            timezone = account["timezone"]
            row = (
                session.execute(
                    insert(work_notes)
                    .values(
                        **body.model_dump(),
                        user_id=owner,
                        timezone_at_log=timezone,
                        local_date=logged_day(body.occurred_at, now, timezone),
                    )
                    .returning(work_notes)
                )
                .mappings()
                .one()
            )
            return note_view(row)

        return self.post(
            owner,
            "work_notes.create",
            key,
            body,
            201,
            operation,
            replay_resource=(work_notes, note_view),
        )

    def list(
        self, owner: UUID, start: date | None, end: date | None, limit: int, cursor: UUID | None
    ) -> Page:
        date_bounds(start, end)
        with self.database.transaction(owner) as session:
            profile(session, owner)
            query = select(work_notes).where(work_notes.c.user_id == owner)
            if start is not None:
                query = query.where(work_notes.c.local_date >= start)
            if end is not None:
                query = query.where(work_notes.c.local_date <= end)
            return page(session, work_notes, query, limit, cursor, note_view)

    def get(self, owner: UUID, identifier: UUID) -> dict[str, object]:
        with self.database.transaction(owner) as session:
            profile(session, owner)
            return note_view(owned_row(session, work_notes, owner, identifier))

    def edit(self, owner: UUID, identifier: UUID, body: EditNote) -> dict[str, object]:
        now = self.clock()
        with self.database.transaction(owner) as session:
            profile(session, owner, lock=True)
            row = owned_row(session, work_notes, owner, identifier)
            check_version(row, body.expected_version)
            values = body.model_dump(exclude_unset=True, exclude={"expected_version"})
            if body.occurred_at is not None:
                values["local_date"] = logged_day(body.occurred_at, now, row["timezone_at_log"])
            updated = (
                session.execute(
                    update(work_notes)
                    .where(
                        work_notes.c.id == identifier,
                        work_notes.c.user_id == owner,
                    )
                    .values(**values, version=body.expected_version + 1, updated_at=now)
                    .returning(work_notes)
                )
                .mappings()
                .one()
            )
            return note_view(updated)

    def delete(self, owner: UUID, identifier: UUID, expected: int) -> None:
        with self.database.transaction(owner) as session:
            profile(session, owner, lock=True)
            check_version(owned_row(session, work_notes, owner, identifier), expected)
            session.execute(
                delete(work_notes).where(
                    work_notes.c.id == identifier,
                    work_notes.c.user_id == owner,
                )
            )

    def summarize(self, owner: UUID, body: SummaryInput) -> dict[str, object]:
        with self.database.transaction(owner) as session:
            profile(session, owner)
            return recorded_summary(journal_sources(session, owner, body.start, body.end))
