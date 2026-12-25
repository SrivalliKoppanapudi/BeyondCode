from datetime import datetime
from uuid import UUID

from sqlalchemy import exists, or_, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session

from app.db.schema import (
    assistant_actions,
    idempotency_records,
    plan_items,
    profiles,
    reminder_definitions,
    reminder_occurrences,
)


def lock_onboarding(session: Session, owner: UUID) -> None:
    session.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:owner, 0))"),
        {"owner": str(owner)},
    )


def find_profile(session: Session, owner: UUID, *, lock: bool = False) -> RowMapping | None:
    query = select(profiles).where(profiles.c.id == owner)
    if lock:
        query = query.with_for_update()
    return session.execute(query).mappings().one_or_none()


def has_schedule(session: Session, owner: UUID) -> bool:
    return bool(
        session.scalar(
            select(
                or_(
                    exists().where(
                        reminder_definitions.c.user_id == owner, reminder_definitions.c.active
                    ),
                    exists().where(plan_items.c.user_id == owner, plan_items.c.status == "planned"),
                    exists().where(
                        reminder_occurrences.c.user_id == owner,
                        reminder_occurrences.c.status.in_(("pending", "claimed", "retry_wait")),
                    ),
                )
            )
        )
    )


def find_preview(session: Session, owner: UUID, preview_id: UUID) -> RowMapping | None:
    return (
        session.execute(
            select(assistant_actions)
            .where(
                assistant_actions.c.user_id == owner,
                assistant_actions.c.id == preview_id,
                assistant_actions.c.kind == "settings_preview",
            )
            .with_for_update()
        )
        .mappings()
        .one_or_none()
    )


def replay(
    session: Session,
    owner: UUID,
    route: str,
    key: UUID,
    now: datetime,
) -> RowMapping | None:
    table = idempotency_records
    return (
        session.execute(
            select(table.c.request_hash, table.c.response_body).where(
                table.c.user_id == owner,
                table.c.route_key == route,
                table.c.key == key,
                table.c.expires_at > now,
            )
        )
        .mappings()
        .one_or_none()
    )


def save_response(session: Session, values: dict[str, object], now: datetime) -> None:
    table = idempotency_records
    statement = insert(table).values(**values)
    session.execute(
        statement.on_conflict_do_update(
            index_elements=[table.c.user_id, table.c.route_key, table.c.key],
            set_={
                name: statement.excluded[name]
                for name in (
                    "request_hash",
                    "response_status",
                    "response_body",
                    "expires_at",
                )
            },
            where=table.c.expires_at <= now,
        )
    )
