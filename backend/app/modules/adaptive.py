from datetime import UTC, date, datetime, timedelta
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime
from sqlalchemy import insert, select, update
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session

from app.core.errors import ApplicationError
from app.db.schema import daily_plans, plan_items
from app.db.schema import plan_revisions as revisions
from app.db.schema import reminder_occurrences as alerts
from app.modules.owned import OwnedService, Version, check_version, owned_row, zone
from app.modules.profiles.schemas import Input
from app.modules.scheduling import reconcile_owner
from app.modules.today import PlanItemInput, bump_plan, plan_view, sync_linked


class Slot(PlanItemInput):
    id: UUID


class Disruption(Input):
    expected_plan_version: Version
    busy_until: AwareDatetime


class Decision(Input):
    expected_plan_version: Version
    decision: Literal["approve", "reject"]


def conflict(message: str) -> ApplicationError:
    return ApplicationError(409, "schedule_conflict", message)


def revise(items: list[Slot], now: datetime, until: datetime, bed: datetime) -> list[Slot]:
    if not now < until < bed:
        raise conflict("Choose a future end before bedtime.")
    fixed = [
        i
        for i in items
        if i.status != "cancelled" and (i.fixed or i.status != "planned" or i.starts_at <= now)
    ]
    if any(i.status == "planned" and i.ends_at > now and i.starts_at < until for i in fixed):
        raise conflict("The disruption overlaps a fixed or ongoing commitment.")
    result = []
    cursor = until
    for item in items:
        if item in fixed or item.status == "cancelled":
            result.append(item)
            continue
        start = max(item.starts_at, cursor)
        duration = item.ends_at - item.starts_at
        for block in fixed:
            if start < block.ends_at and start + duration > block.starts_at:
                start = block.ends_at
        cursor = start + duration
        if start != item.starts_at:
            if cursor > bed or (item.latest_end_at and cursor > item.latest_end_at):
                raise conflict("No room before bedtime or a time limit. Choose what may move.")
            item = item.model_copy(update={"starts_at": start, "ends_at": cursor})
        result.append(item)
    return result


def snapshot(session: Session, owner: UUID, ids: list[UUID]) -> dict[str, int]:
    return {
        str(row.id): row.version
        for row in session.execute(
            select(alerts.c.id, alerts.c.version)
            .where(alerts.c.user_id == owner, alerts.c.plan_item_id.in_(ids))
            .order_by(alerts.c.id)
            .with_for_update()
        )
    }


class Planner(OwnedService):
    def propose(self, owner: UUID, day: date, key: UUID, body: Disruption) -> dict[str, object]:
        def operation(session: Session, account: RowMapping, now: datetime) -> dict[str, object]:
            tz = zone(account["timezone"])
            plan = plan_view(session, owner, day, account["timezone"])
            if (
                not plan["id"]
                or plan["version"] != body.expected_plan_version
                or day != now.astimezone(tz).date()
                or plan["timezone"] != account["timezone"]
            ):
                raise conflict("Refresh today's schedule.")
            before = [Slot.model_validate(i) for i in list_items(plan)]
            bed = datetime.combine(day, account["bedtime"], tz).astimezone(UTC)
            after = revise(before, now, body.busy_until.astimezone(UTC), bed)
            if before == after:
                raise conflict("No upcoming items need moving.")
            reasons = []
            for old, new in zip(before, after, strict=True):
                if (
                    old != new
                    and new.category == "work"
                    and (
                        account["mode"] == "personal"
                        or day.weekday() not in account["work_days"]
                        or new.ends_at.astimezone(tz).time() > account["work_end"]
                    )
                ):
                    raise conflict("Moving work would cross your personal boundary.")
                reasons.append(
                    "Moved past the disruption or another commitment"
                    if old != new
                    else "Fixed commitment"
                    if old.fixed
                    else "No change needed"
                )
            data = dict(
                before_snapshot=[i.model_dump(mode="json") for i in before],
                after_snapshot=[i.model_dump(mode="json") for i in after],
                reasons=reasons,
                expires_at=now + timedelta(minutes=10),
            )
            identifier = session.scalar(
                insert(revisions)
                .values(
                    **data,
                    user_id=owner,
                    plan_id=plan["id"],
                    base_plan_version=plan["version"],
                    base_preferences_version=account["preferences_version"],
                    status="proposed",
                    conflicts=[],
                    context_refs=snapshot(session, owner, [i.id for i in before]),
                )
                .returning(revisions.c.id)
            )
            return dict(**data, proposal_id=identifier, plan_version=plan["version"])

        return self.post(owner, f"propose.{day}", key, body, 201, operation)

    def decide(self, owner: UUID, identifier: UUID, key: UUID, body: Decision) -> dict[str, object]:
        def operation(session: Session, account: RowMapping, now: datetime) -> dict[str, object]:
            row = owned_row(session, revisions, owner, identifier)
            plan = owned_row(session, daily_plans, owner, row["plan_id"])
            check_version(plan, body.expected_plan_version)
            if (
                row["status"] != "proposed"
                or row["expires_at"] <= now
                or row["base_plan_version"] != plan["version"]
                or row["base_preferences_version"] != account["preferences_version"]
            ):
                raise conflict("This preview is stale. Request a new plan.")
            version = body.expected_plan_version
            status = "rejected"
            if body.decision == "approve":
                before = [Slot.model_validate(i) for i in row["before_snapshot"]]
                if snapshot(session, owner, [i.id for i in before]) != row["context_refs"]:
                    raise conflict("Linked reminders changed.")
                for old, raw in zip(before, row["after_snapshot"], strict=True):
                    new = Slot.model_validate(raw)
                    if old == new:
                        continue
                    if old.starts_at <= now or old.fixed or old.status != "planned":
                        raise conflict("An activity has already started or is locked.")
                    session.execute(
                        update(plan_items)
                        .where(plan_items.c.user_id == owner, plan_items.c.id == old.id)
                        .values(starts_at=new.starts_at, ends_at=new.ends_at, updated_at=now)
                    )
                    sync_linked(session, owner, old.id, account, now, new.starts_at - old.starts_at)
                reconcile_owner(session, owner, account, now)
                version = bump_plan(session, owner, plan, now)
                status = "approved"
            session.execute(
                update(revisions)
                .where(revisions.c.user_id == owner, revisions.c.id == identifier)
                .values(status=status, decided_at=now, updated_at=now)
            )
            return dict(status=status, plan_version=version, proposal_id=identifier)

        return self.post(owner, f"decide.{identifier}", key, body, 200, operation)


def list_items(plan: dict[str, object]) -> list[object]:
    items = plan["items"]
    if not isinstance(items, list):
        raise ApplicationError(500)
    return items
