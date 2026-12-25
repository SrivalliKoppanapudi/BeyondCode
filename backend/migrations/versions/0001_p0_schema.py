"""Install the P0 schema, pgvector storage and API isolation policies."""

from pathlib import Path

from alembic import op

revision = "0001_p0_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # This SQL snapshot is intentionally independent of the mutable ORM metadata.
    sql = Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
    for statement in sql.split("\n-- statement\n"):
        op.execute(statement.strip())


def downgrade() -> None:
    op.execute("DROP FUNCTION beyondcode.purge_journal_index()")
    for name in (
        "embedding_jobs",
        "retrieval_chunks",
        "notification_attempts",
        "reminder_occurrences",
        "plan_revisions",
        "reminder_definitions",
        "plan_items",
        "habit_logs",
        "idempotency_records",
        "assistant_actions",
        "work_notes",
        "telegram_link_tokens",
        "telegram_connections",
        "habits",
        "routine_groups",
        "daily_plans",
        "ai_memories",
        "resources",
        "worker_heartbeats",
        "telegram_processed_updates",
        "profiles",
    ):
        op.execute(f"DROP TABLE beyondcode.{name}")
    op.execute("DROP FUNCTION beyondcode.request_owner()")
