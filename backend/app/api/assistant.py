from datetime import UTC, datetime, time, timedelta
from threading import Lock
from time import monotonic
from typing import cast
from uuid import UUID

from fastapi import APIRouter, Request

from app.api.core import DB
from app.api.profiles import IdempotencyKey, Owner
from app.core.config import Settings
from app.core.errors import ApplicationError
from app.modules.adaptive import Disruption, Planner
from app.modules.assistant import Message, groq, interpret
from app.modules.owned import profile, zone
from app.modules.reminders import ReminderPreview, ReminderService
from app.modules.search import Query, search
from app.modules.today import TodayService

router = APIRouter()
recent: dict[UUID, float] = {}
guard = Lock()


@router.post("/assistant/messages")
def assistant(
    request: Request, owner: Owner, db: DB, key: IdempotencyKey, body: Message
) -> dict[str, object]:
    settings = cast(Settings, request.app.state.settings)
    with db.transaction(owner) as session:
        account = profile(session, owner)
        if not account["ai_consent_at"]:
            raise ApplicationError(
                403,
                "consent_required",
                "Allow external processing in Settings before sending messages.",
            )
    if not settings.groq_api_key or not settings.groq_model:
        raise ApplicationError(
            503, "provider_unavailable", "Groq is not configured. Direct controls remain available."
        )
    with guard:
        tick = monotonic()
        if tick - recent.get(owner, -10) < 2:
            raise ApplicationError(429)
        if len(recent) >= 1024:
            recent.pop(next(iter(recent)))
        recent[owner] = tick
    tz = zone(account["timezone"])
    now = datetime.now(tz)
    model = settings.groq_model
    secret = settings.groq_api_key.get_secret_value()
    message = (body.message + " " + body.clarification).strip()
    choice = interpret(message, now, lambda value: groq(value, model, secret, now))
    clarify: dict[str, object] = {
        "status": "needs_clarification",
        "text": "Give one action, exact activity and time. For reminders include today or tomorrow and once or daily.",
    }
    if choice.tool == "clarify":
        return clarify
    if choice.tool in ("recall", "notes", "resources"):
        query = Query(query=(choice.title or message)[:500])
        return {
            "status": "answer",
            "items": search(
                db,
                owner,
                "memory"
                if choice.tool == "recall"
                else "note"
                if choice.tool == "notes"
                else "resource",
                query,
            ),
        }
    today = TodayService(db).today(owner, None)
    if choice.tool in ("reminder", "plan"):
        if not choice.clock:
            return clarify
        day = now.date() + timedelta(days=int(choice.day == "tomorrow"))
        at = datetime.combine(day, time.fromisoformat(choice.clock), tz)
        if (
            at.astimezone(UTC).astimezone(tz) != at
            or at.utcoffset() != at.replace(fold=1).utcoffset()
        ):
            return clarify
        if choice.tool == "plan":
            plan = today["plan"]
            if not isinstance(plan, dict):
                raise ApplicationError(409)
            proposal = Planner(db).propose(
                owner, day, key, Disruption(expected_plan_version=plan["version"], busy_until=at)
            )
            return {"status": "plan", "plan": proposal}
        if choice.title.casefold() not in message.casefold():
            return clarify
        recurrence = (
            {"kind": "once", "at": at}
            if choice.repeat == "once"
            else {
                "kind": "daily",
                "local_time": choice.clock,
                "timezone": account["timezone"],
                "starts_on": day,
            }
        )
        reminder = ReminderPreview.model_validate(
            {
                "reminders": [
                    {"title": choice.title, "category": choice.category, "recurrence": recurrence}
                ]
            }
        )
        draft = ReminderService(db).preview(owner, key, reminder)
        return {
            "status": "reminder",
            "action_id": draft["action_id"],
            "text": f"{choice.title} · {choice.category} · {choice.repeat} · {at.isoformat()}",
        }
    if choice.tool in ("water", "habit"):
        habits = today["habit_progress"]
        if isinstance(habits, list):
            matches = [
                h
                for h in habits
                if (
                    h["kind"] == "hydration"
                    if choice.tool == "water"
                    else h["title"].casefold() == choice.title.casefold()
                )
            ]
            if len(matches) == 1:
                return {
                    "status": "habit",
                    "habit_id": matches[0]["habit_id"],
                    "text": "Log one serving or completion of " + matches[0]["title"] + "?",
                }
        return clarify
    if not choice.title or choice.title.casefold() not in message.casefold():
        return clarify
    return {"status": choice.tool, "text": choice.title}
