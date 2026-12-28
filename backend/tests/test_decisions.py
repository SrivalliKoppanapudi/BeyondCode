"""R07 and R13 real restricted-role writes."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy.engine import URL

from app.core.errors import ApplicationError
from app.db.session import Database
from app.modules.adaptive import Decision, Disruption, Planner
from app.modules.today import PlanItemCreate, PlanItemInput, TodayService
from tests.http_client import open_client
from tests.test_core_postgres import application, idempotent, onboard
from tests.test_postgres_profiles import Owners
from tests.test_postgres_profiles import api_database as api_database
from tests.test_postgres_profiles import owners as owners

pytestmark = [pytest.mark.postgres, pytest.mark.anyio]


async def test_r07_decide(
    postgres: tuple[URL, URL],
    owners: Owners,
    api_database: Database,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app, (first, second) = application(postgres, monkeypatch, owners)
    async with open_client(app) as client:
        await onboard(client, first)
        await onboard(client, second)
    now = datetime(2027, 3, 1, 15, tzinfo=UTC)
    day = now.date()
    owner = owners["first"]
    planner = Planner(api_database, lambda: now)
    today = TodayService(api_database, lambda: now)
    h = timedelta(hours=1)
    today.add_item(
        owner,
        day,
        uuid4(),
        PlanItemCreate(
            expected_plan_version=1,
            item=PlanItemInput(
                title="Practice", category="personal", starts_at=now + h, ends_at=now + 2 * h
            ),
        ),
    )

    def preview() -> UUID:
        return UUID(
            str(
                planner.propose(
                    owner, day, uuid4(), Disruption(expected_plan_version=2, busy_until=now + 3 * h)
                )["proposal_id"]
            )
        )

    reject = preview()
    approve = Decision(decision="approve", expected_plan_version=2)
    with pytest.raises(ApplicationError) as denied:
        planner.decide(owners["second"], reject, uuid4(), approve)
    assert denied.value.status == 404
    planner.decide(owner, reject, uuid4(), Decision(decision="reject", expected_plan_version=2))
    assert today.plan(owner, day)["version"] == 2
    stale = preview()
    proposal = preview()
    key = uuid4()
    original = today.plan(owner, day)

    def fail_reconciliation(*args: object) -> None:
        raise RuntimeError("simulated downstream failure")

    with monkeypatch.context() as patch:
        patch.setattr("app.modules.adaptive.sync_linked", fail_reconciliation)
        with pytest.raises(RuntimeError, match="simulated downstream failure"):
            planner.decide(owner, proposal, key, approve)
    assert today.plan(owner, day) == original
    assert planner.decide(owner, proposal, key, approve)["plan_version"] == 3
    assert planner.decide(owner, proposal, key, approve)["plan_version"] == 3
    with pytest.raises(ApplicationError):
        planner.decide(owner, stale, uuid4(), approve)
    items = today.plan(owner, day)["items"]
    assert isinstance(items, list) and items[0]["starts_at"] == now + 3 * h


async def test_r13_explicit(
    postgres: tuple[URL, URL], owners: Owners, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, (first, second) = application(postgres, monkeypatch, owners)
    async with open_client(app) as c:
        await onboard(c, first)
        await onboard(c, second)
        path = "/api/v1/memories"
        data = {"content": "Study after dinner", "confirmed": True}
        assert (await c.post(path, headers=idempotent(first), json=data)).status_code == 403
        assert (
            await c.patch(
                "/api/v1/me",
                headers=first,
                json={
                    "expected_version": 1,
                    "changes": {"memory_consent": True, "memory_retrieval_enabled": True},
                },
            )
        ).status_code == 200
        assert (
            await c.post(path, headers=idempotent(first), json={"content": "unconfirmed"})
        ).status_code == 422
        key = idempotent(first)
        saved = await c.post(path, headers=key, json=data)
        assert saved.status_code == 201, saved.text
        item = path + "/" + saved.json()["id"]
        assert (await c.get(path, headers=second)).json()["items"] == []
        assert (await c.delete(item + "?expected_version=1", headers=second)).status_code == 404
        change = data | {"content": "Weekend reading", "expected_version": 1}
        assert (await c.patch(item, headers=first, json=change)).status_code == 200
        assert (await c.patch(item, headers=first, json=change)).status_code == 409
        assert (await c.delete(item + "?expected_version=2", headers=first)).status_code == 204
        assert (await c.post(path, headers=key, json=data)).status_code == 404
