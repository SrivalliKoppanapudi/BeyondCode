# Database Design

Proposed PostgreSQL schema for P0. Migrations are future Alembic work; no SQL applied. Optional P1 tables are excluded from initial migrations.

## Shared rules

UUID primary keys, server-generated; timestamptz UTC instants; created_at/updated_at on mutable entities. Every personal row has user_id referencing profiles.id, including child/audit rows. Add UNIQUE(user_id,id) on parents and composite child FKs (user_id,parent_id) to prevent cross-owner links. Auth identity UUID is profiles.id. No owner field accepted from request bodies. Text is bounded; enums/checks enforce states; JSON snapshots are schema-validated and versioned, not arbitrary model blobs.

Application tables are inaccessible from browser Data API roles. Enable RLS with transaction-local verified user context under a non-bypass API role; missing context denies access. Separate restricted worker and migration roles; test pooled transaction context reset. A worker needs explicit cross-owner dispatch permission, not unrestricted interactive API access.

## Entities

| Entity | Important fields and constraints |
|---|---|
| profiles | id = Auth subject; timezone IANA, work_days smallint[] (0–6 unique), work_start/work_end local time, bedtime, optional wake_time, quiet_start/quiet_end both null or both set, interests bounded text[], mode work/personal, reminders_enabled, ai_consent_at nullable, onboarding_completed_at, preferences_version >=1, deleting_at nullable. Validate timezone in service; reject equal work/quiet bounds; overnight work windows require explicit interpretation. |
| routine_groups | id, user_id, title; groups linked reminder definitions. No trigger/dependency engine. |
| habits | id, user_id, title, kind hydration/daily, active, target_ml and serving_ml positive integers required only for hydration, paused_at; at most one active hydration habit per user. Daily habits have one completion per local day. |
| habit_logs | id, user_id, habit_id, occurred_at, local_date, timezone_at_log, amount_ml positive for hydration/null for generic, undone_at nullable. Edit/undo preserves an auditable inactive record; aggregates use active rows only. No invented amount default. |
| daily_plans | id, user_id, local_date, timezone, version >=1; UNIQUE(user_id,local_date). Version increments for any relevant timeline change. |
| plan_items | id, user_id, plan_id, title, starts_at, ends_at, fixed boolean, status planned/completed/cancelled, category work/personal, earliest_at/latest_end_at nullable for flexible placement. ends_at > starts_at; window accommodates duration. No past/completed mutations through replanning. |
| reminder_definitions | id, user_id, group_id/habit_id nullable, title, category work/personal, urgent explicit boolean default false, active, recurrence once/daily, once_at nullable, local_time nullable, timezone, starts_on, ends_on nullable, generation >=1, version >=1. Exactly one recurrence representation; daily requires local_time/timezone, once requires once_at. Group/habit owner FKs. |
| reminder_occurrences | id, user_id, definition_id, generation, slot_key, scheduled_at (original UTC), due_at (mutable snooze/defer time), expires_at, local_date, timezone, plan_item_id nullable, status pending/claimed/retry_wait/delivered/completed/dismissed/cancelled/skipped/failed, skip_reason nullable, lease_token/until nullable, next_attempt_at nullable, attempt_count >=0, delivered_at/completed_at nullable. expires_at > scheduled_at. UNIQUE(user_id,definition_id,generation,slot_key). Daily slot_key is local ISO date; one-off is a stable one-off token. |
| notification_attempts | id, user_id, occurrence_id, attempt_no >=1, lease_token, started_at, finished_at nullable, outcome started/accepted/transient/permanent/unknown, provider_message_id nullable, redacted_error_code. UNIQUE(user_id,occurrence_id,attempt_no). No raw Telegram response or message content. |
| telegram_connections | id, user_id UNIQUE, chat_id protected server-only and globally unique, linked_at, disabled_at nullable. Never return raw chat_id from API. Delete on disconnect. Encrypt at rest with server-managed secret where supported; never log. |
| telegram_link_tokens | id, user_id, token_hash UNIQUE, expires_at, consumed_at nullable; ten-minute single-use proposed expiry. Store no plaintext token. |
| work_notes | id, user_id, body (1–4000 chars), occurred_at, local_date, timezone_at_log, duration_minutes nullable integer 1–1440, version >=1. Explicit duration only; no inferred hours. |
| plan_revisions | id, user_id, plan_id, base_plan_version, base_preferences_version, status proposed/approved/rejected/expired/superseded, schema_version, before_snapshot/after_snapshot/reasons/conflicts bounded JSON, expires_at, decided_at nullable. Snapshots include affected reminder versions/generations. Immutable contents once proposed. |
| assistant_actions | id, user_id, kind reminder_batch/log_habit/log_work/plan_change, status awaiting_input/awaiting_confirmation/committed/rejected/expired, schema_version, validated_payload JSON, base_versions JSON, expires_at, result_refs JSON nullable. Durable action previews and clarification state; not a full chat archive. |
| idempotency_records | id, user_id, route_key, key, request_hash, response_status, response_body bounded JSON, expires_at. UNIQUE(user_id,route_key,key). Stores committed mutation result in same transaction; no cached uncommitted success. |

Additional required columns: habits, habit_logs and reminder_occurrences each have version >=1 for optimistic API updates. assistant_actions.kind also supports settings_preview and reminder_edit; these use the same validated payload/version/expiry mechanism. Local plan-item movement can override one occurrence without changing the daily definition: snapshot the occurrence version and update its due_at/plan_item_id at approval. A recurrence edit instead increments definition generation. Preserve original scheduled_at for history.

Operational tables (not personal data stores): worker_heartbeats keyed by process role, with last_seen_at; telegram_processed_updates keyed by provider update_id, with expires_at and no payload. Index both expiry/heartbeat timestamps; deduplicate webhook processing transactionally with linking. Settings previews and reminder previews use assistant_actions, not a second proposal subsystem. All associated personal action rows retain user_id ownership.

No stored hydration totals; sum active amounts by habit and recorded local_date. Generic completion uses a partial unique index on (user_id,habit_id,local_date) WHERE undone_at IS NULL AND amount_ml IS NULL. Service enforces log kind matches habit kind. A mutable habit target affects current/future suppression, not historical logged quantities.

## Relationships

Auth identity 1:1 profile. Profile 1:N every personal entity. Routine group 1:N definitions; habit 1:N definitions and logs. Definition 1:N occurrences; occurrence 1:N attempts. Plan 1:N items and revisions. Item optionally links N occurrences, each occurrence to at most one item. Action references validated domain IDs via service checks; JSON references never bypass owner checks.

Journal summaries are generated on demand, returned for review/copy, not stored as another factual record. No mandatory conversation history or LangGraph checkpoint store. Resume from durable action/proposal records with fresh authorization.

## Constraints and indexes

- All FK child columns indexed with user_id first; all owner reads start with user_id.
- daily_plans UNIQUE(user_id,local_date); plan_items (user_id,plan_id,starts_at).
- work_notes (user_id,local_date,occurred_at,id); habit_logs (user_id,habit_id,local_date) partial active; habits partial UNIQUE(user_id) WHERE kind='hydration' AND active.
- reminder_definitions (user_id,active); occurrences UNIQUE slot key above; (user_id,due_at,id) for dashboard.
- Worker partial index (next_attempt_at,due_at,id) for pending/retry_wait; separate partial (lease_until,id) for claimed recovery; definition FK index supports cancellation/regeneration.
- attempts (user_id,occurrence_id,started_at); revisions (user_id,plan_id,status); actions (user_id,status,expires_at); expiry indexes for tokens and idempotency cleanup.
- Checks enforce recurrence shape, timestamps, positive quantities and valid enum states. Service validates transitions, IANA names, local-day meaning, plan non-overlap and cross-table habit kinds. Lock the daily plan when changing timeline; deterministic overlap validation inside that lock prevents concurrent overlapping writes. No extension requirement for a generic solver.

## Transaction boundaries and recovery

Reminder creation commits definitions, initial occurrences and idempotency result together. Grouped reminder confirmation is all-or-nothing. Edit increments generation; cancels future unsent old-generation rows and generates replacements in the same transaction. Retain old rows for delivery history. Unique slot keys plus generation prevent repeated expansion; worker checks current generation so old rows cannot dispatch.

Worker claims row with SKIP LOCKED, persists lease/attempt identity, commits, then sends outside transaction. Persist started attempt immediately before send. Record result using compare-and-set on lease_token so expired workers cannot overwrite newer claims. Retry transient/unknown errors at proposed 30s, 2m, 10m, bounded by five attempts and expiry; permanent errors fail immediately. Lease recovery treats unfinished attempt as unknown. External sends cannot be rolled back; an accepted send followed by DB failure may duplicate on retry. Delivered means provider accepted; complete/dismiss remain user actions. Terminal user states cannot be overwritten by late send results, but attempt outcome is retained.

Quiet-hour deferral leaves occurrence pending with new due_at; expiry skips it. Personal mode suppresses optional work occurrences as skipped with reason; urgent work remains subject to quiet hours. Completion/target reached skips pending same-day prompts. Hydration undo/edit or target increase re-evaluates only future slots and can restore skips caused solely by target completion; never replay past alerts. Snooze preserves slot identity and must remain before expiry and pass quiet-hour validation.

Approve revision: lock daily_plan and affected definitions; compare base versions and current states; revalidate; update items, generation and future unsent occurrences; bump plan version; mark approved; persist idempotent result, all in one transaction. Any error rolls everything back. Already approved returns stored outcome; stale proposal gets 409. No external provider call inside this transaction.

Settings changes preview before save; compare preferences_version, increment it and regenerate affected future occurrences atomically. Journal/habit edits use row versions or plan revalidation where relevant. No historical date rewriting after timezone edits.

## Retention and deletion

Users can edit/delete notes and logs, disconnect Telegram and disable reminders. Account deletion first marks deleting and disables dispatch; purge all user-owned rows with cascade, then delete Auth identity through server-only admin operation. Persist deletion intent on profile until app/Auth cleanup succeeds; retries and reconciliation handle partial failures. Already-sent Telegram messages and provider retention cannot be recalled; disclose this.

Proposed retention: expired tokens/actions/idempotency entries purged after 24 hours past expiry; redacted delivery attempts 30 days; decisions/snapshots 30 days unless user deletes sooner. These are operational defaults to confirm, not archival promises. Do not log personal payloads. P1 goals/milestones/curated links and demo clock fields require later approved migrations.
