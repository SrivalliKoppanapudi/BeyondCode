import re
from datetime import datetime, time
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    PlainSerializer,
    StrictBool,
    StrictInt,
    model_validator,
)


def parse_time(value: object) -> time:
    if isinstance(value, time):
        return value
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{2}:[0-9]{2}", value):
        raise ValueError("Use HH:MM for local times.")
    return time.fromisoformat(value)


LocalTime = Annotated[
    time,
    BeforeValidator(parse_time),
    PlainSerializer(lambda value: value.isoformat(timespec="minutes")),
]
Timezone = Annotated[str, Field(min_length=1, max_length=128)]
Days = Annotated[list[Annotated[StrictInt, Field(ge=0, le=6)]], Field(max_length=7)]
Interests = Annotated[
    list[Annotated[str, Field(min_length=1, max_length=80)]], Field(max_length=20)
]
Version = Annotated[StrictInt, Field(ge=1, le=2147483647)]
Amount = Annotated[StrictInt, Field(gt=0, le=2147483647)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Preferences(Input):
    timezone: Timezone
    work_days: Days
    work_start: LocalTime
    work_end: LocalTime
    bedtime: LocalTime
    wake_time: LocalTime | None = None
    quiet_start: LocalTime | None = None
    quiet_end: LocalTime | None = None
    interests: Interests = Field(default_factory=list)
    reminders_enabled: StrictBool = False
    journal_indexing_enabled: StrictBool = False
    memory_retrieval_enabled: StrictBool = False


class HabitInput(Input):
    title: Annotated[str, Field(min_length=1, max_length=200)]
    kind: Literal["daily", "hydration"]
    target_ml: Amount | None = None
    serving_ml: Amount | None = None

    @model_validator(mode="after")
    def validate_amounts(self) -> Self:
        if self.kind == "hydration" and (self.target_ml is None or self.serving_ml is None):
            raise ValueError("Hydration requires a target and serving size.")
        if self.kind == "daily" and (self.target_ml is not None or self.serving_ml is not None):
            raise ValueError("Daily habits do not accept hydration amounts.")
        return self


class Onboarding(Preferences):
    ai_consent: StrictBool
    indexing_consent: StrictBool = False
    memory_consent: StrictBool = False
    habits: Annotated[list[HabitInput], Field(max_length=20)] = Field(default_factory=list)


class Changes(Input):
    timezone: Timezone | None = None
    work_days: Days | None = None
    work_start: LocalTime | None = None
    work_end: LocalTime | None = None
    bedtime: LocalTime | None = None
    wake_time: LocalTime | None = None
    quiet_start: LocalTime | None = None
    quiet_end: LocalTime | None = None
    interests: Interests | None = None
    reminders_enabled: StrictBool | None = None
    ai_consent: StrictBool | None = None
    indexing_consent: StrictBool | None = None
    memory_consent: StrictBool | None = None
    journal_indexing_enabled: StrictBool | None = None
    memory_retrieval_enabled: StrictBool | None = None

    @model_validator(mode="after")
    def require_editable_changes(self) -> Self:
        nullable = {"wake_time", "quiet_start", "quiet_end"}
        if not self.model_fields_set or any(
            getattr(self, key) is None for key in self.model_fields_set - nullable
        ):
            raise ValueError("Supply at least one valid preference change.")
        return self


class PreviewRequest(Input):
    expected_version: Version
    changes: Changes


class UpdateRequest(PreviewRequest):
    preview_id: UUID | None = None


class Profile(Preferences):
    model_config = ConfigDict(extra="ignore")

    mode: Literal["work", "personal"]
    ai_consent_at: datetime | None
    onboarding_completed_at: datetime | None
    preferences_version: Version
    indexing_consent_at: datetime | None
    memory_consent_at: datetime | None


class InitialPlan(BaseModel):
    id: UUID
    version: Version
    items: list[object] = Field(default_factory=list, max_length=0)


class OnboardingResult(BaseModel):
    profile: Profile
    plan: InitialPlan


class SettingsPreview(BaseModel):
    preview_id: UUID
    expires_at: datetime
    changes: dict[str, object]
    affected_occurrences: list[object] = Field(default_factory=list, max_length=0)
    conflicts: list[str]
