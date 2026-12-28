"""Enable core business writes and the restricted Telegram worker role."""

from alembic import op

revision = "0002_core_permissions"
down_revision = "0001_p0_schema"
branch_labels = None
depends_on = None

API_WRITES = (
    "work_notes",
    "plan_items",
    "habit_logs",
    "reminder_definitions",
    "reminder_occurrences",
    "routine_groups",
    "habits",
)
WORKER_READS = ("habits", "habit_logs", "reminder_definitions", "telegram_connections")
WORKER_WRITES = ("reminder_occurrences", "notification_attempts", "worker_heartbeats")
ACTION_POLICY = """
    CREATE POLICY settings_preview_write ON beyondcode.assistant_actions TO beyondcode_api
    USING (user_id = beyondcode.request_owner() AND EXISTS (
        SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner()
         AND p.deleting_at IS NULL
    ) AND kind IN ({kinds}))
    WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (
        SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner()
         AND p.deleting_at IS NULL
    ) AND kind IN ({kinds}))
"""


def upgrade() -> None:
    for name in API_WRITES:
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON beyondcode.{name} TO beyondcode_api")
    op.execute("GRANT UPDATE (version, updated_at) ON beyondcode.daily_plans TO beyondcode_api")
    op.execute("GRANT UPDATE (mode) ON beyondcode.profiles TO beyondcode_api")
    op.execute(
        "GRANT SELECT (user_id, linked_at, disabled_at), DELETE ON beyondcode.telegram_connections TO beyondcode_api"
    )
    op.execute(
        "GRANT SELECT (id, user_id, consumed_at, expires_at), INSERT, UPDATE (consumed_at) "
        "ON beyondcode.telegram_link_tokens TO beyondcode_api"
    )
    op.execute("GRANT SELECT ON beyondcode.worker_heartbeats TO beyondcode_api")
    op.execute(
        "CREATE POLICY reminder_heartbeat ON beyondcode.worker_heartbeats "
        "FOR SELECT TO beyondcode_api USING (role = 'reminders' AND beyondcode.request_owner() IS NOT NULL)"
    )
    op.execute("DROP POLICY settings_preview_write ON beyondcode.assistant_actions")
    op.execute(ACTION_POLICY.format(kinds="'settings_preview', 'reminder_edit', 'reminder_batch'"))
    op.execute("GRANT USAGE ON SCHEMA beyondcode TO beyondcode_worker")
    op.execute(
        "GRANT SELECT (id, timezone, quiet_start, quiet_end, mode, reminders_enabled, deleting_at) "
        "ON beyondcode.profiles TO beyondcode_worker"
    )
    op.execute(
        "CREATE POLICY dispatch_profile ON beyondcode.profiles FOR SELECT TO beyondcode_worker USING (true)"
    )
    for name in WORKER_READS:
        op.execute(f"GRANT SELECT ON beyondcode.{name} TO beyondcode_worker")
        op.execute(
            f"CREATE POLICY dispatch_read ON beyondcode.{name} FOR SELECT TO beyondcode_worker USING (true)"
        )
    for name in WORKER_WRITES:
        op.execute(f"GRANT SELECT, INSERT, UPDATE ON beyondcode.{name} TO beyondcode_worker")
        op.execute(
            f"CREATE POLICY dispatch_write ON beyondcode.{name} TO beyondcode_worker USING (true) WITH CHECK (true)"
        )
    op.execute("""
        CREATE FUNCTION beyondcode.accept_telegram_start(update_key integer, link_hash bytea,
                                                         peer_id text, seen_at timestamptz)
        RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
        DECLARE owner_key uuid;
        BEGIN
            DELETE FROM beyondcode.telegram_processed_updates WHERE expires_at <= seen_at;
            INSERT INTO beyondcode.telegram_processed_updates(update_id, expires_at)
                VALUES (update_key, seen_at + interval '24 hours') ON CONFLICT DO NOTHING;
            IF NOT FOUND THEN RETURN false; END IF;

            SELECT user_id INTO owner_key FROM beyondcode.telegram_link_tokens
                WHERE token_hash = link_hash AND expires_at > seen_at AND consumed_at IS NULL;
            IF NOT FOUND THEN RETURN false; END IF;
            PERFORM 1 FROM beyondcode.profiles WHERE id = owner_key AND deleting_at IS NULL FOR UPDATE;
            IF NOT FOUND THEN RETURN false; END IF;
            UPDATE beyondcode.telegram_link_tokens SET consumed_at = seen_at
                WHERE token_hash = link_hash AND expires_at > seen_at AND consumed_at IS NULL;
            IF NOT FOUND THEN RETURN false; END IF;
            INSERT INTO beyondcode.telegram_connections(user_id, chat_id, linked_at)
                VALUES (owner_key, peer_id, seen_at) ON CONFLICT DO NOTHING;
            RETURN FOUND;
        END
        $$
    """)
    op.execute(
        "REVOKE ALL ON FUNCTION beyondcode.accept_telegram_start(integer,bytea,text,timestamptz) FROM PUBLIC"
    )
    op.execute(
        "GRANT EXECUTE ON FUNCTION beyondcode.accept_telegram_start(integer,bytea,text,timestamptz) TO beyondcode_api"
    )


def downgrade() -> None:
    op.execute("DROP FUNCTION beyondcode.accept_telegram_start(integer,bytea,text,timestamptz)")
    for name in WORKER_READS:
        op.execute(f"DROP POLICY dispatch_read ON beyondcode.{name}")
        op.execute(f"REVOKE SELECT ON beyondcode.{name} FROM beyondcode_worker")
    for name in WORKER_WRITES:
        op.execute(f"DROP POLICY dispatch_write ON beyondcode.{name}")
        op.execute(f"REVOKE SELECT, INSERT, UPDATE ON beyondcode.{name} FROM beyondcode_worker")
    op.execute("DROP POLICY dispatch_profile ON beyondcode.profiles")
    op.execute(
        "REVOKE SELECT (id, timezone, quiet_start, quiet_end, mode, reminders_enabled, deleting_at) "
        "ON beyondcode.profiles FROM beyondcode_worker"
    )
    op.execute("REVOKE USAGE ON SCHEMA beyondcode FROM beyondcode_worker")
    op.execute("DROP POLICY settings_preview_write ON beyondcode.assistant_actions")
    op.execute(ACTION_POLICY.format(kinds="'settings_preview'"))
    op.execute("DROP POLICY reminder_heartbeat ON beyondcode.worker_heartbeats")
    op.execute("REVOKE SELECT ON beyondcode.worker_heartbeats FROM beyondcode_api")
    op.execute(
        "REVOKE SELECT (user_id, linked_at, disabled_at), DELETE ON beyondcode.telegram_connections FROM beyondcode_api"
    )
    op.execute(
        "REVOKE SELECT (id, user_id, consumed_at, expires_at), INSERT, UPDATE (consumed_at) "
        "ON beyondcode.telegram_link_tokens FROM beyondcode_api"
    )
    op.execute("REVOKE UPDATE (mode) ON beyondcode.profiles FROM beyondcode_api")
    op.execute("REVOKE UPDATE (version, updated_at) ON beyondcode.daily_plans FROM beyondcode_api")
    for name in API_WRITES:
        op.execute(
            f"REVOKE SELECT, INSERT, UPDATE, DELETE ON beyondcode.{name} FROM beyondcode_api"
        )
    op.execute(
        "GRANT SELECT ON beyondcode.work_notes, beyondcode.plan_items, beyondcode.habits, "
        "beyondcode.reminder_definitions, beyondcode.reminder_occurrences TO beyondcode_api"
    )
    op.execute("GRANT INSERT ON beyondcode.habits TO beyondcode_api")
