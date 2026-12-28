from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel
from sqlalchemy import insert, text, update
from sqlalchemy.engine import RowMapping
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApplicationError
from app.db.schema import assistant_actions, daily_plans, habits, profiles
from app.db.session import Database
from app.modules.profiles import repository
from app.modules.profiles.schemas import (
    Onboarding,
    OnboardingResult,
    Preferences,
    PreviewRequest,
    Profile,
    SettingsPreview,
    UpdateRequest,
    parse_time,
)
from app.modules.scheduling import reconcile_owner

SCHEDULE_FIELDS = {
    "timezone",
    "work_days",
    "work_start",
    "work_end",
    "bedtime",
    "wake_time",
    "quiet_start",
    "quiet_end",
    "reminders_enabled",
}
CONSENT_FIELDS = {
    "ai_consent": "ai_consent_at",
    "indexing_consent": "indexing_consent_at",
    "memory_consent": "memory_consent_at",
}
ENABLE_FIELDS = {
    "journal_indexing_enabled": "indexing_consent_at",
    "memory_retrieval_enabled": "memory_consent_at",
}


def utc_now() -> datetime:
    return datetime.now(UTC)


def validate_preferences(preferences: Preferences) -> ZoneInfo:
    try:
        zone = ZoneInfo(preferences.timezone)
    except ZoneInfoNotFoundError, ValueError:
        raise ApplicationError(422) from None
    if (
        preferences.timezone in {"localtime", "posixrules"}
        or preferences.timezone.startswith(("posix/", "right/"))
        or len(set(preferences.work_days)) != len(preferences.work_days)
        or preferences.work_start >= preferences.work_end
        or (preferences.quiet_start is None) != (preferences.quiet_end is None)
        or (
            preferences.quiet_start is not None and preferences.quiet_start == preferences.quiet_end
        )
    ):
        raise ApplicationError(422)
    return zone


def preference_values(
    values: dict[str, object],
    existing: dict[str, object],
    now: datetime,
) -> dict[str, object]:
    changes = dict(values)
    for field in ("work_start", "work_end", "bedtime", "wake_time", "quiet_start", "quiet_end"):
        if (value := changes.get(field)) is not None:
            changes[field] = parse_time(value)
    for field, timestamp in CONSENT_FIELDS.items():
        if field in changes:
            changes[timestamp] = (existing.get(timestamp) or now) if changes.pop(field) else None
    for enabled, consent in ENABLE_FIELDS.items():
        if not changes.get(consent, existing.get(consent)):
            if changes.get(enabled):
                raise ApplicationError(403, "consent_required", "Explicit consent is required.")
            if existing.get(enabled):
                changes[enabled] = False
    return changes


def active_profile(row: RowMapping | None) -> RowMapping:
    if row is None:
        raise ApplicationError(404)
    if row["deleting_at"] is not None:
        raise ApplicationError(403, "account_deleting", "Account deletion is pending.")
    return row


def ensure_version(row: RowMapping, expected: int) -> None:
    if row["preferences_version"] != expected:
        raise ApplicationError(409, "stale_version", "Refresh the profile and try again.")


def request_hash(body: BaseModel) -> str:
    return sha256(body.model_dump_json(exclude_unset=True).encode()).hexdigest()


def replay_response(
    session: Session,
    owner: UUID,
    route: str,
    key: UUID,
    fingerprint: str,
    now: datetime,
) -> object | None:
    replay = repository.replay(session, owner, route, key, now)
    if replay is None:
        return None
    if replay["request_hash"] != fingerprint:
        raise ApplicationError(
            409, "idempotency_conflict", "The key was used for a different request."
        )
    response: object = replay["response_body"]
    return response


def record_response(
    session: Session,
    owner: UUID,
    route: str,
    key: UUID,
    fingerprint: str,
    now: datetime,
    status: int,
    result: BaseModel,
) -> None:
    repository.save_response(
        session,
        {
            "user_id": owner,
            "route_key": route,
            "key": key,
            "request_hash": fingerprint,
            "response_status": status,
            "response_body": result.model_dump(mode="json"),
            "expires_at": now + timedelta(hours=24),
        },
        now,
    )


class ProfileService:
    def __init__(self, database: Database, clock: Callable[[], datetime] = utc_now) -> None:
        self.database = database
        self.clock = clock

    def get(self, owner: UUID) -> Profile:
        with self.database.transaction(owner) as session:
            return Profile.model_validate(active_profile(repository.find_profile(session, owner)))

    def onboard(self, owner: UUID, key: UUID, body: Onboarding) -> OnboardingResult:
        now, fingerprint = self.clock(), request_hash(body)
        with self.database.transaction(owner) as session:
            repository.lock_onboarding(session, owner)
            existing = repository.find_profile(session, owner, lock=True)
            if existing is not None:
                active_profile(existing)
                replay = replay_response(session, owner, "onboarding", key, fingerprint, now)
                if replay is not None:
                    return OnboardingResult.model_validate(replay)
                raise ApplicationError(409, "already_onboarded", "Onboarding is already complete.")

            zone = validate_preferences(body)
            if sum(habit.kind == "hydration" for habit in body.habits) > 1:
                raise ApplicationError(422)
            values = preference_values(body.model_dump(exclude={"habits"}), {}, now)
            try:
                row = (
                    session.execute(
                        insert(profiles)
                        .values(
                            **values,
                            id=owner,
                            onboarding_completed_at=now,
                        )
                        .returning(profiles)
                    )
                    .mappings()
                    .one()
                )
            except IntegrityError as error:
                if getattr(getattr(error.orig, "diag", None), "constraint_name", None) == (
                    "profiles_auth_subject_fk"
                ):
                    raise ApplicationError(401) from None
                raise
            if body.habits:
                session.execute(
                    insert(habits),
                    [{"user_id": owner, **habit.model_dump()} for habit in body.habits],
                )
            plan = (
                session.execute(
                    insert(daily_plans)
                    .values(
                        user_id=owner,
                        local_date=now.astimezone(zone).date(),
                        timezone=body.timezone,
                    )
                    .returning(daily_plans.c.id, daily_plans.c.version)
                )
                .mappings()
                .one()
            )
            result = OnboardingResult.model_validate({"profile": row, "plan": plan})
            record_response(session, owner, "onboarding", key, fingerprint, now, 201, result)
            return result

    def preview(self, owner: UUID, key: UUID, body: PreviewRequest) -> SettingsPreview:
        now, fingerprint = self.clock(), request_hash(body)
        with self.database.transaction(owner) as session:
            current = active_profile(repository.find_profile(session, owner, lock=True))
            replay = replay_response(session, owner, "settings_preview", key, fingerprint, now)
            if replay is not None:
                return SettingsPreview.model_validate(replay)
            ensure_version(current, body.expected_version)
            changes = body.changes.model_dump(exclude_unset=True)
            validate_preferences(
                Preferences.model_validate(
                    Profile.model_validate(current).model_dump()
                    | preference_values(changes, dict(current), now),
                    extra="ignore",
                )
            )
            affected: list[dict[str, object]] = []
            if SCHEDULE_FIELDS.intersection(changes):
                reconcile_owner(
                    session,
                    owner,
                    dict(current) | preference_values(changes, dict(current), now),
                    now,
                    preview=affected,
                )
            preview_id = session.scalar(
                insert(assistant_actions)
                .values(
                    user_id=owner,
                    kind="settings_preview",
                    status="awaiting_confirmation",
                    validated_payload=body.changes.model_dump(mode="json", exclude_unset=True),
                    base_versions={"preferences": body.expected_version},
                    expires_at=now + timedelta(minutes=10),
                )
                .returning(assistant_actions.c.id)
            )
            result = SettingsPreview.model_validate(
                {
                    "preview_id": preview_id,
                    "expires_at": now + timedelta(minutes=10),
                    "changes": body.changes.model_dump(mode="json", exclude_unset=True),
                    "conflicts": [],
                    "affected_occurrences": affected,
                }
            )
            record_response(session, owner, "settings_preview", key, fingerprint, now, 200, result)
            return result

    def update(self, owner: UUID, body: UpdateRequest) -> Profile:
        now = self.clock()
        with self.database.transaction(owner) as session:
            current = active_profile(repository.find_profile(session, owner, lock=True))
            ensure_version(current, body.expected_version)
            changes = body.changes.model_dump(exclude_unset=True)
            schedule = bool(SCHEDULE_FIELDS.intersection(changes))
            if schedule and body.preview_id is None:
                raise ApplicationError(
                    409, "preview_required", "Preview the schedule changes first."
                )
            if body.preview_id is not None:
                action = repository.find_preview(session, owner, body.preview_id)
                if (
                    action is None
                    or action["status"] != "awaiting_confirmation"
                    or action["expires_at"] <= now
                    or action["base_versions"] != {"preferences": body.expected_version}
                    or action["validated_payload"]
                    != body.changes.model_dump(mode="json", exclude_unset=True)
                ):
                    raise ApplicationError(409, "stale_preview", "Refresh and preview again.")
                session.execute(
                    update(assistant_actions)
                    .where(
                        assistant_actions.c.id == body.preview_id,
                        assistant_actions.c.user_id == owner,
                    )
                    .values(status="committed", updated_at=now)
                )
            values = preference_values(changes, dict(current), now)
            validate_preferences(
                Preferences.model_validate(
                    Profile.model_validate(current).model_dump() | values,
                    extra="ignore",
                )
            )
            if (
                current["journal_indexing_enabled"]
                and values.get("journal_indexing_enabled") is False
            ):
                session.execute(text("SELECT beyondcode.purge_journal_index()"))
            row = (
                session.execute(
                    update(profiles)
                    .where(profiles.c.id == owner)
                    .values(
                        **values,
                        preferences_version=body.expected_version + 1,
                        updated_at=now,
                    )
                    .returning(profiles)
                )
                .mappings()
                .one()
            )
            if schedule:
                reconcile_owner(session, owner, row, now)
            return Profile.model_validate(row)
