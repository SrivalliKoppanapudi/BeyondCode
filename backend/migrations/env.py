import os

from alembic import context
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

from app.db.schema import SCHEMA, metadata

raw_url = os.environ.get("BEYONDCODE_MIGRATION_URL")
if not raw_url:
    raise SystemExit("Set BEYONDCODE_MIGRATION_URL to the privileged PostgreSQL connection.")
url = make_url(raw_url)
if url.drivername != "postgresql+psycopg":
    raise SystemExit("Use the postgresql+psycopg migration connection.")


def include_name(name: str | None, type_: str, _parents: dict[str, str | None]) -> bool:
    return type_ != "schema" or name == SCHEMA


def include_object(
    obj: object,
    _name: str,
    type_: str,
    _reflected: bool,
    _other: object,
) -> bool:
    return type_ != "table" or getattr(obj, "schema", None) == SCHEMA


if context.is_offline_mode():
    context.configure(
        url=url, target_metadata=metadata, literal_binds=True, version_table_schema=SCHEMA
    )
    context.execute("CREATE SCHEMA IF NOT EXISTS beyondcode")
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=NullPool, hide_parameters=True)
    try:
        with engine.begin() as connection:
            connection.execute(text("CREATE SCHEMA IF NOT EXISTS beyondcode"))
        with engine.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=metadata,
                version_table_schema=SCHEMA,
                include_schemas=True,
                include_name=include_name,
                include_object=include_object,
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()
