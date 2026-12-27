from collections.abc import Iterator
from contextlib import contextmanager
from threading import Lock
from time import monotonic
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import ApplicationError

API_ROLE = text("""
    SELECT rolname = 'beyondcode_api'
      AND NOT (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb OR rolreplication)
      AND NOT EXISTS (
        SELECT 1 FROM pg_class AS c JOIN pg_namespace AS n ON n.oid = c.relnamespace
        WHERE n.nspname = 'beyondcode' AND pg_has_role(c.relowner, 'MEMBER')
      )
    FROM pg_roles WHERE rolname = current_user
""")
READINESS = text("""
    SELECT current_setting('server_version_num') IS NOT NULL
      AND extensions.vector_dims(CAST('[1]' AS extensions.vector)) = 1
      AND EXISTS (
        SELECT 1 FROM pg_attribute
        WHERE attrelid = 'beyondcode.retrieval_chunks'::regclass
          AND attname = 'embedding'
          AND atttypid = 'extensions.vector'::regtype AND atttypmod = 384
      )
      AND (SELECT relrowsecurity FROM pg_class WHERE oid = 'beyondcode.profiles'::regclass)
      AND has_table_privilege('beyondcode.profiles', 'SELECT')
      AND has_table_privilege('beyondcode.reminder_occurrences', 'INSERT')
      AND to_regprocedure('beyondcode.accept_telegram_start(integer,bytea,text,timestamptz)') IS NOT NULL
""")


class Database:
    def __init__(self, url: str, *, pool_size: int = 3) -> None:
        self.engine = create_engine(
            url,
            pool_size=pool_size,
            max_overflow=0,
            pool_timeout=3,
            pool_pre_ping=True,
            hide_parameters=True,
            connect_args={"connect_timeout": 3},
        )
        self.sessions = sessionmaker(self.engine, expire_on_commit=False)
        self._probe_lock = Lock()
        self._last_probe: tuple[float, bool] = (0, False)

    @contextmanager
    def transaction(self, owner: UUID) -> Iterator[Session]:
        try:
            with self.sessions.begin() as session:
                session.execute(text("SET LOCAL statement_timeout = '3000ms'"))
                session.execute(text("SET LOCAL TIME ZONE 0"))
                if not session.scalar(API_ROLE):
                    raise ApplicationError(503)
                session.execute(
                    text("SELECT set_config('beyondcode.user_id', :owner, true)"),
                    {"owner": str(owner)},
                )
                yield session
        except OperationalError, PoolTimeout:
            raise ApplicationError(503) from None

    def ready(self) -> bool:
        with self._probe_lock:
            expires, previous = self._last_probe
            if monotonic() < expires:
                return previous
            try:
                with self.engine.begin() as connection:
                    connection.execute(text("SET LOCAL statement_timeout = '1500ms'"))
                    available = bool(connection.scalar(API_ROLE) and connection.scalar(READINESS))
            except SQLAlchemyError:
                available = False
            self._last_probe = (monotonic() + 5, available)
            return available
