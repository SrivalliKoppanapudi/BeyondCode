from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from time import perf_counter, sleep
from uuid import UUID, uuid4

from sqlalchemy import or_, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import RowMapping
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.core.config import Settings
from app.core.errors import ApplicationError
from app.core.observability import emit_event
from app.db.schema import (
    notification_attempts,
    profiles,
    reminder_definitions,
    reminder_occurrences,
    telegram_connections,
    worker_heartbeats,
)
from app.db.session import API_ROLE, Database
from app.modules.delivery import Delivery, Sender, TelegramSender
from app.modules.profiles.service import utc_now
from app.modules.scheduling import materialize, quiet_end, suppression

OCCURRENCES = reminder_occurrences
ATTEMPTS = notification_attempts
WORKER_ROLE = text(API_ROLE.text.replace("'beyondcode_api'", "'beyondcode_worker'"))
RETRY_DELAYS = (30, 120, 600, 1800)
ACCOUNT = select(
    profiles.c.id,
    profiles.c.timezone,
    profiles.c.quiet_start,
    profiles.c.quiet_end,
    profiles.c.mode,
    profiles.c.reminders_enabled,
    profiles.c.deleting_at,
)


@dataclass(frozen=True)
class Lease:
    owner: UUID
    occurrence: UUID
    token: UUID


@dataclass(frozen=True)
class Dispatch:
    chat: str
    title: str
    attempt: int


def row_conditions(lease: Lease) -> tuple[ColumnElement[bool], ...]:
    return (
        OCCURRENCES.c.user_id == lease.owner,
        OCCURRENCES.c.id == lease.occurrence,
        OCCURRENCES.c.lease_token == lease.token,
        OCCURRENCES.c.status == "claimed",
    )


class ReminderWorker:
    def __init__(
        self, database: Database, sender: Sender, clock: Callable[[], datetime] = utc_now
    ) -> None:
        self.database = database
        self.sender = sender
        self.clock = clock
        self.refill_cursor: UUID | None = None

    @contextmanager
    def transaction(self) -> Iterator[Session]:
        with self.database.sessions.begin() as session:
            session.execute(text("SET LOCAL statement_timeout = '3000ms'"))
            session.execute(text("SET LOCAL TIME ZONE 0"))
            if not session.scalar(WORKER_ROLE):
                raise ApplicationError(503)
            yield session

    def refill(self) -> None:
        now = self.clock()
        with self.transaction() as session:
            heartbeat = insert(worker_heartbeats).values(role="reminders", last_seen_at=now)
            session.execute(
                heartbeat.on_conflict_do_update(
                    index_elements=[worker_heartbeats.c.role],
                    set_={"last_seen_at": now},
                )
            )
            table = reminder_definitions
            query = select(table).where(table.c.active, table.c.recurrence == "daily")
            if self.refill_cursor is not None:
                query = query.where(table.c.id > self.refill_cursor)
            definitions = list(session.execute(query.order_by(table.c.id).limit(25)).mappings())
            for definition in definitions:
                account = (
                    session.execute(ACCOUNT.where(profiles.c.id == definition["user_id"]))
                    .mappings()
                    .one_or_none()
                )
                if account is not None and not account["deleting_at"]:
                    materialize(session, definition["user_id"], definition, account, now)
            self.refill_cursor = definitions[-1]["id"] if len(definitions) == 25 else None

    def claim(self) -> Lease | None:
        now = self.clock()
        with self.transaction() as session:
            row = (
                session.execute(
                    select(OCCURRENCES)
                    .where(
                        OCCURRENCES.c.status.in_(("pending", "retry_wait")),
                        OCCURRENCES.c.due_at <= now,
                        or_(
                            OCCURRENCES.c.next_attempt_at.is_(None),
                            OCCURRENCES.c.next_attempt_at <= now,
                        ),
                    )
                    .order_by(OCCURRENCES.c.due_at, OCCURRENCES.c.id)
                    .with_for_update(skip_locked=True)
                    .limit(1)
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                return None
            lease = Lease(row["user_id"], row["id"], uuid4())
            session.execute(
                update(OCCURRENCES)
                .where(
                    OCCURRENCES.c.id == lease.occurrence,
                    OCCURRENCES.c.user_id == lease.owner,
                )
                .values(
                    status="claimed",
                    lease_token=lease.token,
                    lease_until=now + timedelta(seconds=60),
                    version=OCCURRENCES.c.version + 1,
                    updated_at=now,
                )
            )
            return lease

    def release(self, session: Session, lease: Lease, now: datetime, **fields: object) -> None:
        session.execute(
            update(OCCURRENCES)
            .where(*row_conditions(lease))
            .values(
                **fields,
                lease_token=None,
                lease_until=None,
                updated_at=now,
                version=OCCURRENCES.c.version + 1,
            )
        )

    def prepare(self, lease: Lease) -> Dispatch | None:
        now = self.clock()
        with self.transaction() as session:
            occurrence = (
                session.execute(
                    select(OCCURRENCES)
                    .where(
                        *row_conditions(lease),
                        OCCURRENCES.c.lease_until > now,
                    )
                    .with_for_update()
                )
                .mappings()
                .one_or_none()
            )
            if occurrence is None:
                return None
            definition = (
                session.execute(
                    select(reminder_definitions).where(
                        reminder_definitions.c.id == occurrence["definition_id"],
                        reminder_definitions.c.user_id == lease.owner,
                    )
                )
                .mappings()
                .one()
            )
            account = session.execute(ACCOUNT.where(profiles.c.id == lease.owner)).mappings().one()
            reason = suppression(session, lease.owner, occurrence, definition, account, now)
            if reason:
                self.release(session, lease, now, status="skipped", skip_reason=reason)
                return None
            if (end := quiet_end(now, account)) is not None:
                expires = occurrence["expires_at"]
                self.release(
                    session,
                    lease,
                    now,
                    status="pending" if end < expires else "skipped",
                    due_at=min(end, expires),
                    next_attempt_at=min(end, expires),
                    skip_reason="quiet_hours",
                )
                return None
            chat = session.scalar(
                select(telegram_connections.c.chat_id).where(
                    telegram_connections.c.user_id == lease.owner,
                    telegram_connections.c.disabled_at.is_(None),
                )
            )
            if chat is None:
                self.release(
                    session,
                    lease,
                    now,
                    status="pending",
                    next_attempt_at=min(now + timedelta(minutes=5), occurrence["expires_at"]),
                )
                return None
            if (
                session.scalar(
                    select(ATTEMPTS.c.id).where(
                        ATTEMPTS.c.user_id == lease.owner,
                        ATTEMPTS.c.occurrence_id == lease.occurrence,
                        ATTEMPTS.c.lease_token == lease.token,
                    )
                )
                is not None
            ):
                return None
            attempt = int(occurrence["attempt_count"]) + 1
            session.execute(
                update(OCCURRENCES).where(*row_conditions(lease)).values(attempt_count=attempt)
            )
            session.execute(
                insert(ATTEMPTS).values(
                    user_id=lease.owner,
                    occurrence_id=lease.occurrence,
                    attempt_no=attempt,
                    lease_token=lease.token,
                    outcome="started",
                    started_at=now,
                )
            )
            return Dispatch(str(chat), str(definition["title"]), attempt)

    def record(
        self, session: Session, lease: Lease, attempt: int, result: Delivery, now: datetime
    ) -> None:
        occurrence = (
            session.execute(
                select(OCCURRENCES)
                .where(
                    *row_conditions(lease),
                )
                .with_for_update()
            )
            .mappings()
            .one_or_none()
        )
        updated = session.scalar(
            update(ATTEMPTS)
            .where(
                ATTEMPTS.c.user_id == lease.owner,
                ATTEMPTS.c.occurrence_id == lease.occurrence,
                ATTEMPTS.c.attempt_no == attempt,
                ATTEMPTS.c.lease_token == lease.token,
                ATTEMPTS.c.outcome == "started",
            )
            .values(
                outcome=result.outcome,
                finished_at=now,
                provider_message_id=result.provider_message_id,
                redacted_error_code=result.error,
            )
            .returning(ATTEMPTS.c.id)
        )
        if updated is None:
            return
        if occurrence is None:
            return
        if result.outcome == "accepted":
            self.release(
                session, lease, now, status="delivered", delivered_at=now, skip_reason=None
            )
        else:
            self.retry(session, lease, occurrence, attempt, result, now)

    def retry(
        self,
        session: Session,
        lease: Lease,
        occurrence: RowMapping,
        attempt: int,
        result: Delivery,
        now: datetime,
    ) -> None:
        expiry = occurrence["expires_at"]
        if attempt <= len(RETRY_DELAYS) and result.outcome != "permanent":
            delay = max(RETRY_DELAYS[attempt - 1], result.retry_after)
            if delay < (expiry - now).total_seconds():
                self.release(
                    session,
                    lease,
                    now,
                    status="retry_wait",
                    next_attempt_at=now + timedelta(seconds=delay),
                )
                return
        self.release(session, lease, now, status="failed", skip_reason=result.error)

    def recover(self) -> None:
        now = self.clock()
        with self.transaction() as session:
            stale = session.execute(
                select(OCCURRENCES)
                .where(
                    OCCURRENCES.c.status == "claimed",
                    OCCURRENCES.c.lease_until <= now,
                )
                .order_by(OCCURRENCES.c.lease_until)
                .limit(25)
                .with_for_update(skip_locked=True)
            ).mappings()
            for row in stale:
                lease = Lease(row["user_id"], row["id"], row["lease_token"])
                started = session.scalar(
                    select(ATTEMPTS.c.attempt_no).where(
                        ATTEMPTS.c.user_id == lease.owner,
                        ATTEMPTS.c.occurrence_id == lease.occurrence,
                        ATTEMPTS.c.lease_token == lease.token,
                        ATTEMPTS.c.outcome == "started",
                    )
                )
                if started is None:
                    self.release(session, lease, now, status="pending", next_attempt_at=now)
                else:
                    self.record(session, lease, started, Delivery("unknown", "lease_expired"), now)

    def tick(self, limit: int = 10) -> None:
        correlation = str(uuid4())
        self.refill()
        self.recover()
        for _ in range(limit):
            lease = self.claim()
            if lease is None:
                return
            dispatch = self.prepare(lease)
            if dispatch is None:
                continue
            began = perf_counter()
            result = self.sender.send(dispatch.chat, dispatch.title)
            with self.transaction() as session:
                self.record(session, lease, dispatch.attempt, result, self.clock())
            emit_event(
                "notification_attempt_finished",
                service_role="worker",
                request_id=correlation,
                outcome=result.outcome,
                error_code=result.error,
                duration_ms=round((perf_counter() - began) * 1000, 2),
            )


def main() -> None:
    settings = Settings()
    url, token, app_url = (
        settings.worker_database_url,
        settings.telegram_bot_token,
        settings.telegram_app_url,
    )
    if not (url and token and app_url):
        raise SystemExit("Set the worker database, Telegram bot token and HTTPS app origin.")
    database = Database(url.get_secret_value(), pool_size=2)
    worker = ReminderWorker(database, TelegramSender(token.get_secret_value(), app_url))
    try:
        while True:
            try:
                worker.tick()
            except SQLAlchemyError, ApplicationError:
                emit_event(
                    "reminder_worker_failure",
                    service_role="worker",
                    request_id=str(uuid4()),
                    error_code="worker_database_unavailable",
                )
            sleep(5)
    except KeyboardInterrupt:
        return
    finally:
        database.engine.dispose()


if __name__ == "__main__":
    main()
