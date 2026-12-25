"""SQLAlchemy mappings for the approved P0 schema."""

from datetime import datetime
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    Column,
    Computed,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    LargeBinary,
    MetaData,
    SmallInteger,
    String,
    Table,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.schema import SchemaItem

SCHEMA = "beyondcode"
metadata = MetaData(schema=SCHEMA)
# Supabase owns this table. It only resolves the FK in the SQLAlchemy mapping.
auth_users = Table("users", metadata, Column("id", Uuid, primary_key=True), schema="auth")


class ExtensionVector(Vector):
    def get_col_spec(self, **_kwargs: object) -> str:
        return f"extensions.vector({self.dim})"


def identity() -> Column[UUID]:
    return Column("id", Uuid, primary_key=True, server_default=text("gen_random_uuid()"))


def timestamp(name: str, *, default: bool = False, nullable: bool = False) -> Column[datetime]:
    return Column(
        name,
        DateTime(timezone=True),
        nullable=nullable,
        server_default=text("now()") if default else None,
    )


def version(name: str = "version") -> Column[int]:
    return Column(
        name, Integer, CheckConstraint(f"{name} >= 1"), nullable=False, server_default="1"
    )


def owned_parent(column: str, parent: str, *, ondelete: str = "CASCADE") -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        ["user_id", column], [f"{parent}.user_id", f"{parent}.id"], ondelete=ondelete
    )


profiles = Table(
    "profiles",
    metadata,
    Column(
        "id",
        Uuid,
        ForeignKey("auth.users.id", ondelete="CASCADE", name="profiles_auth_subject_fk"),
        primary_key=True,
    ),
    Column("timezone", String(128), nullable=False),
    Column("work_days", ARRAY(SmallInteger), nullable=False),
    Column("work_start", Time, nullable=False),
    Column("work_end", Time, nullable=False),
    Column("bedtime", Time, nullable=False),
    Column("wake_time", Time),
    Column("quiet_start", Time),
    Column("quiet_end", Time),
    Column("interests", ARRAY(String(80)), nullable=False, server_default=text("'{}'")),
    Column("mode", String(8), nullable=False, server_default="work"),
    Column("reminders_enabled", Boolean, nullable=False, server_default=text("false")),
    timestamp("ai_consent_at", nullable=True),
    timestamp("onboarding_completed_at", nullable=True),
    timestamp("deleting_at", nullable=True),
    version("preferences_version"),
    Column("journal_indexing_enabled", Boolean, nullable=False, server_default=text("false")),
    Column("memory_retrieval_enabled", Boolean, nullable=False, server_default=text("false")),
    timestamp("indexing_consent_at", nullable=True),
    timestamp("memory_consent_at", nullable=True),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    CheckConstraint(
        "work_days <@ ARRAY[0,1,2,3,4,5,6]::smallint[] AND "
        "cardinality(work_days) <= 7 "
        "AND array_position(work_days, NULL::smallint) IS NULL"
    ),
    CheckConstraint("cardinality(interests) <= 20"),
    CheckConstraint("mode IN ('work','personal')"),
    CheckConstraint("work_start <> work_end"),
    CheckConstraint(
        "(quiet_start IS NULL AND quiet_end IS NULL) OR "
        "(quiet_start IS NOT NULL AND quiet_end IS NOT NULL AND quiet_start <> quiet_end)"
    ),
    CheckConstraint("NOT journal_indexing_enabled OR indexing_consent_at IS NOT NULL"),
    CheckConstraint("NOT memory_retrieval_enabled OR memory_consent_at IS NOT NULL"),
)


def owned(name: str, *items: SchemaItem, parent: bool = False) -> Table:
    table = Table(
        name,
        metadata,
        identity(),
        Column("user_id", Uuid, ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False),
        *items,
    )
    if parent:
        table.append_constraint(UniqueConstraint("user_id", "id"))
    Index(f"ix_{name}_owner", table.c.user_id)
    for fk in table.foreign_key_constraints:
        columns = list(fk.columns)
        if len(columns) == 2:
            Index(f"ix_{name}_{columns[1].name}", *columns)
    return table


routine_groups = owned(
    "routine_groups",
    Column("title", String(200), nullable=False),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    parent=True,
)
habits = owned(
    "habits",
    Column("title", String(200), nullable=False),
    Column("kind", String(12), nullable=False),
    Column("active", Boolean, nullable=False, server_default=text("true")),
    Column("target_ml", Integer),
    Column("serving_ml", Integer),
    timestamp("paused_at", nullable=True),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    version(),
    CheckConstraint(
        "(kind = 'hydration' AND target_ml IS NOT NULL AND serving_ml IS NOT NULL "
        "AND target_ml > 0 AND serving_ml > 0) OR "
        "(kind = 'daily' AND target_ml IS NULL AND serving_ml IS NULL)"
    ),
    parent=True,
)
Index(
    "uq_habits_active_hydration",
    habits.c.user_id,
    unique=True,
    postgresql_where=text("active AND kind = 'hydration'"),
)

habit_logs = owned(
    "habit_logs",
    Column("habit_id", Uuid, nullable=False),
    timestamp("occurred_at"),
    Column("local_date", Date, nullable=False),
    Column("timezone_at_log", String(128), nullable=False),
    Column("amount_ml", Integer, CheckConstraint("amount_ml > 0")),
    timestamp("undone_at", nullable=True),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    version(),
    owned_parent("habit_id", "habits"),
)
Index(
    "ix_habit_logs_active_day",
    habit_logs.c.user_id,
    habit_logs.c.habit_id,
    habit_logs.c.local_date,
    postgresql_where=text("undone_at IS NULL"),
)
Index(
    "uq_habit_logs_daily_completion",
    habit_logs.c.user_id,
    habit_logs.c.habit_id,
    habit_logs.c.local_date,
    unique=True,
    postgresql_where=text("undone_at IS NULL AND amount_ml IS NULL"),
)

daily_plans = owned(
    "daily_plans",
    Column("local_date", Date, nullable=False),
    Column("timezone", String(128), nullable=False),
    version(),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    UniqueConstraint("user_id", "local_date"),
    parent=True,
)
plan_items = owned(
    "plan_items",
    Column("plan_id", Uuid, nullable=False),
    Column("title", String(200), nullable=False),
    timestamp("starts_at"),
    timestamp("ends_at"),
    Column("fixed", Boolean, nullable=False, server_default=text("false")),
    Column("category", String(8), nullable=False),
    Column("status", String(12), nullable=False, server_default="planned"),
    timestamp("earliest_at", nullable=True),
    timestamp("latest_end_at", nullable=True),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    owned_parent("plan_id", "daily_plans"),
    CheckConstraint("ends_at > starts_at"),
    CheckConstraint("status IN ('planned','completed','cancelled')"),
    CheckConstraint("category IN ('work','personal')"),
    CheckConstraint(
        "earliest_at IS NULL OR latest_end_at IS NULL OR "
        "latest_end_at - earliest_at >= ends_at - starts_at"
    ),
    parent=True,
)
Index("ix_plan_items_timeline", plan_items.c.user_id, plan_items.c.plan_id, plan_items.c.starts_at)

reminder_definitions = owned(
    "reminder_definitions",
    Column("group_id", Uuid),
    Column("habit_id", Uuid),
    Column("title", String(200), nullable=False),
    Column("category", String(8), nullable=False),
    Column("urgent", Boolean, nullable=False, server_default=text("false")),
    Column("active", Boolean, nullable=False, server_default=text("true")),
    Column("recurrence", String(8), nullable=False),
    timestamp("once_at", nullable=True),
    Column("local_time", Time),
    Column("timezone", String(128)),
    Column("starts_on", Date),
    Column("ends_on", Date),
    version("generation"),
    version(),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    owned_parent("group_id", "routine_groups", ondelete="NO ACTION"),
    owned_parent("habit_id", "habits", ondelete="NO ACTION"),
    CheckConstraint("category IN ('work','personal')"),
    CheckConstraint(
        "(recurrence = 'once' AND once_at IS NOT NULL AND local_time IS NULL "
        "AND timezone IS NULL AND starts_on IS NULL AND ends_on IS NULL) OR "
        "(recurrence = 'daily' AND once_at IS NULL AND local_time IS NOT NULL "
        "AND timezone IS NOT NULL AND starts_on IS NOT NULL)"
    ),
    CheckConstraint("ends_on IS NULL OR ends_on >= starts_on"),
    parent=True,
)
Index("ix_definitions_owner_active", reminder_definitions.c.user_id, reminder_definitions.c.active)

reminder_occurrences = owned(
    "reminder_occurrences",
    Column("definition_id", Uuid, nullable=False),
    version("generation"),
    Column("slot_key", String(32), nullable=False),
    timestamp("scheduled_at"),
    timestamp("due_at"),
    timestamp("expires_at"),
    Column("local_date", Date, nullable=False),
    Column("timezone", String(128), nullable=False),
    Column("plan_item_id", Uuid),
    Column("status", String(16), nullable=False, server_default="pending"),
    Column("skip_reason", String(64)),
    Column("lease_token", Uuid),
    timestamp("lease_until", nullable=True),
    timestamp("next_attempt_at", nullable=True),
    Column(
        "attempt_count",
        Integer,
        CheckConstraint("attempt_count >= 0"),
        nullable=False,
        server_default="0",
    ),
    timestamp("delivered_at", nullable=True),
    timestamp("completed_at", nullable=True),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    version(),
    owned_parent("definition_id", "reminder_definitions"),
    owned_parent("plan_item_id", "plan_items", ondelete="NO ACTION"),
    UniqueConstraint("user_id", "definition_id", "generation", "slot_key"),
    CheckConstraint("expires_at > scheduled_at"),
    CheckConstraint(
        "status IN ('pending','claimed','retry_wait','delivered','completed',"
        "'dismissed','cancelled','skipped','failed')"
    ),
    CheckConstraint("status <> 'claimed' OR (lease_token IS NOT NULL AND lease_until IS NOT NULL)"),
    parent=True,
)
Index(
    "ix_occurrences_owner_due",
    reminder_occurrences.c.user_id,
    reminder_occurrences.c.due_at,
    reminder_occurrences.c.id,
)
Index(
    "ix_occurrences_dispatch",
    reminder_occurrences.c.next_attempt_at,
    reminder_occurrences.c.due_at,
    reminder_occurrences.c.id,
    postgresql_where=text("status IN ('pending','retry_wait')"),
)
Index(
    "ix_occurrences_lease",
    reminder_occurrences.c.lease_until,
    reminder_occurrences.c.id,
    postgresql_where=text("status = 'claimed'"),
)

notification_attempts = owned(
    "notification_attempts",
    Column("occurrence_id", Uuid, nullable=False),
    Column("attempt_no", Integer, CheckConstraint("attempt_no >= 1"), nullable=False),
    Column("lease_token", Uuid, nullable=False),
    timestamp("started_at"),
    timestamp("finished_at", nullable=True),
    Column("outcome", String(12), nullable=False),
    Column("provider_message_id", String(128)),
    Column("redacted_error_code", String(64)),
    owned_parent("occurrence_id", "reminder_occurrences"),
    UniqueConstraint("user_id", "occurrence_id", "attempt_no"),
    CheckConstraint("outcome IN ('started','accepted','transient','permanent','unknown')"),
)
Index(
    "ix_attempts_owner_started",
    notification_attempts.c.user_id,
    notification_attempts.c.occurrence_id,
    notification_attempts.c.started_at,
)

telegram_connections = owned(
    "telegram_connections",
    Column("chat_id", String(128), nullable=False, unique=True),
    timestamp("linked_at"),
    timestamp("disabled_at", nullable=True),
    UniqueConstraint("user_id"),
)
telegram_link_tokens = owned(
    "telegram_link_tokens",
    Column("token_hash", LargeBinary, nullable=False, unique=True),
    timestamp("expires_at"),
    timestamp("consumed_at", nullable=True),
)
Index("ix_telegram_tokens_expiry", telegram_link_tokens.c.expires_at)

work_notes = owned(
    "work_notes",
    Column("body", String(4000), nullable=False),
    timestamp("occurred_at"),
    Column("local_date", Date, nullable=False),
    Column("timezone_at_log", String(128), nullable=False),
    Column(
        "duration_minutes", SmallInteger, CheckConstraint("duration_minutes BETWEEN 1 AND 1440")
    ),
    version(),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    CheckConstraint("length(body) > 0"),
    parent=True,
)
Index(
    "ix_work_notes_owner_day",
    work_notes.c.user_id,
    work_notes.c.local_date,
    work_notes.c.occurred_at,
    work_notes.c.id,
)

plan_revisions = owned(
    "plan_revisions",
    Column("plan_id", Uuid, nullable=False),
    version("base_plan_version"),
    version("base_preferences_version"),
    Column("status", String(16), nullable=False),
    version("schema_version"),
    Column("before_snapshot", JSONB, nullable=False),
    Column("after_snapshot", JSONB, nullable=False),
    Column("reasons", JSONB, nullable=False),
    Column("conflicts", JSONB, nullable=False),
    Column("context_refs", JSONB, nullable=False),
    timestamp("expires_at"),
    timestamp("decided_at", nullable=True),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    owned_parent("plan_id", "daily_plans"),
    CheckConstraint("status IN ('proposed','approved','rejected','expired','superseded')"),
)
Index(
    "ix_plan_revisions_owner_status",
    plan_revisions.c.user_id,
    plan_revisions.c.plan_id,
    plan_revisions.c.status,
)

assistant_actions = owned(
    "assistant_actions",
    Column("kind", String(24), nullable=False),
    Column("status", String(24), nullable=False),
    version("schema_version"),
    Column("validated_payload", JSONB, nullable=False),
    Column("base_versions", JSONB, nullable=False),
    Column("result_refs", JSONB),
    timestamp("expires_at"),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    CheckConstraint(
        "kind IN ('reminder_batch','log_habit','log_work','plan_change',"
        "'settings_preview','reminder_edit','memory_save','memory_edit')"
    ),
    CheckConstraint(
        "status IN ('awaiting_input','awaiting_confirmation','committed','rejected','expired')"
    ),
)
Index(
    "ix_actions_owner_status_expiry",
    assistant_actions.c.user_id,
    assistant_actions.c.status,
    assistant_actions.c.expires_at,
)
Index("ix_actions_expiry", assistant_actions.c.expires_at)

idempotency_records = owned(
    "idempotency_records",
    Column("route_key", String(100), nullable=False),
    Column("key", Uuid, nullable=False),
    Column("request_hash", String(64), nullable=False),
    Column(
        "response_status",
        SmallInteger,
        CheckConstraint("response_status BETWEEN 200 AND 299"),
        nullable=False,
    ),
    Column("response_body", JSONB, nullable=False),
    timestamp("expires_at"),
    timestamp("created_at", default=True),
    UniqueConstraint("user_id", "route_key", "key"),
)
Index("ix_idempotency_expiry", idempotency_records.c.expires_at)

worker_heartbeats = Table(
    "worker_heartbeats",
    metadata,
    Column("role", String(32), primary_key=True),
    timestamp("last_seen_at"),
)
Index("ix_heartbeats_last_seen", worker_heartbeats.c.last_seen_at)
telegram_processed_updates = Table(
    "telegram_processed_updates",
    metadata,
    Column("update_id", Integer, primary_key=True, autoincrement=False),
    timestamp("expires_at"),
)
Index("ix_processed_updates_expiry", telegram_processed_updates.c.expires_at)

ai_memories = owned(
    "ai_memories",
    Column("content", String(1000), nullable=False),
    version(),
    Column("active", Boolean, nullable=False, server_default=text("true")),
    timestamp("confirmed_at"),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    CheckConstraint("length(content) > 0"),
    parent=True,
)
Index(
    "ix_memories_owner_active",
    ai_memories.c.user_id,
    ai_memories.c.active,
    ai_memories.c.updated_at,
    ai_memories.c.id,
)
resources = Table(
    "resources",
    metadata,
    identity(),
    Column("title", String(200), nullable=False),
    Column("description", String(2000), nullable=False),
    Column("url", String(2048), nullable=False, unique=True),
    Column("topics", ARRAY(String(80)), nullable=False, server_default=text("'{}'")),
    Column("is_free", Boolean, nullable=False, server_default=text("true")),
    Column("active", Boolean, nullable=False, server_default=text("true")),
    timestamp("verified_at"),
    version(),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    CheckConstraint("is_free AND url LIKE 'https://%' AND length(url) > 8"),
    CheckConstraint("cardinality(topics) <= 20"),
)
Index("ix_resources_active_verified", resources.c.active, resources.c.verified_at)


def source_columns() -> list[SchemaItem]:
    return [
        Column("scope", String(8), nullable=False),
        Column("source_type", String(8), nullable=False),
        Column("user_id", Uuid, ForeignKey("profiles.id", ondelete="CASCADE")),
        Column("note_id", Uuid),
        Column("memory_id", Uuid),
        Column("resource_id", Uuid, ForeignKey("resources.id", ondelete="CASCADE")),
        Column(
            "source_id",
            Uuid,
            Computed("coalesce(note_id, memory_id, resource_id)", persisted=True),
            nullable=False,
        ),
        version("source_version"),
        Column("model_revision", String(160), nullable=False),
        owned_parent("note_id", "work_notes"),
        owned_parent("memory_id", "ai_memories"),
        CheckConstraint("num_nonnulls(note_id, memory_id, resource_id) = 1"),
        CheckConstraint(
            "(scope = 'private' AND user_id IS NOT NULL AND "
            "((source_type = 'note' AND note_id IS NOT NULL) OR "
            "(source_type = 'memory' AND memory_id IS NOT NULL))) OR "
            "(scope = 'public' AND user_id IS NULL AND source_type = 'resource' "
            "AND resource_id IS NOT NULL)"
        ),
    ]


retrieval_chunks = Table(
    "retrieval_chunks",
    metadata,
    identity(),
    *source_columns(),
    Column("chunk_index", Integer, CheckConstraint("chunk_index >= 0"), nullable=False),
    Column("content", Text, nullable=False),
    Column("content_hash", String(64), nullable=False),
    Column("embedding", ExtensionVector(384), nullable=False),
    timestamp("created_at", default=True),
    UniqueConstraint("source_type", "source_id", "source_version", "model_revision", "chunk_index"),
)
Index(
    "ix_chunks_private_search",
    retrieval_chunks.c.user_id,
    retrieval_chunks.c.source_type,
    retrieval_chunks.c.model_revision,
    retrieval_chunks.c.source_version,
    postgresql_where=text("scope = 'private'"),
)
Index(
    "ix_chunks_public_search",
    retrieval_chunks.c.source_type,
    retrieval_chunks.c.model_revision,
    postgresql_where=text("scope = 'public'"),
)

embedding_jobs = Table(
    "embedding_jobs",
    metadata,
    identity(),
    *source_columns(),
    Column("status", String(12), nullable=False, server_default="pending"),
    Column(
        "attempts", Integer, CheckConstraint("attempts >= 0"), nullable=False, server_default="0"
    ),
    timestamp("next_attempt_at"),
    Column("lease_token", Uuid),
    timestamp("lease_until", nullable=True),
    Column("error_code", String(64)),
    timestamp("created_at", default=True),
    timestamp("updated_at", default=True),
    UniqueConstraint("source_type", "source_id", "source_version", "model_revision"),
    CheckConstraint(
        "status IN ('pending','claimed','retry_wait','succeeded','failed','cancelled')"
    ),
    CheckConstraint("status <> 'claimed' OR (lease_token IS NOT NULL AND lease_until IS NOT NULL)"),
)
Index(
    "ix_jobs_dispatch",
    embedding_jobs.c.next_attempt_at,
    embedding_jobs.c.id,
    postgresql_where=text("status IN ('pending','retry_wait')"),
)
Index(
    "ix_jobs_lease",
    embedding_jobs.c.lease_until,
    embedding_jobs.c.id,
    postgresql_where=text("status = 'claimed'"),
)

for table in (retrieval_chunks, embedding_jobs):
    Index(f"ix_{table.name}_note", table.c.user_id, table.c.note_id)
    Index(f"ix_{table.name}_memory", table.c.user_id, table.c.memory_id)
    Index(f"ix_{table.name}_resource", table.c.resource_id)
