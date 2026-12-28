import os
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy.engine import URL, make_url

ROOT = Path(__file__).resolve().parents[1]


def dsn(url: URL) -> str:
    return url.set(drivername="postgresql").render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def postgres() -> Iterator[tuple[URL, URL]]:
    raw_url = os.environ.get("TEST_POSTGRES_URL")
    if not raw_url:
        if os.environ.get("CI") == "true":
            pytest.fail("CI must provide TEST_POSTGRES_URL.")
        pytest.skip("Set TEST_POSTGRES_URL for real PostgreSQL integration tests.")
    url = make_url(raw_url)
    if url.host not in {"127.0.0.1", "localhost", "::1"}:
        pytest.fail("Integration tests require a disposable loopback PostgreSQL instance.")
    name = f"beyondcode_test_{uuid4().hex}"
    database = url.set(database=name).update_query_dict({"connect_timeout": "15"})
    api_password = "local-integration-fixture-only"
    api = database.set(username="beyondcode_api", password=api_password)
    with psycopg.connect(dsn(url), autocommit=True) as admin:
        for role in (
            "anon",
            "authenticated",
            "service_role",
            "beyondcode_api",
            "beyondcode_worker",
        ):
            if not admin.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,)).fetchone():
                admin.execute(
                    sql.SQL("CREATE ROLE {} NOLOGIN NOBYPASSRLS").format(sql.Identifier(role))
                )
                if role in {"beyondcode_api", "beyondcode_worker"}:
                    admin.execute(
                        sql.SQL("ALTER ROLE {} LOGIN PASSWORD {}").format(
                            sql.Identifier(role), sql.Literal(api_password)
                        )
                    )
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            with psycopg.connect(dsn(database)) as conn:
                conn.execute("CREATE SCHEMA auth")
                conn.execute("CREATE TABLE auth.users (id uuid PRIMARY KEY)")
            config = Config(str(ROOT / "alembic.ini"))
            config.set_main_option("prepend_sys_path", str(ROOT).replace("%", "%%"))
            with pytest.MonkeyPatch.context() as patch:
                patch.setenv(
                    "BEYONDCODE_MIGRATION_URL", database.render_as_string(hide_password=False)
                )
                command.upgrade(config, "head")
                yield database, api
                command.downgrade(config, "base")
            with psycopg.connect(dsn(database)) as conn:
                assert conn.execute("SELECT to_regclass('beyondcode.profiles')").fetchone() == (
                    None,
                )
                assert conn.execute("SELECT count(*) FROM auth.users").fetchone() is not None
        finally:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))
