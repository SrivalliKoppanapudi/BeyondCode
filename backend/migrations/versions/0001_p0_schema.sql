CREATE SCHEMA IF NOT EXISTS extensions
-- statement
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions
-- statement
REVOKE ALL ON SCHEMA beyondcode FROM PUBLIC, anon, authenticated, service_role
-- statement
GRANT USAGE ON SCHEMA beyondcode, extensions TO beyondcode_api
-- statement
CREATE FUNCTION beyondcode.request_owner() RETURNS uuid
       LANGUAGE sql STABLE SET search_path = pg_catalog AS $$
         SELECT nullif(current_setting('beyondcode.user_id', true), '')::uuid
       $$
-- statement
REVOKE ALL ON FUNCTION beyondcode.request_owner() FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION beyondcode.request_owner() TO beyondcode_api
-- statement
CREATE TABLE beyondcode.resources (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	title VARCHAR(200) NOT NULL,
	description VARCHAR(2000) NOT NULL,
	url VARCHAR(2048) NOT NULL,
	topics VARCHAR(80)[] DEFAULT '{}' NOT NULL,
	is_free BOOLEAN DEFAULT true NOT NULL,
	active BOOLEAN DEFAULT true NOT NULL,
	verified_at TIMESTAMP WITH TIME ZONE NOT NULL,
	version INTEGER DEFAULT '1' NOT NULL CHECK (version >= 1),
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	CHECK (is_free AND url LIKE 'https://%%' AND length(url) > 8),
	CHECK (cardinality(topics) <= 20),
	UNIQUE (url)
)
-- statement
CREATE INDEX ix_resources_active_verified ON beyondcode.resources (active, verified_at)
-- statement
ALTER TABLE beyondcode.resources ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.telegram_processed_updates (
	update_id INTEGER NOT NULL,
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (update_id)
)
-- statement
CREATE INDEX ix_processed_updates_expiry ON beyondcode.telegram_processed_updates (expires_at)
-- statement
ALTER TABLE beyondcode.telegram_processed_updates ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.worker_heartbeats (
	role VARCHAR(32) NOT NULL,
	last_seen_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (role)
)
-- statement
CREATE INDEX ix_heartbeats_last_seen ON beyondcode.worker_heartbeats (last_seen_at)
-- statement
ALTER TABLE beyondcode.worker_heartbeats ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.profiles (
	id UUID NOT NULL,
	timezone VARCHAR(128) NOT NULL,
	work_days SMALLINT[] NOT NULL,
	work_start TIME WITHOUT TIME ZONE NOT NULL,
	work_end TIME WITHOUT TIME ZONE NOT NULL,
	bedtime TIME WITHOUT TIME ZONE NOT NULL,
	wake_time TIME WITHOUT TIME ZONE,
	quiet_start TIME WITHOUT TIME ZONE,
	quiet_end TIME WITHOUT TIME ZONE,
	interests VARCHAR(80)[] DEFAULT '{}' NOT NULL,
	mode VARCHAR(8) DEFAULT 'work' NOT NULL,
	reminders_enabled BOOLEAN DEFAULT false NOT NULL,
	ai_consent_at TIMESTAMP WITH TIME ZONE,
	onboarding_completed_at TIMESTAMP WITH TIME ZONE,
	deleting_at TIMESTAMP WITH TIME ZONE,
	preferences_version INTEGER DEFAULT '1' NOT NULL CHECK (preferences_version >= 1),
	journal_indexing_enabled BOOLEAN DEFAULT false NOT NULL,
	memory_retrieval_enabled BOOLEAN DEFAULT false NOT NULL,
	indexing_consent_at TIMESTAMP WITH TIME ZONE,
	memory_consent_at TIMESTAMP WITH TIME ZONE,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	CHECK (work_days <@ ARRAY[0,1,2,3,4,5,6]::smallint[] AND cardinality(work_days) <= 7 AND array_position(work_days, NULL::smallint) IS NULL),
	CHECK (cardinality(interests) <= 20),
	CHECK (mode IN ('work','personal')),
	CHECK (work_start <> work_end),
	CHECK ((quiet_start IS NULL AND quiet_end IS NULL) OR (quiet_start IS NOT NULL AND quiet_end IS NOT NULL AND quiet_start <> quiet_end)),
	CHECK (NOT journal_indexing_enabled OR indexing_consent_at IS NOT NULL),
	CHECK (NOT memory_retrieval_enabled OR memory_consent_at IS NOT NULL),
	CONSTRAINT profiles_auth_subject_fk FOREIGN KEY(id) REFERENCES auth.users (id) ON DELETE CASCADE
)
-- statement
ALTER TABLE beyondcode.profiles ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.ai_memories (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	content VARCHAR(1000) NOT NULL,
	version INTEGER DEFAULT '1' NOT NULL CHECK (version >= 1),
	active BOOLEAN DEFAULT true NOT NULL,
	confirmed_at TIMESTAMP WITH TIME ZONE NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	CHECK (length(content) > 0),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE,
	UNIQUE (user_id, id)
)
-- statement
CREATE INDEX ix_ai_memories_owner ON beyondcode.ai_memories (user_id)
-- statement
CREATE INDEX ix_memories_owner_active ON beyondcode.ai_memories (user_id, active, updated_at, id)
-- statement
ALTER TABLE beyondcode.ai_memories ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.assistant_actions (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	kind VARCHAR(24) NOT NULL,
	status VARCHAR(24) NOT NULL,
	schema_version INTEGER DEFAULT '1' NOT NULL CHECK (schema_version >= 1),
	validated_payload JSONB NOT NULL,
	base_versions JSONB NOT NULL,
	result_refs JSONB,
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	CHECK (kind IN ('reminder_batch','log_habit','log_work','plan_change','settings_preview','reminder_edit','memory_save','memory_edit')),
	CHECK (status IN ('awaiting_input','awaiting_confirmation','committed','rejected','expired')),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE
)
-- statement
CREATE INDEX ix_actions_expiry ON beyondcode.assistant_actions (expires_at)
-- statement
CREATE INDEX ix_actions_owner_status_expiry ON beyondcode.assistant_actions (user_id, status, expires_at)
-- statement
CREATE INDEX ix_assistant_actions_owner ON beyondcode.assistant_actions (user_id)
-- statement
ALTER TABLE beyondcode.assistant_actions ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.daily_plans (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	local_date DATE NOT NULL,
	timezone VARCHAR(128) NOT NULL,
	version INTEGER DEFAULT '1' NOT NULL CHECK (version >= 1),
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (user_id, local_date),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE,
	UNIQUE (user_id, id)
)
-- statement
CREATE INDEX ix_daily_plans_owner ON beyondcode.daily_plans (user_id)
-- statement
ALTER TABLE beyondcode.daily_plans ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.habits (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	title VARCHAR(200) NOT NULL,
	kind VARCHAR(12) NOT NULL,
	active BOOLEAN DEFAULT true NOT NULL,
	target_ml INTEGER,
	serving_ml INTEGER,
	paused_at TIMESTAMP WITH TIME ZONE,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	version INTEGER DEFAULT '1' NOT NULL CHECK (version >= 1),
	PRIMARY KEY (id),
	CHECK ((kind = 'hydration' AND target_ml IS NOT NULL AND serving_ml IS NOT NULL AND target_ml > 0 AND serving_ml > 0) OR (kind = 'daily' AND target_ml IS NULL AND serving_ml IS NULL)),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE,
	UNIQUE (user_id, id)
)
-- statement
CREATE INDEX ix_habits_owner ON beyondcode.habits (user_id)
-- statement
CREATE UNIQUE INDEX uq_habits_active_hydration ON beyondcode.habits (user_id) WHERE active AND kind = 'hydration'
-- statement
ALTER TABLE beyondcode.habits ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.idempotency_records (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	route_key VARCHAR(100) NOT NULL,
	key UUID NOT NULL,
	request_hash VARCHAR(64) NOT NULL,
	response_status SMALLINT NOT NULL CHECK (response_status BETWEEN 200 AND 299),
	response_body JSONB NOT NULL,
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (user_id, route_key, key),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE
)
-- statement
CREATE INDEX ix_idempotency_expiry ON beyondcode.idempotency_records (expires_at)
-- statement
CREATE INDEX ix_idempotency_records_owner ON beyondcode.idempotency_records (user_id)
-- statement
ALTER TABLE beyondcode.idempotency_records ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.routine_groups (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	title VARCHAR(200) NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE,
	UNIQUE (user_id, id)
)
-- statement
CREATE INDEX ix_routine_groups_owner ON beyondcode.routine_groups (user_id)
-- statement
ALTER TABLE beyondcode.routine_groups ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.telegram_connections (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	chat_id VARCHAR(128) NOT NULL,
	linked_at TIMESTAMP WITH TIME ZONE NOT NULL,
	disabled_at TIMESTAMP WITH TIME ZONE,
	PRIMARY KEY (id),
	UNIQUE (user_id),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE,
	UNIQUE (chat_id)
)
-- statement
CREATE INDEX ix_telegram_connections_owner ON beyondcode.telegram_connections (user_id)
-- statement
ALTER TABLE beyondcode.telegram_connections ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.telegram_link_tokens (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	token_hash BYTEA NOT NULL,
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
	consumed_at TIMESTAMP WITH TIME ZONE,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE,
	UNIQUE (token_hash)
)
-- statement
CREATE INDEX ix_telegram_link_tokens_owner ON beyondcode.telegram_link_tokens (user_id)
-- statement
CREATE INDEX ix_telegram_tokens_expiry ON beyondcode.telegram_link_tokens (expires_at)
-- statement
ALTER TABLE beyondcode.telegram_link_tokens ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.work_notes (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	body VARCHAR(4000) NOT NULL,
	occurred_at TIMESTAMP WITH TIME ZONE NOT NULL,
	local_date DATE NOT NULL,
	timezone_at_log VARCHAR(128) NOT NULL,
	duration_minutes SMALLINT CHECK (duration_minutes BETWEEN 1 AND 1440),
	version INTEGER DEFAULT '1' NOT NULL CHECK (version >= 1),
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	CHECK (length(body) > 0),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE,
	UNIQUE (user_id, id)
)
-- statement
CREATE INDEX ix_work_notes_owner ON beyondcode.work_notes (user_id)
-- statement
CREATE INDEX ix_work_notes_owner_day ON beyondcode.work_notes (user_id, local_date, occurred_at, id)
-- statement
ALTER TABLE beyondcode.work_notes ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.embedding_jobs (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	scope VARCHAR(8) NOT NULL,
	source_type VARCHAR(8) NOT NULL,
	user_id UUID,
	note_id UUID,
	memory_id UUID,
	resource_id UUID,
	source_id UUID GENERATED ALWAYS AS (coalesce(note_id, memory_id, resource_id)) STORED NOT NULL,
	source_version INTEGER DEFAULT '1' NOT NULL CHECK (source_version >= 1),
	model_revision VARCHAR(160) NOT NULL,
	status VARCHAR(12) DEFAULT 'pending' NOT NULL,
	attempts INTEGER DEFAULT '0' NOT NULL CHECK (attempts >= 0),
	next_attempt_at TIMESTAMP WITH TIME ZONE NOT NULL,
	lease_token UUID,
	lease_until TIMESTAMP WITH TIME ZONE,
	error_code VARCHAR(64),
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id, note_id) REFERENCES beyondcode.work_notes (user_id, id) ON DELETE CASCADE,
	FOREIGN KEY(user_id, memory_id) REFERENCES beyondcode.ai_memories (user_id, id) ON DELETE CASCADE,
	CHECK (num_nonnulls(note_id, memory_id, resource_id) = 1),
	CHECK ((scope = 'private' AND user_id IS NOT NULL AND ((source_type = 'note' AND note_id IS NOT NULL) OR (source_type = 'memory' AND memory_id IS NOT NULL))) OR (scope = 'public' AND user_id IS NULL AND source_type = 'resource' AND resource_id IS NOT NULL)),
	UNIQUE (source_type, source_id, source_version, model_revision),
	CHECK (status IN ('pending','claimed','retry_wait','succeeded','failed','cancelled')),
	CHECK (status <> 'claimed' OR (lease_token IS NOT NULL AND lease_until IS NOT NULL)),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE,
	FOREIGN KEY(resource_id) REFERENCES beyondcode.resources (id) ON DELETE CASCADE
)
-- statement
CREATE INDEX ix_embedding_jobs_memory ON beyondcode.embedding_jobs (user_id, memory_id)
-- statement
CREATE INDEX ix_embedding_jobs_note ON beyondcode.embedding_jobs (user_id, note_id)
-- statement
CREATE INDEX ix_embedding_jobs_resource ON beyondcode.embedding_jobs (resource_id)
-- statement
CREATE INDEX ix_jobs_dispatch ON beyondcode.embedding_jobs (next_attempt_at, id) WHERE status IN ('pending','retry_wait')
-- statement
CREATE INDEX ix_jobs_lease ON beyondcode.embedding_jobs (lease_until, id) WHERE status = 'claimed'
-- statement
ALTER TABLE beyondcode.embedding_jobs ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.habit_logs (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	habit_id UUID NOT NULL,
	occurred_at TIMESTAMP WITH TIME ZONE NOT NULL,
	local_date DATE NOT NULL,
	timezone_at_log VARCHAR(128) NOT NULL,
	amount_ml INTEGER CHECK (amount_ml > 0),
	undone_at TIMESTAMP WITH TIME ZONE,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	version INTEGER DEFAULT '1' NOT NULL CHECK (version >= 1),
	PRIMARY KEY (id),
	FOREIGN KEY(user_id, habit_id) REFERENCES beyondcode.habits (user_id, id) ON DELETE CASCADE,
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE
)
-- statement
CREATE INDEX ix_habit_logs_active_day ON beyondcode.habit_logs (user_id, habit_id, local_date) WHERE undone_at IS NULL
-- statement
CREATE INDEX ix_habit_logs_habit_id ON beyondcode.habit_logs (user_id, habit_id)
-- statement
CREATE INDEX ix_habit_logs_owner ON beyondcode.habit_logs (user_id)
-- statement
CREATE UNIQUE INDEX uq_habit_logs_daily_completion ON beyondcode.habit_logs (user_id, habit_id, local_date) WHERE undone_at IS NULL AND amount_ml IS NULL
-- statement
ALTER TABLE beyondcode.habit_logs ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.plan_items (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	plan_id UUID NOT NULL,
	title VARCHAR(200) NOT NULL,
	starts_at TIMESTAMP WITH TIME ZONE NOT NULL,
	ends_at TIMESTAMP WITH TIME ZONE NOT NULL,
	fixed BOOLEAN DEFAULT false NOT NULL,
	category VARCHAR(8) NOT NULL,
	status VARCHAR(12) DEFAULT 'planned' NOT NULL,
	earliest_at TIMESTAMP WITH TIME ZONE,
	latest_end_at TIMESTAMP WITH TIME ZONE,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id, plan_id) REFERENCES beyondcode.daily_plans (user_id, id) ON DELETE CASCADE,
	CHECK (ends_at > starts_at),
	CHECK (status IN ('planned','completed','cancelled')),
	CHECK (category IN ('work','personal')),
	CHECK (earliest_at IS NULL OR latest_end_at IS NULL OR latest_end_at - earliest_at >= ends_at - starts_at),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE,
	UNIQUE (user_id, id)
)
-- statement
CREATE INDEX ix_plan_items_owner ON beyondcode.plan_items (user_id)
-- statement
CREATE INDEX ix_plan_items_plan_id ON beyondcode.plan_items (user_id, plan_id)
-- statement
CREATE INDEX ix_plan_items_timeline ON beyondcode.plan_items (user_id, plan_id, starts_at)
-- statement
ALTER TABLE beyondcode.plan_items ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.plan_revisions (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	plan_id UUID NOT NULL,
	base_plan_version INTEGER DEFAULT '1' NOT NULL CHECK (base_plan_version >= 1),
	base_preferences_version INTEGER DEFAULT '1' NOT NULL CHECK (base_preferences_version >= 1),
	status VARCHAR(16) NOT NULL,
	schema_version INTEGER DEFAULT '1' NOT NULL CHECK (schema_version >= 1),
	before_snapshot JSONB NOT NULL,
	after_snapshot JSONB NOT NULL,
	reasons JSONB NOT NULL,
	conflicts JSONB NOT NULL,
	context_refs JSONB NOT NULL,
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
	decided_at TIMESTAMP WITH TIME ZONE,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id, plan_id) REFERENCES beyondcode.daily_plans (user_id, id) ON DELETE CASCADE,
	CHECK (status IN ('proposed','approved','rejected','expired','superseded')),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE
)
-- statement
CREATE INDEX ix_plan_revisions_owner ON beyondcode.plan_revisions (user_id)
-- statement
CREATE INDEX ix_plan_revisions_owner_status ON beyondcode.plan_revisions (user_id, plan_id, status)
-- statement
CREATE INDEX ix_plan_revisions_plan_id ON beyondcode.plan_revisions (user_id, plan_id)
-- statement
ALTER TABLE beyondcode.plan_revisions ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.reminder_definitions (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	group_id UUID,
	habit_id UUID,
	title VARCHAR(200) NOT NULL,
	category VARCHAR(8) NOT NULL,
	urgent BOOLEAN DEFAULT false NOT NULL,
	active BOOLEAN DEFAULT true NOT NULL,
	recurrence VARCHAR(8) NOT NULL,
	once_at TIMESTAMP WITH TIME ZONE,
	local_time TIME WITHOUT TIME ZONE,
	timezone VARCHAR(128),
	starts_on DATE,
	ends_on DATE,
	generation INTEGER DEFAULT '1' NOT NULL CHECK (generation >= 1),
	version INTEGER DEFAULT '1' NOT NULL CHECK (version >= 1),
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id, group_id) REFERENCES beyondcode.routine_groups (user_id, id) ON DELETE NO ACTION,
	FOREIGN KEY(user_id, habit_id) REFERENCES beyondcode.habits (user_id, id) ON DELETE NO ACTION,
	CHECK (category IN ('work','personal')),
	CHECK ((recurrence = 'once' AND once_at IS NOT NULL AND local_time IS NULL AND timezone IS NULL AND starts_on IS NULL AND ends_on IS NULL) OR (recurrence = 'daily' AND once_at IS NULL AND local_time IS NOT NULL AND timezone IS NOT NULL AND starts_on IS NOT NULL)),
	CHECK (ends_on IS NULL OR ends_on >= starts_on),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE,
	UNIQUE (user_id, id)
)
-- statement
CREATE INDEX ix_definitions_owner_active ON beyondcode.reminder_definitions (user_id, active)
-- statement
CREATE INDEX ix_reminder_definitions_group_id ON beyondcode.reminder_definitions (user_id, group_id)
-- statement
CREATE INDEX ix_reminder_definitions_habit_id ON beyondcode.reminder_definitions (user_id, habit_id)
-- statement
CREATE INDEX ix_reminder_definitions_owner ON beyondcode.reminder_definitions (user_id)
-- statement
ALTER TABLE beyondcode.reminder_definitions ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.retrieval_chunks (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	scope VARCHAR(8) NOT NULL,
	source_type VARCHAR(8) NOT NULL,
	user_id UUID,
	note_id UUID,
	memory_id UUID,
	resource_id UUID,
	source_id UUID GENERATED ALWAYS AS (coalesce(note_id, memory_id, resource_id)) STORED NOT NULL,
	source_version INTEGER DEFAULT '1' NOT NULL CHECK (source_version >= 1),
	model_revision VARCHAR(160) NOT NULL,
	chunk_index INTEGER NOT NULL CHECK (chunk_index >= 0),
	content TEXT NOT NULL,
	content_hash VARCHAR(64) NOT NULL,
	embedding extensions.vector(384) NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id, note_id) REFERENCES beyondcode.work_notes (user_id, id) ON DELETE CASCADE,
	FOREIGN KEY(user_id, memory_id) REFERENCES beyondcode.ai_memories (user_id, id) ON DELETE CASCADE,
	CHECK (num_nonnulls(note_id, memory_id, resource_id) = 1),
	CHECK ((scope = 'private' AND user_id IS NOT NULL AND ((source_type = 'note' AND note_id IS NOT NULL) OR (source_type = 'memory' AND memory_id IS NOT NULL))) OR (scope = 'public' AND user_id IS NULL AND source_type = 'resource' AND resource_id IS NOT NULL)),
	UNIQUE (source_type, source_id, source_version, model_revision, chunk_index),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE,
	FOREIGN KEY(resource_id) REFERENCES beyondcode.resources (id) ON DELETE CASCADE
)
-- statement
CREATE INDEX ix_chunks_private_search ON beyondcode.retrieval_chunks (user_id, source_type, model_revision, source_version) WHERE scope = 'private'
-- statement
CREATE INDEX ix_chunks_public_search ON beyondcode.retrieval_chunks (source_type, model_revision) WHERE scope = 'public'
-- statement
CREATE INDEX ix_retrieval_chunks_memory ON beyondcode.retrieval_chunks (user_id, memory_id)
-- statement
CREATE INDEX ix_retrieval_chunks_note ON beyondcode.retrieval_chunks (user_id, note_id)
-- statement
CREATE INDEX ix_retrieval_chunks_resource ON beyondcode.retrieval_chunks (resource_id)
-- statement
ALTER TABLE beyondcode.retrieval_chunks ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.reminder_occurrences (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	definition_id UUID NOT NULL,
	generation INTEGER DEFAULT '1' NOT NULL CHECK (generation >= 1),
	slot_key VARCHAR(32) NOT NULL,
	scheduled_at TIMESTAMP WITH TIME ZONE NOT NULL,
	due_at TIMESTAMP WITH TIME ZONE NOT NULL,
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
	local_date DATE NOT NULL,
	timezone VARCHAR(128) NOT NULL,
	plan_item_id UUID,
	status VARCHAR(16) DEFAULT 'pending' NOT NULL,
	skip_reason VARCHAR(64),
	lease_token UUID,
	lease_until TIMESTAMP WITH TIME ZONE,
	next_attempt_at TIMESTAMP WITH TIME ZONE,
	attempt_count INTEGER DEFAULT '0' NOT NULL CHECK (attempt_count >= 0),
	delivered_at TIMESTAMP WITH TIME ZONE,
	completed_at TIMESTAMP WITH TIME ZONE,
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	version INTEGER DEFAULT '1' NOT NULL CHECK (version >= 1),
	PRIMARY KEY (id),
	FOREIGN KEY(user_id, definition_id) REFERENCES beyondcode.reminder_definitions (user_id, id) ON DELETE CASCADE,
	FOREIGN KEY(user_id, plan_item_id) REFERENCES beyondcode.plan_items (user_id, id) ON DELETE NO ACTION,
	UNIQUE (user_id, definition_id, generation, slot_key),
	CHECK (expires_at > scheduled_at),
	CHECK (status IN ('pending','claimed','retry_wait','delivered','completed','dismissed','cancelled','skipped','failed')),
	CHECK (status <> 'claimed' OR (lease_token IS NOT NULL AND lease_until IS NOT NULL)),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE,
	UNIQUE (user_id, id)
)
-- statement
CREATE INDEX ix_occurrences_dispatch ON beyondcode.reminder_occurrences (next_attempt_at, due_at, id) WHERE status IN ('pending','retry_wait')
-- statement
CREATE INDEX ix_occurrences_lease ON beyondcode.reminder_occurrences (lease_until, id) WHERE status = 'claimed'
-- statement
CREATE INDEX ix_occurrences_owner_due ON beyondcode.reminder_occurrences (user_id, due_at, id)
-- statement
CREATE INDEX ix_reminder_occurrences_definition_id ON beyondcode.reminder_occurrences (user_id, definition_id)
-- statement
CREATE INDEX ix_reminder_occurrences_owner ON beyondcode.reminder_occurrences (user_id)
-- statement
CREATE INDEX ix_reminder_occurrences_plan_item_id ON beyondcode.reminder_occurrences (user_id, plan_item_id)
-- statement
ALTER TABLE beyondcode.reminder_occurrences ENABLE ROW LEVEL SECURITY
-- statement
CREATE TABLE beyondcode.notification_attempts (
	id UUID DEFAULT gen_random_uuid() NOT NULL,
	user_id UUID NOT NULL,
	occurrence_id UUID NOT NULL,
	attempt_no INTEGER NOT NULL CHECK (attempt_no >= 1),
	lease_token UUID NOT NULL,
	started_at TIMESTAMP WITH TIME ZONE NOT NULL,
	finished_at TIMESTAMP WITH TIME ZONE,
	outcome VARCHAR(12) NOT NULL,
	provider_message_id VARCHAR(128),
	redacted_error_code VARCHAR(64),
	PRIMARY KEY (id),
	FOREIGN KEY(user_id, occurrence_id) REFERENCES beyondcode.reminder_occurrences (user_id, id) ON DELETE CASCADE,
	UNIQUE (user_id, occurrence_id, attempt_no),
	CHECK (outcome IN ('started','accepted','transient','permanent','unknown')),
	FOREIGN KEY(user_id) REFERENCES beyondcode.profiles (id) ON DELETE CASCADE
)
-- statement
CREATE INDEX ix_attempts_owner_started ON beyondcode.notification_attempts (user_id, occurrence_id, started_at)
-- statement
CREATE INDEX ix_notification_attempts_occurrence_id ON beyondcode.notification_attempts (user_id, occurrence_id)
-- statement
CREATE INDEX ix_notification_attempts_owner ON beyondcode.notification_attempts (user_id)
-- statement
ALTER TABLE beyondcode.notification_attempts ENABLE ROW LEVEL SECURITY
-- statement
REVOKE ALL ON ALL TABLES IN SCHEMA beyondcode FROM PUBLIC, anon, authenticated, service_role
-- statement
CREATE POLICY profile_owner ON beyondcode.profiles TO beyondcode_api USING (id = beyondcode.request_owner()) WITH CHECK (id = beyondcode.request_owner())
-- statement
CREATE POLICY owned_row ON beyondcode.ai_memories TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.daily_plans TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.habits TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.idempotency_records TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.routine_groups TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.telegram_connections TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.telegram_link_tokens TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.work_notes TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.habit_logs TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.plan_items TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.plan_revisions TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.reminder_definitions TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.reminder_occurrences TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY owned_row ON beyondcode.notification_attempts TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL)) WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY action_read ON beyondcode.assistant_actions FOR SELECT TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY settings_preview_write ON beyondcode.assistant_actions TO beyondcode_api USING (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL) AND kind = 'settings_preview') WITH CHECK (user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL) AND kind = 'settings_preview')
-- statement
CREATE POLICY verified_resource ON beyondcode.resources FOR SELECT TO beyondcode_api USING (active AND is_free AND verified_at IS NOT NULL AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE POLICY eligible_source ON beyondcode.retrieval_chunks FOR SELECT TO beyondcode_api USING (
      EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL) AND (
        (scope = 'public' AND EXISTS (
          SELECT 1 FROM beyondcode.resources r WHERE r.id = resource_id AND r.version = source_version
        )) OR (scope = 'private' AND user_id = beyondcode.request_owner() AND EXISTS (
          SELECT 1 FROM beyondcode.profiles p WHERE p.id = retrieval_chunks.user_id AND (
            (source_type = 'note' AND p.journal_indexing_enabled AND p.indexing_consent_at IS NOT NULL
              AND EXISTS (SELECT 1 FROM beyondcode.work_notes n WHERE n.id = note_id
                AND n.user_id = p.id AND n.version = source_version))
            OR (source_type = 'memory' AND p.memory_retrieval_enabled AND p.memory_consent_at IS NOT NULL
              AND EXISTS (SELECT 1 FROM beyondcode.ai_memories m WHERE m.id = memory_id
                AND m.user_id = p.id AND m.active AND m.version = source_version))
          )
        ))
      )
    )
-- statement
CREATE POLICY private_jobs ON beyondcode.embedding_jobs FOR SELECT TO beyondcode_api USING (scope = 'private' AND user_id = beyondcode.request_owner() AND EXISTS (SELECT 1 FROM beyondcode.profiles p WHERE p.id = beyondcode.request_owner() AND p.deleting_at IS NULL))
-- statement
CREATE FUNCTION beyondcode.purge_journal_index() RETURNS void
       LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog AS $$
         DELETE FROM beyondcode.retrieval_chunks c
          WHERE c.user_id = beyondcode.request_owner() AND c.source_type = 'note';
         DELETE FROM beyondcode.embedding_jobs j
          WHERE j.user_id = beyondcode.request_owner() AND j.source_type = 'note';
       $$
-- statement
REVOKE ALL ON FUNCTION beyondcode.purge_journal_index() FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION beyondcode.purge_journal_index() TO beyondcode_api
-- statement
GRANT SELECT ON beyondcode.profiles, beyondcode.daily_plans, beyondcode.habits, beyondcode.plan_items, beyondcode.reminder_definitions, beyondcode.reminder_occurrences, beyondcode.idempotency_records, beyondcode.assistant_actions, beyondcode.work_notes, beyondcode.ai_memories, beyondcode.retrieval_chunks, beyondcode.resources, beyondcode.embedding_jobs TO beyondcode_api
-- statement
GRANT INSERT ON beyondcode.profiles, beyondcode.daily_plans, beyondcode.habits, beyondcode.idempotency_records, beyondcode.assistant_actions TO beyondcode_api
-- statement
GRANT UPDATE (timezone, work_days, work_start, work_end, bedtime, wake_time, quiet_start, quiet_end, interests, reminders_enabled, ai_consent_at, journal_indexing_enabled, memory_retrieval_enabled, indexing_consent_at, memory_consent_at, preferences_version, updated_at) ON beyondcode.profiles TO beyondcode_api
-- statement
GRANT UPDATE (status, updated_at) ON beyondcode.assistant_actions TO beyondcode_api
-- statement
GRANT UPDATE (request_hash, response_status, response_body, expires_at)
ON beyondcode.idempotency_records TO beyondcode_api
