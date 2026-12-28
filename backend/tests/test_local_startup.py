"""R15 verify cold local PostgreSQL startup without relaxing hosted defaults."""

import pytest
from sqlalchemy import event

from app.db.session import Database


@pytest.mark.parametrize(("host", "expected"), [("127.0.0.1", 15), ("db.example.invalid", 3)])
def test_disposable_connection_budget(host: str, expected: int) -> None:
    database = Database(f"postgresql+psycopg://{host}/postgres?connect_timeout=15")

    class Captured(Exception):
        pass

    @event.listens_for(database.engine, "do_connect")
    def intercept(
        dialect: object, connection: object, args: object, options: dict[str, object]
    ) -> None:
        assert int(str(options["connect_timeout"])) == expected
        raise Captured

    with pytest.raises(Captured):
        database.ready()
