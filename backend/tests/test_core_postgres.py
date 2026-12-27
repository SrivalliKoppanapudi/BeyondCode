from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import jwt
import psycopg
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy.engine import URL

from app.core.auth import SupabaseAuth
from app.core.config import Settings
from app.db.session import Database
from app.main import create_app
from app.modules.delivery import Delivery
from app.worker import ReminderWorker
from tests.http_client import open_client
from tests.postgres import dsn
from tests.test_postgres_profiles import ONBOARD, PROJECT, Owners, token
from tests.test_postgres_profiles import owners as owners

pytestmark = pytest.mark.postgres
PREFIX = "/api/v1"
WEBHOOK_VALUE = "synthetic-webhook-value-for-ci"
WEBHOOK = {"X-Telegram-Bot-Api-Secret-Token": WEBHOOK_VALUE}


def application(
    postgres: tuple[URL, URL], monkeypatch: pytest.MonkeyPatch, pair: Owners
) -> tuple[FastAPI, list[dict[str, str]]]:
    settings = Settings(
        environment="testing",
        supabase_url=PROJECT,
        database_url=SecretStr(postgres[1].render_as_string(hide_password=False)),
        telegram_bot_username="disposable_test_bot",
        telegram_webhook_secret=SecretStr(WEBHOOK_VALUE),
    )
    private = ec.generate_private_key(ec.SECP256R1())
    raw = jwt.algorithms.ECAlgorithm.to_jwk(private.public_key(), as_dict=True)
    public = jwt.PyJWK({**raw, "kid": "test-key", "alg": "ES256"})
    monkeypatch.setattr(SupabaseAuth, "_resolve_key", lambda _self, _kid, _alg: public)
    return create_app(settings), [
        {"Authorization": f"Bearer {token(pair[name], private)}"} for name in ("first", "second")
    ]


def idempotent(headers: dict[str, str]) -> dict[str, str]:
    return headers | {"Idempotency-Key": str(uuid4())}


async def onboard(client: AsyncClient, headers: dict[str, str]) -> None:
    response = await client.post(
        f"{PREFIX}/onboarding",
        headers=idempotent(headers),
        json={
            **ONBOARD,
            "timezone": "UTC",
            "habits": [],
            "reminders_enabled": True,
            "interests": ["Reading"],
        },
    )
    assert response.status_code == 201, response.text


async def reminder(client: AsyncClient, headers: dict[str, str], **body: object) -> dict[str, Any]:
    preview = await client.post(
        f"{PREFIX}/reminder-previews", headers=idempotent(headers), json=body
    )
    assert preview.status_code == 200, preview.text
    key = idempotent(headers)
    payload = {"action_id": preview.json()["action_id"]}
    result = await client.post(f"{PREFIX}/reminders", headers=key, json=payload)
    assert result.status_code == 201, result.text
    replay = await client.post(f"{PREFIX}/reminders", headers=key, json=payload)
    assert replay.json() == result.json()
    already = await client.post(f"{PREFIX}/reminders", headers=idempotent(headers), json=payload)
    assert already.status_code == 409
    return dict(result.json())


@pytest.mark.anyio
async def test_r02_r05_r06_r08_owned_activity(
    postgres: tuple[URL, URL], owners: Owners, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, (first, second) = application(postgres, monkeypatch, owners)
    now = datetime.now(UTC).replace(microsecond=0)
    day = now.date().isoformat()
    async with open_client(app) as client:
        await onboard(client, first)
        await onboard(client, second)
        start = (now + timedelta(days=1)).replace(hour=14, minute=0, second=0)
        schedule_day = start.date().isoformat()
        payload = {
            "expected_plan_version": 1,
            "item": {
                "title": "Write report",
                "category": "work",
                "starts_at": start.isoformat(),
                "ends_at": (start + timedelta(hours=1)).isoformat(),
            },
        }
        task = await client.post(
            f"{PREFIX}/plans/{schedule_day}/items", headers=idempotent(first), json=payload
        )
        assert task.status_code == 201, task.text
        plan = (await client.get(f"{PREFIX}/plans/{schedule_day}", headers=first)).json()
        item = plan["items"][0]["id"]
        conflict = await client.post(
            f"{PREFIX}/plans/{schedule_day}/items",
            headers=idempotent(first),
            json=payload | {"expected_plan_version": plan["version"]},
        )
        assert conflict.status_code == 409, conflict.text
        change = {"expected_plan_version": plan["version"], "changes": {"status": "completed"}}
        assert (
            await client.patch(f"{PREFIX}/plan-items/{item}", headers=second, json=change)
        ).status_code == 404
        assert (
            await client.patch(f"{PREFIX}/plan-items/{item}", headers=first, json=change)
        ).status_code == 200
        assert (
            await client.delete(
                f"{PREFIX}/plan-items/{item}",
                headers=first,
                params={"expected_plan_version": plan["version"]},
            )
        ).status_code == 409

        note_data = {
            "body": "Recorded a report draft",
            "occurred_at": now.isoformat(),
            "duration_minutes": 25,
        }
        note_key = idempotent(first)
        note = await client.post(f"{PREFIX}/work-notes", headers=note_key, json=note_data)
        assert note.status_code == 201, note.text
        identifier = note.json()["id"]
        path = f"{PREFIX}/work-notes/{identifier}"
        assert (await client.get(path, headers=second)).status_code == 404
        assert (await client.get(path, headers=first)).json()["body"] == note_data["body"]
        assert (
            await client.patch(
                path, headers=first, json={"expected_version": 1, "body": "Reviewed draft"}
            )
        ).status_code == 200
        assert (
            await client.get(f"{PREFIX}/work-notes", headers=first, params={"from": day, "to": day})
        ).json()["items"][0]["id"] == identifier
        summary = await client.post(
            f"{PREFIX}/journal/summaries",
            headers=first,
            json={"from": (now.date() - timedelta(days=6)).isoformat(), "to": day},
        )
        assert summary.json()["explicit_duration_minutes"] == 25
        assert summary.json()["source_note_ids"] == [identifier]
        assert (
            await client.post(
                f"{PREFIX}/journal/summaries", headers=first, json={"from": day, "to": "2020-01-01"}
            )
        ).status_code == 422

        water = await client.post(
            f"{PREFIX}/habits",
            headers=idempotent(first),
            json={"kind": "hydration", "title": "Water", "target_ml": 200, "serving_ml": 200},
        )
        assert water.status_code == 201, water.text
        water_id = water.json()["id"]
        assert (
            await client.patch(
                f"{PREFIX}/habits/{water_id}",
                headers=first,
                json={"expected_version": 1, "serving_ml": 0},
            )
        ).status_code == 422
        second_water = await client.post(
            f"{PREFIX}/habits",
            headers=idempotent(first),
            json={"kind": "hydration", "title": "Water 2", "target_ml": 200, "serving_ml": 200},
        )
        assert second_water.status_code == 409
        almonds = await client.post(
            f"{PREFIX}/habits",
            headers=idempotent(first),
            json={"kind": "daily", "title": "Almonds"},
        )
        assert almonds.status_code == 201, almonds.text
        almond_log = {"habit_id": almonds.json()["id"], "occurred_at": now.isoformat()}
        done = await client.post(f"{PREFIX}/habit-logs", headers=idempotent(first), json=almond_log)
        assert done.status_code == 201, done.text
        duplicate = await client.post(
            f"{PREFIX}/habit-logs", headers=idempotent(first), json=almond_log
        )
        assert duplicate.json()["log"]["id"] == done.json()["log"]["id"]

        upcoming = now + timedelta(minutes=25)
        if upcoming.date() != now.date():
            upcoming = now + timedelta(seconds=8)
        payload = {
            "reminders": [
                {
                    "title": "Drink serving",
                    "category": "personal",
                    "habit_id": water_id,
                    "recurrence": {"kind": "once", "at": upcoming.isoformat()},
                },
                {
                    "title": "Review backlog",
                    "category": "work",
                    "recurrence": {"kind": "once", "at": upcoming.isoformat()},
                },
            ]
        }
        scheduled = await reminder(client, first, **payload)
        hydration_occurrence = scheduled["occurrences"][0]["id"]
        water_log = {"habit_id": water_id, "occurred_at": now.isoformat()}
        assert (
            await client.post(f"{PREFIX}/habit-logs", headers=idempotent(second), json=water_log)
        ).status_code == 404
        logged = await client.post(
            f"{PREFIX}/habit-logs", headers=idempotent(first), json=water_log
        )
        assert logged.status_code == 201, logged.text
        log_id = logged.json()["log"]["id"]
        assert (
            await client.get(
                f"{PREFIX}/habit-logs", headers=first, params={"habit_id": water_id, "date": day}
            )
        ).json()["items"][0]["id"] == log_id
        dashboard = (
            await client.get(f"{PREFIX}/today", headers=first, params={"date": day})
        ).json()
        assert dashboard["activity_summary"]["explicit_duration_minutes"] == 25
        assert dashboard["plan"]["items"] == []
        planned = (
            await client.get(f"{PREFIX}/today", headers=first, params={"date": schedule_day})
        ).json()
        assert planned["plan"]["items"][0]["status"] == "completed"
        assert hydration_occurrence not in {row["id"] for row in dashboard["upcoming_reminders"]}
        assert (
            await client.delete(
                f"{PREFIX}/habit-logs/{log_id}", headers=first, params={"expected_version": 1}
            )
        ).status_code == 204
        dashboard = (await client.get(f"{PREFIX}/today", headers=first)).json()
        assert hydration_occurrence in {row["id"] for row in dashboard["upcoming_reminders"]}
        mode = await client.post(
            f"{PREFIX}/mode",
            headers=idempotent(first),
            json={"mode": "personal", "expected_version": 1},
        )
        assert mode.status_code == 200, mode.text
        assert mode.json()["suggestion"] == {"text": "Reading", "source": "preferences"}
        assert mode.json()["suppressed_count"] == 1
        resumed = await client.post(
            f"{PREFIX}/mode",
            headers=idempotent(first),
            json={"mode": "work", "expected_version": 2},
        )
        assert resumed.json()["profile"]["mode"] == "work"
        assert (
            await client.delete(path, headers=first, params={"expected_version": 2})
        ).status_code == 204
        assert (await client.get(path, headers=first)).status_code == 404
        assert (
            await client.post(f"{PREFIX}/work-notes", headers=note_key, json=note_data)
        ).status_code == 404


class FakeTelegram:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []
        self.results = [
            Delivery("transient", "telegram_unavailable"),
            Delivery("accepted", provider_message_id="17"),
        ]

    def send(self, chat: str, title: str) -> Delivery:
        self.calls.append((chat, title))
        return self.results.pop(0)


@pytest.mark.anyio
async def test_r04_worker_claim_recovery_retries_and_telegram_link(
    postgres: tuple[URL, URL], owners: Owners, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, (first, second) = application(postgres, monkeypatch, owners)
    now = datetime.now(UTC).replace(microsecond=0)
    due = now + timedelta(minutes=3)
    async with open_client(app) as client:
        await onboard(client, first)
        await onboard(client, second)
        link = await client.post(
            f"{PREFIX}/telegram/link-tokens", headers=idempotent(first), json={}
        )
        assert link.status_code == 201, link.text
        start = link.json()["link_url"].split("?start=", 1)[1]
        update = {
            "update_id": 1234,
            "message": {
                "chat": {"id": 812, "type": "private"},
                "from": {"id": 812},
                "text": f"/start {start}",
            },
        }
        webhook = f"{PREFIX}/telegram/webhook"
        assert (await client.post(webhook, json=update)).status_code == 403
        assert (
            await client.post(webhook, headers=WEBHOOK, json={"update_id": -1})
        ).status_code == 422
        for event in [update, update, update | {"update_id": 1235}]:
            assert (await client.post(webhook, headers=WEBHOOK, json=event)).status_code == 204
        assert (await client.get(f"{PREFIX}/telegram/connection", headers=first)).json()[
            "connected"
        ]
        assert not (await client.get(f"{PREFIX}/telegram/connection", headers=second)).json()[
            "connected"
        ]

        result = await reminder(
            client,
            first,
            reminders=[
                {
                    "title": "Send reminder",
                    "category": "personal",
                    "recurrence": {"kind": "once", "at": due.isoformat()},
                }
            ],
        )
        occurrence = result["occurrences"][0]["id"]
        reminder_id = result["reminders"][0]["id"]
        assert (
            await client.get(f"{PREFIX}/reminders/{reminder_id}", headers=second)
        ).status_code == 404

        database = Database(
            postgres[1].set(username="beyondcode_worker").render_as_string(hide_password=False)
        )
        sender = FakeTelegram()
        instant = due
        worker = ReminderWorker(database, sender, lambda: instant)
        try:
            with ThreadPoolExecutor(max_workers=2) as executor:
                results = list(executor.map(lambda _n: worker.claim(), range(2)))
            leases = [value for value in results if value is not None]
            assert len(leases) == 1 and str(leases[0].occurrence) == occurrence
            assert worker.prepare(leases[0]) is not None
            assert worker.prepare(leases[0]) is None
            instant += timedelta(seconds=61)
            restarted = ReminderWorker(database, sender, lambda: instant)
            restarted.tick()
            assert not sender.calls
            instant += timedelta(seconds=31)
            restarted.tick()
            assert sender.calls == [("812", "Send reminder")]
            instant += timedelta(seconds=121)
            restarted.tick()
            restarted.tick()
            assert len(sender.calls) == 2
            with psycopg.connect(dsn(postgres[0])) as conn:
                rows = conn.execute(
                    "SELECT outcome FROM beyondcode.notification_attempts WHERE occurrence_id=%s ORDER BY attempt_no",
                    (occurrence,),
                ).fetchall()
                assert rows == [("unknown",), ("transient",), ("accepted",)]
                assert conn.execute(
                    "SELECT status FROM beyondcode.reminder_occurrences WHERE id=%s", (occurrence,)
                ).fetchone() == ("delivered",)
        finally:
            database.engine.dispose()
        assert (
            await client.delete(f"{PREFIX}/telegram/connection", headers=first)
        ).status_code == 204
        assert not (await client.get(f"{PREFIX}/telegram/connection", headers=first)).json()[
            "connected"
        ]


@pytest.mark.anyio
async def test_r04_r05_recurring_settings_actions_and_habit_changes(
    postgres: tuple[URL, URL], owners: Owners, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, (first, second) = application(postgres, monkeypatch, owners)
    now = datetime.now(UTC)
    tomorrow = (now + timedelta(days=1)).date()
    recurrence = {
        "kind": "daily",
        "local_time": "08:00",
        "timezone": "UTC",
        "starts_on": tomorrow.isoformat(),
    }
    async with open_client(app) as client:
        await onboard(client, first)
        await onboard(client, second)
        added = await client.post(
            f"{PREFIX}/habits", headers=idempotent(first), json={"title": "Seeds", "kind": "daily"}
        )
        habit = added.json()["id"]
        assert (await client.get(f"{PREFIX}/habits", headers=first)).json()["items"][0][
            "id"
        ] == habit
        spec = {
            "title": "Seeds",
            "recurrence": recurrence,
            "category": "personal",
            "habit_id": habit,
        }
        confirmed = await reminder(client, first, reminders=[spec], group_title="Breakfast")
        identifier = confirmed["reminders"][0]["id"]
        origin = confirmed["occurrences"][0]
        assert len(confirmed["occurrences"]) == 6
        assert (await client.get(f"{PREFIX}/reminders/{identifier}", headers=first)).json()[
            "version"
        ] == 1
        assert (
            await client.get(f"{PREFIX}/reminders", headers=first, params={"active": "true"})
        ).json()["items"][0]["id"] == identifier
        change = {"expected_version": 1, "changes": {"quiet_start": "07:00", "quiet_end": "09:00"}}
        preview = await client.post(
            f"{PREFIX}/settings/previews", headers=idempotent(first), json=change
        )
        assert len(preview.json()["affected_occurrences"]) == 6
        assert (
            await client.patch(
                f"{PREFIX}/me",
                headers=first,
                json=change | {"preview_id": preview.json()["preview_id"]},
            )
        ).status_code == 200
        bounds = {"from": now.isoformat(), "to": (now + timedelta(days=7)).isoformat()}
        assert (await client.get(f"{PREFIX}/occurrences", headers=second, params=bounds)).json()[
            "items"
        ] == []
        entries = (await client.get(f"{PREFIX}/occurrences", headers=first, params=bounds)).json()[
            "items"
        ]
        current = next(entry for entry in entries if entry["id"] == origin["id"])
        assert current["due_at"][11:16] == "09:00"
        action_path = f"{PREFIX}/occurrences/{origin['id']}"
        snooze = {"expected_version": current["version"], "snooze_until": f"{tomorrow}T08:30:00Z"}
        view = await client.post(action_path + "/snooze-preview", headers=first, json=snooze)
        assert view.status_code == 200, view.text
        assert view.json()["due_at"][11:16] == "09:00"
        action = snooze | {"action": "snooze", "preview_due_at": f"{tomorrow}T10:00:00Z"}
        stale = await client.post(action_path + "/actions", headers=idempotent(first), json=action)
        assert stale.status_code == 409
        action["preview_due_at"] = view.json()["due_at"]
        adjusted = await client.post(
            action_path + "/actions", headers=idempotent(first), json=action
        )
        assert adjusted.status_code == 200, adjusted.text
        version = adjusted.json()["occurrence"]["version"]
        assert (
            await client.post(
                action_path + "/actions",
                headers=idempotent(second),
                json={"action": "complete", "expected_version": version},
            )
        ).status_code == 404
        completed = await client.post(
            action_path + "/actions",
            headers=idempotent(first),
            json={"action": "complete", "expected_version": version},
        )
        assert completed.status_code == 200, completed.text
        assert completed.json()["progress"]["completed"]

        changed_recurrence = {**recurrence, "local_time": "14:00"}
        update = {"expected_version": 1, "changes": {"recurrence": changed_recurrence}}
        missing = await client.patch(f"{PREFIX}/reminders/{identifier}", headers=first, json=update)
        assert missing.json()["error"]["code"] == "preview_required"
        preview = await client.post(
            f"{PREFIX}/reminder-previews",
            headers=idempotent(first),
            json={
                "reminder_id": identifier,
                "expected_version": 1,
                "reminders": [
                    spec | {"recurrence": changed_recurrence, "group_id": confirmed["group_id"]}
                ],
            },
        )
        assert preview.status_code == 200, preview.text
        changed = await client.patch(
            f"{PREFIX}/reminders/{identifier}",
            headers=first,
            json=update | {"action_id": preview.json()["action_id"]},
        )
        assert changed.status_code == 200, changed.text
        assert changed.json()["reminder"]["generation"] == 2
        assert (
            await client.delete(
                f"{PREFIX}/reminders/{identifier}", headers=first, params={"expected_version": 2}
            )
        ).status_code == 204
        assert (
            await client.get(f"{PREFIX}/reminders", headers=first, params={"active": "true"})
        ).json()["items"] == []

        paused = await client.patch(
            f"{PREFIX}/habits/{habit}", headers=first, json={"expected_version": 1, "active": False}
        )
        assert paused.status_code == 200 and not paused.json()["habit"]["active"], paused.text
        assert (
            await client.post(
                f"{PREFIX}/habit-logs",
                headers=idempotent(first),
                json={"habit_id": habit, "occurred_at": now.isoformat()},
            )
        ).status_code == 409
        assert (await client.delete(f"{PREFIX}/habits/{habit}", headers=first)).status_code == 204


@pytest.mark.anyio
async def test_r04_r08_worker_checks_live_suppression_and_connection(
    postgres: tuple[URL, URL], owners: Owners, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, (first, _) = application(postgres, monkeypatch, owners)
    now = datetime.now(UTC).replace(microsecond=0)
    due = now + timedelta(minutes=3)
    dsn_admin = dsn(postgres[0])
    async with open_client(app) as client:
        await onboard(client, first)
        scheduled = await reminder(
            client,
            first,
            reminders=[
                {
                    "title": name,
                    "category": category,
                    "recurrence": {"kind": "once", "at": due.isoformat()},
                }
                for name, category in (("Work", "work"), ("Quiet", "personal"), ("Off", "personal"))
            ],
        )
        scheduled_ids = [item["id"] for item in scheduled["occurrences"]]
        primary = owners["first"]
        database = Database(
            postgres[1].set(username="beyondcode_worker").render_as_string(hide_password=False)
        )
        instant = due
        sender = FakeTelegram()
        worker = ReminderWorker(database, sender, lambda: instant)
        try:
            # Lock two rows so the claimed row can be changed between claim and dispatch.
            for index, field in enumerate(("mode", "quiet", "offline")):
                target = scheduled_ids[index]
                with psycopg.connect(dsn_admin) as connection:
                    connection.execute(
                        "SELECT id FROM beyondcode.reminder_occurrences WHERE id <> %s AND user_id = %s FOR UPDATE",
                        (target, primary),
                    )
                    lease = worker.claim()
                assert lease is not None and str(lease.occurrence) == target
                with psycopg.connect(dsn_admin) as connection:
                    if field == "mode":
                        connection.execute(
                            "UPDATE beyondcode.profiles SET mode='personal' WHERE id=%s", (primary,)
                        )
                    if field == "quiet":
                        connection.execute(
                            "UPDATE beyondcode.profiles SET quiet_start=%s, quiet_end=%s WHERE id=%s",
                            (
                                (due - timedelta(minutes=10)).time(),
                                (due + timedelta(minutes=10)).time(),
                                primary,
                            ),
                        )
                    if field == "offline":
                        connection.execute(
                            "UPDATE beyondcode.profiles SET quiet_start=NULL, quiet_end=NULL WHERE id=%s",
                            (primary,),
                        )
                assert worker.prepare(lease) is None
            assert not sender.calls
            with psycopg.connect(dsn_admin) as connection:
                status = connection.execute(
                    "SELECT status,skip_reason,next_attempt_at FROM beyondcode.reminder_occurrences WHERE id=ANY(%s)",
                    ([UUID(item["id"]) for item in scheduled["occurrences"]],),
                ).fetchall()
                assert {row[1] for row in status} == {"personal_mode", "quiet_hours", None}
                assert {row[0] for row in status} == {"skipped", "pending"}
                assert max(row[2] for row in status) == due + timedelta(minutes=10)
            assert worker.claim() is None
            instant += timedelta(minutes=5)
            lease = worker.claim()
            assert lease is not None
            instant += timedelta(seconds=61)
            worker.recover()
            assert worker.claim() is not None
        finally:
            database.engine.dispose()


@pytest.mark.anyio
async def test_r04_r05_replay_and_version_failure_paths(
    postgres: tuple[URL, URL], owners: Owners, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, (first, second) = application(postgres, monkeypatch, owners)
    now = datetime.now(UTC).replace(microsecond=0)
    async with open_client(app) as client:
        await onboard(client, first)
        await onboard(client, second)
        water = (
            await client.post(
                f"{PREFIX}/habits",
                headers=idempotent(first),
                json={"title": "Water", "kind": "hydration", "serving_ml": 100, "target_ml": 300},
            )
        ).json()
        key = idempotent(first)
        data = {"habit_id": water["id"], "occurred_at": now.isoformat()}
        created = await client.post(f"{PREFIX}/habit-logs", headers=key, json=data)
        assert (
            await client.post(f"{PREFIX}/habit-logs", headers=key, json=data)
        ).json() == created.json()
        assert (
            await client.post(f"{PREFIX}/habit-logs", headers=key, json=data | {"amount_ml": 50})
        ).status_code == 409
        log_path = f"{PREFIX}/habit-logs/{created.json()['log']['id']}"
        assert (
            await client.patch(log_path, headers=first, json={"expected_version": 1})
        ).status_code == 422
        assert (
            await client.patch(
                log_path, headers=second, json={"expected_version": 1, "amount_ml": 300}
            )
        ).status_code == 404
        revised = await client.patch(
            log_path, headers=first, json={"expected_version": 1, "amount_ml": 300}
        )
        assert revised.json()["progress"]["completed"]
        assert (
            await client.delete(log_path, headers=first, params={"expected_version": 1})
        ).status_code == 409
        assert (
            await client.delete(log_path, headers=first, params={"expected_version": 2})
        ).status_code == 204
        assert (
            await client.delete(log_path, headers=first, params={"expected_version": 3})
        ).status_code == 204
        assert (
            await client.patch(
                log_path, headers=first, json={"expected_version": 3, "amount_ml": 250}
            )
        ).status_code == 422
        assert (
            await client.post(
                f"{PREFIX}/habit-logs",
                headers=idempotent(first),
                json=data | {"occurred_at": (now + timedelta(days=1)).isoformat()},
            )
        ).status_code == 422

        once = {
            "title": "Time check",
            "category": "work",
            "recurrence": {"kind": "once", "at": (now + timedelta(hours=2)).isoformat()},
        }
        old = once | {"recurrence": {"kind": "once", "at": (now - timedelta(hours=1)).isoformat()}}
        assert (
            await client.post(
                f"{PREFIX}/reminder-previews", headers=idempotent(first), json={"reminders": [old]}
            )
        ).status_code == 422
        stale_preview = await client.post(
            f"{PREFIX}/reminder-previews", headers=idempotent(first), json={"reminders": [once]}
        )
        assert stale_preview.status_code == 200
        assert (
            await client.post(
                f"{PREFIX}/reminders",
                headers=idempotent(second),
                json={"action_id": stale_preview.json()["action_id"]},
            )
        ).status_code == 404
        assert (
            await client.post(
                f"{PREFIX}/mode",
                headers=idempotent(first),
                json={"mode": "work", "expected_version": 1},
            )
        ).status_code == 200
        assert (
            await client.post(
                f"{PREFIX}/reminders",
                headers=idempotent(first),
                json={"action_id": stale_preview.json()["action_id"]},
            )
        ).status_code == 409
        reminder_data = await reminder(client, first, reminders=[once])
        occ = reminder_data["occurrences"][0]
        path = f"{PREFIX}/occurrences/{occ['id']}"
        assert (
            await client.post(
                path + "/snooze-preview",
                headers=first,
                json={"snooze_until": now.isoformat(), "expected_version": occ["version"]},
            )
        ).status_code == 422
        assert (
            await client.post(
                path + "/actions",
                headers=idempotent(first),
                json={"action": "snooze", "expected_version": occ["version"]},
            )
        ).status_code == 422
        dismissed = await client.post(
            path + "/actions",
            headers=idempotent(first),
            json={"action": "dismiss", "expected_version": occ["version"]},
        )
        assert dismissed.status_code == 200
        assert (
            await client.post(
                path + "/actions",
                headers=idempotent(first),
                json={"action": "dismiss", "expected_version": occ["version"]},
            )
        ).status_code == 200
        assert (
            await client.post(
                path + "/actions",
                headers=idempotent(first),
                json={
                    "action": "complete",
                    "expected_version": dismissed.json()["occurrence"]["version"],
                },
            )
        ).status_code == 409
        assert (
            await client.post(
                path + "/snooze-preview",
                headers=first,
                json={
                    "snooze_until": (now + timedelta(hours=3)).isoformat(),
                    "expected_version": dismissed.json()["occurrence"]["version"],
                },
            )
        ).status_code == 409
        resource = f"{PREFIX}/reminders/{reminder_data['reminders'][0]['id']}"
        assert (
            await client.patch(resource, headers=first, json={"expected_version": 1, "changes": {}})
        ).status_code == 422
        assert (
            await client.patch(
                resource, headers=first, json={"expected_version": 1, "changes": {"title": None}}
            )
        ).status_code == 422
        renamed = await client.patch(
            resource,
            headers=first,
            json={"expected_version": 1, "changes": {"title": "Check time"}},
        )
        assert renamed.status_code == 200 and renamed.json()["affected_occurrences"] == 0
        assert (
            await client.delete(resource, headers=first, params={"expected_version": 2})
        ).status_code == 204
        assert (
            await client.delete(resource, headers=first, params={"expected_version": 3})
        ).status_code == 204


@pytest.mark.anyio
async def test_r02_plan_edits_reschedule_and_cancel_linked_future_occurrences(
    postgres: tuple[URL, URL], owners: Owners, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, (first, second) = application(postgres, monkeypatch, owners)
    now = datetime.now(UTC)
    start = (now + timedelta(days=1)).replace(hour=13, minute=0, second=0, microsecond=0)
    day = start.date().isoformat()
    finish = start + timedelta(hours=1)
    async with open_client(app) as client:
        await onboard(client, first)
        await onboard(client, second)
        item = {
            "title": "Fixed window",
            "category": "personal",
            "starts_at": start.isoformat(),
            "ends_at": finish.isoformat(),
            "fixed": True,
        }
        payload = {"expected_plan_version": 1, "item": item}
        assert (
            await client.post(
                f"{PREFIX}/plans/{day}/items",
                headers=idempotent(first),
                json=payload | {"item": item | {"ends_at": start.isoformat()}},
            )
        ).status_code == 422
        plan = await client.post(
            f"{PREFIX}/plans/{day}/items", headers=idempotent(first), json=payload
        )
        assert plan.status_code == 201, plan.text
        plan_item = plan.json()["item"]["id"]
        scheduled = await reminder(
            client,
            first,
            reminders=[
                {
                    "title": "Leave on time",
                    "plan_item_id": plan_item,
                    "category": "personal",
                    "recurrence": {"kind": "once", "at": start.isoformat()},
                }
            ],
        )
        slot = scheduled["occurrences"][0]["id"]
        item_path = f"{PREFIX}/plan-items/{plan_item}"
        new_start = start + timedelta(minutes=30)
        new_end = finish + timedelta(minutes=30)
        update = {
            "expected_plan_version": 2,
            "changes": {"starts_at": new_start.isoformat(), "ends_at": new_end.isoformat()},
        }
        changed = await client.patch(item_path, headers=first, json=update)
        assert changed.status_code == 200, changed.text
        with psycopg.connect(dsn(postgres[0])) as conn:
            assert conn.execute(
                "SELECT scheduled_at,due_at FROM beyondcode.reminder_occurrences WHERE id=%s",
                (slot,),
            ).fetchone() == (start, new_start)
        assert (
            await client.delete(item_path, headers=second, params={"expected_plan_version": 3})
        ).status_code == 404
        assert (
            await client.delete(item_path, headers=first, params={"expected_plan_version": 3})
        ).status_code == 204
        with psycopg.connect(dsn(postgres[0])) as conn:
            assert conn.execute(
                "SELECT status,plan_item_id FROM beyondcode.reminder_occurrences WHERE id=%s",
                (slot,),
            ).fetchone() == ("cancelled", None)


@pytest.mark.anyio
async def test_r04_worker_refill_and_expiry_without_delivery(
    postgres: tuple[URL, URL], owners: Owners, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, (first, _) = application(postgres, monkeypatch, owners)
    now = datetime.now(UTC)
    tomorrow = now.date() + timedelta(days=1)
    async with open_client(app) as client:
        await onboard(client, first)
        scheduled = await reminder(
            client,
            first,
            reminders=[
                {
                    "title": "Get outside",
                    "category": "personal",
                    "recurrence": {
                        "kind": "daily",
                        "local_time": "08:00",
                        "timezone": "UTC",
                        "starts_on": tomorrow.isoformat(),
                    },
                }
            ],
        )
        identifier = scheduled["reminders"][0]["id"]
    sender = FakeTelegram()
    database = Database(
        postgres[1].set(username="beyondcode_worker").render_as_string(hide_password=False)
    )
    worker = ReminderWorker(database, sender, lambda: now + timedelta(days=2))
    try:
        worker.tick()
        worker.tick()
    finally:
        database.engine.dispose()
    assert not sender.calls
    with psycopg.connect(dsn(postgres[0])) as conn:
        slots = conn.execute(
            "SELECT local_date,status,skip_reason FROM beyondcode.reminder_occurrences WHERE definition_id=%s ORDER BY local_date",
            (identifier,),
        ).fetchall()
        assert slots[0] == (tomorrow, "skipped", "expired")
        assert slots[-1][0] == now.date() + timedelta(days=8)
        assert len(slots) == 8


@pytest.mark.anyio
async def test_r02_r04_unconfigured_db_and_link_validation() -> None:
    async with open_client(create_app(Settings(environment="testing"))) as client:
        assert (
            await client.post(f"{PREFIX}/telegram/webhook", headers=WEBHOOK, json={})
        ).status_code == 503
