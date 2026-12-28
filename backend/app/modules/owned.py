from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Annotated, cast
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AwareDatetime, BaseModel, Field, StrictInt
from sqlalchemy import Table, select
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select

from app.core.errors import ApplicationError
from app.db.session import Database
from app.modules.profiles.repository import find_profile
from app.modules.profiles.service import (
    active_profile,
    record_response,
    replay_response,
    request_hash,
    utc_now,
)

Version = Annotated[StrictInt, Field(ge=1, lt=2147483647)]
Amount = Annotated[StrictInt, Field(gt=0, le=2147483647)]
Title = Annotated[str, Field(min_length=1, max_length=200)]


class Page(BaseModel):
    items: list[dict[str, object]]
    next_cursor: UUID | None = None


def row_id(row: RowMapping) -> UUID:
    return cast(UUID, row["id"])


def owned_row(session: Session, table: Table, owner: UUID, identifier: UUID) -> RowMapping:
    row = (
        session.execute(
            select(table).where(
                table.c.user_id == owner,
                table.c.id == identifier,
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise ApplicationError(404)
    return row


def wire(row: RowMapping, *keys: str) -> dict[str, object]:
    return {key: row[key] for key in keys}


def page(
    session: Session,
    table: Table,
    query: Select[tuple[RowMapping]],
    limit: int,
    cursor: UUID | None,
    convert: Callable[[RowMapping], dict[str, object]],
) -> Page:
    if cursor is not None:
        query = query.where(table.c.id > cursor)
    rows = list(session.execute(query.order_by(table.c.id).limit(limit + 1)).mappings())
    return Page(
        items=[convert(row) for row in rows[:limit]],
        next_cursor=row_id(rows[limit - 1]) if len(rows) > limit else None,
    )


def zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except ValueError, ZoneInfoNotFoundError:
        raise ApplicationError(422) from None


def check_version(row: RowMapping, expected: int) -> None:
    if row["version"] != expected:
        raise ApplicationError(409, "stale_version", "Refresh and try again.")


def date_bounds(start: date | None, end: date | None, maximum: int = 366) -> None:
    if start and end and (end < start or end - start >= timedelta(days=maximum)):
        raise ApplicationError(422)


def logged_day(at: AwareDatetime, now: datetime, timezone: str) -> date:
    if at > now:
        raise ApplicationError(422)
    return at.astimezone(zone(timezone)).date()


def profile(session: Session, owner: UUID, *, lock: bool = False) -> RowMapping:
    return active_profile(find_profile(session, owner, lock=lock))


class Result(BaseModel):
    data: dict[str, object]


class OwnedService:
    def __init__(self, database: Database, clock: Callable[[], datetime] = utc_now) -> None:
        self.database = database
        self.clock = clock

    def post(
        self,
        owner: UUID,
        route: str,
        key: UUID,
        body: BaseModel,
        status: int,
        operation: Callable[[Session, RowMapping, datetime], dict[str, object]],
        *,
        replay_resource: tuple[Table, Callable[[RowMapping], dict[str, object]]] | None = None,
    ) -> dict[str, object]:
        now = self.clock()
        with self.database.transaction(owner) as session:
            current = profile(session, owner, lock=True)
            fingerprint = request_hash(body)
            replay = replay_response(session, owner, route, key, fingerprint, now)
            if replay is not None:
                previous = Result.model_validate(replay).data
                if replay_resource is not None:
                    table, render = replay_resource
                    return render(owned_row(session, table, owner, UUID(str(previous["id"]))))
                return previous
            result = Result(data=operation(session, current, now))
            stored = Result(data={"id": result.data["id"]}) if replay_resource else result
            record_response(session, owner, route, key, fingerprint, now, status, stored)
            payload: dict[str, object] = result.model_dump(mode="json")["data"]
            return payload
