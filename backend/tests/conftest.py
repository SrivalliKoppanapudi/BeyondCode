import os
from pathlib import Path

import pytest

pytest_plugins = ("tests.postgres",)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    for name in tuple(os.environ):
        if name.upper().startswith("BEYONDCODE_"):
            monkeypatch.delenv(name)
