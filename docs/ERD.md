# Entity Relationship Diagram

Mandatory P0 PostgreSQL + pgvector model, consistent with DATABASE_DESIGN.md. No schema applied. Every entity there is included below; P1 goals/milestones/demo entities have no approved detailed schema yet and are deliberately excluded from initial migrations, not removed from the product backlog.

Mermaid shows PK/FK/UK and cardinality. Composite ownership, partial uniqueness, checks and indexes are specified after the diagram because Mermaid cannot express their SQL semantics. UUID id PKs and created_at/updated_at conventions follow DATABASE_DESIGN.md; fields below list domain and key columns. auth_users represents Supabase-managed auth.users, not a second application credential table.

```mermaid
erDiagram
    auth_users ||--o| profiles : onboards
    profiles ||--o{ routine_groups : owns
    profiles ||--o{ habits : owns
    profiles ||--o{ habit_logs : owns
    profiles ||--o{ daily_plans : owns
    profiles ||--o{ plan_items : owns
    profiles ||--o{ reminder_definitions : owns
    profiles ||--o{ reminder_occurrences : owns
    profiles ||--o{ notification_attempts : owns
    profiles ||--o| telegram_connections : links
    profiles ||--o{ telegram_link_tokens : requests
    profiles ||--o{ work_notes : owns
    profiles ||--o{ plan_revisions : owns
    profiles ||--o{ assistant_actions : owns
    profiles ||--o{ idempotency_records : owns
    profiles ||--o{ ai_memories : confirms
    profiles o|--o{ retrieval_chunks : private_owner
    profiles o|--o{ embedding_jobs : private_owner
    routine_groups o|--o{ reminder_definitions : groups
    habits o|--o{ reminder_definitions : prompts
    habits ||--o{ habit_logs : records
    daily_plans ||--o{ plan_items : contains
    daily_plans ||--o{ plan_revisions : proposes
    reminder_definitions ||--o{ reminder_occurrences : expands
    plan_items o|--o{ reminder_occurrences : links
    reminder_occurrences ||--o{ notification_attempts : attempts
    work_notes o|--o{ retrieval_chunks : note_source
    ai_memories o|--o{ retrieval_chunks : memory_source
    resources o|--o{ retrieval_chunks : public_source
    work_notes o|--o{ embedding_jobs : indexes_note
    ai_memories o|--o{ embedding_jobs : indexes_memory
    resources o|--o{ embedding_jobs : indexes_resource

    auth_users {
        uuid id PK
    }
    profiles {
        uuid id PK, FK
        text timezone
        smallint_array work_days
        time work_start
        time work_end
        time bedtime
        time wake_time "nullable"
        time quiet_start "nullable pair"
        time quiet_end "nullable pair"
        text_array interests
        text mode "work or personal"
        boolean reminders_enabled
        timestamptz ai_consent_at "nullable"
        timestamptz onboarding_completed_at
        integer preferences_version
        timestamptz deleting_at "nullable"
        boolean journal_indexing_enabled
        boolean memory_retrieval_enabled
        timestamptz indexing_consent_at "nullable"
        timestamptz memory_consent_at "nullable"
    }
    routine_groups {
        uuid id PK
        uuid user_id FK
        text title
    }
    habits {
        uuid id PK
        uuid user_id FK
        text title
        text kind "hydration or daily"
        boolean active
        integer target_ml "hydration only"
        integer serving_ml "hydration only"
        timestamptz paused_at "nullable"
        integer version
    }
    habit_logs {
        uuid id PK
        uuid user_id FK
        uuid habit_id FK
        timestamptz occurred_at
        date local_date
        text timezone_at_log
        integer amount_ml "nullable for daily"
        timestamptz undone_at "nullable"
        integer version
    }
    daily_plans {
        uuid id PK
        uuid user_id FK
        date local_date
        text timezone
        integer version
    }
    plan_items {
        uuid id PK
        uuid user_id FK
        uuid plan_id FK
        text title
        timestamptz starts_at
        timestamptz ends_at
        boolean fixed
        text status
        text category
        timestamptz earliest_at "nullable"
        timestamptz latest_end_at "nullable"
    }
    reminder_definitions {
        uuid id PK
        uuid user_id FK
        uuid group_id FK "nullable"
        uuid habit_id FK "nullable"
        text title
        text category
        boolean urgent
        boolean active
        text recurrence "once or daily"
        timestamptz once_at "nullable"
        time local_time "nullable"
        text timezone
        date starts_on
        date ends_on "nullable"
        integer generation
        integer version
    }
    reminder_occurrences {
        uuid id PK
        uuid user_id FK
        uuid definition_id FK
        uuid plan_item_id FK "nullable"
        integer generation
        text slot_key
        timestamptz scheduled_at
        timestamptz due_at
        timestamptz expires_at
        date local_date
        text timezone
        text status
        text skip_reason "nullable"
        uuid lease_token "nullable"
        timestamptz lease_until "nullable"
        timestamptz next_attempt_at "nullable"
        integer attempt_count
        timestamptz delivered_at "nullable"
        timestamptz completed_at "nullable"
        integer version
    }
    notification_attempts {
        uuid id PK
        uuid user_id FK
        uuid occurrence_id FK
        integer attempt_no
        uuid lease_token
        timestamptz started_at
        timestamptz finished_at "nullable"
        text outcome
        text provider_message_id "nullable"
        text redacted_error_code
    }
    telegram_connections {
        uuid id PK
        uuid user_id FK, UK
        text chat_id UK "server-only protected"
        timestamptz linked_at
        timestamptz disabled_at "nullable"
    }
    telegram_link_tokens {
        uuid id PK
        uuid user_id FK
        text token_hash UK
        timestamptz expires_at
        timestamptz consumed_at "nullable"
    }
    work_notes {
        uuid id PK
        uuid user_id FK
        text body
        timestamptz occurred_at
        date local_date
        text timezone_at_log
        integer duration_minutes "nullable explicit only"
        integer version
    }
    plan_revisions {
        uuid id PK
        uuid user_id FK
        uuid plan_id FK
        integer base_plan_version
        integer base_preferences_version
        text status
        integer schema_version
        jsonb before_snapshot
        jsonb after_snapshot
        jsonb reasons
        jsonb conflicts
        jsonb context_refs
        timestamptz expires_at
        timestamptz decided_at "nullable"
    }
    assistant_actions {
        uuid id PK
        uuid user_id FK
        text kind
        text status
        integer schema_version
        jsonb validated_payload
        jsonb base_versions
        timestamptz expires_at
        jsonb result_refs "nullable"
    }
    idempotency_records {
        uuid id PK
        uuid user_id FK
        text route_key
        text key
        text request_hash
        integer response_status
        jsonb response_body
        timestamptz expires_at
    }
    ai_memories {
        uuid id PK
        uuid user_id FK
        text content
        integer version
        boolean active
        timestamptz confirmed_at
    }
    resources {
        uuid id PK
        text title
        text description
        text url UK
        text_array topics
        boolean is_free
        boolean active
        timestamptz verified_at
        integer version
    }
    retrieval_chunks {
        uuid id PK
        text scope
        uuid user_id FK "private only"
        uuid note_id FK "one source only"
        uuid memory_id FK "one source only"
        uuid resource_id FK "one source only"
        text source_type
        uuid source_id "generated coalesce"
        integer source_version
        integer chunk_index
        text content
        text content_hash
        vector embedding "384 dimensions NOT NULL"
        text model_revision
        timestamptz created_at
    }
    embedding_jobs {
        uuid id PK
        text scope
        uuid user_id FK "private only"
        uuid note_id FK "one source only"
        uuid memory_id FK "one source only"
        uuid resource_id FK "one source only"
        text source_type
        uuid source_id "generated coalesce"
        integer source_version
        text model_revision
        text status
        integer attempts
        timestamptz next_attempt_at
        uuid lease_token "nullable"
        timestamptz lease_until "nullable"
        text error_code "redacted"
    }
    worker_heartbeats {
        text role PK
        timestamptz last_seen_at
    }
    telegram_processed_updates {
        bigint update_id PK
        timestamptz expires_at
    }
```

## Constraints and deletion semantics

All personal child user_id columns reference profiles.id; profiles itself uses id as the Auth subject FK and has no user_id column. Personal child tables used as parents expose UNIQUE(user_id,id); every personal child-to-child link is a composite (user_id,parent_id) FK. Primary IDs remain globally unique. Private chunks/jobs require user_id and exactly one owned note/memory; public chunks/jobs require null user_id and exactly one resource. source_type matches the nonnull source FK. The three optional source lines in Mermaid are mutually exclusive, not three simultaneous parents. Public resources contain no personal data. Operational heartbeat/update-key tables contain no personal payloads and intentionally have no profile edge.

| Entity | Additional unique/check constraints |
|--- | ---|
| profiles | Valid IANA zone (service); work days unique 0–6; paired quiet times; unequal work/quiet bounds; mode enum; positive preferences_version |
| habits | Partial UNIQUE(user_id) for active hydration; positive hydration target/serving; null amounts for daily; version >=1 |
| habit_logs | Positive hydration amount; partial UNIQUE(user_id,habit_id,local_date) for active generic completion; version >=1 |
| daily_plans | UNIQUE(user_id,local_date), version >=1 |
| plan_items | ends_at > starts_at, flexible window fits duration; non-overlap validated under plan lock; category/status enums |
| reminder_definitions | Exactly one once/daily representation; generation/version >=1; ends_on >= starts_on if supplied |
| reminder_occurrences | UNIQUE(user_id,definition_id,generation,slot_key); expires_at > scheduled_at; nonnegative attempt_count, version >=1; state enum |
| notification_attempts | UNIQUE(user_id,occurrence_id,attempt_no), attempt_no >=1, outcome enum |
| connections/tokens | Unique user/chat mapping and token hash; token single-use/expiry service validation |
| work_notes | Body 1–4000 chars; optional explicit duration 1–1440 minutes; version >=1 |
| revisions/actions | State/kind enums; schema version; immutable validated proposal snapshots; owned source refs inside JSON checked by service |
| idempotency_records | UNIQUE(user_id,route_key,key); body hash comparison |
| ai_memories | Content 1–1000; confirmed_at required; version >=1 |
| resources | Unique HTTPS url; is_free=true; verified_at required; version >=1; title/description limits |
| retrieval_chunks | UNIQUE(source_type,source_id,source_version,model_revision,chunk_index); vector(384), finite/nonzero normalized encoding, chunk_index >=0; exactly-one-source/scope checks |
| embedding_jobs | UNIQUE(source_type,source_id,source_version,model_revision); same scope/source checks; attempts >=0 and state enum |

Account purge removes all personal child data, including vectors/jobs/actions/revisions; public resources survive. Keep profiles.deleting_at tombstone until server-side Auth deletion succeeds; Auth FK cascade then removes the remaining profile. Note/memory/resource deletion cascades its chunks/jobs. Habit deletion removes logs and cancels linked future reminders in a service transaction, detaching definitions before FK deletion. Plan item deletion detaches/cancels linked future occurrences before removal, retaining occurrence/attempt history. Ordinary reminder cancellation is a state change, not hard deletion. Auth cleanup is retryable as described in DATABASE_DESIGN.md.

## Index inventory

PKs/unique constraints create their backing indexes. All child FK access paths get indexes, user_id first for private links, resource_id for public source FKs. source_id is a generated discriminator key, not an additional FK. This applies to all owner edges above, not only the hot paths below.

| Access path | Index |
|--- | ---|
| Today timeline | plan_items(user_id,plan_id,starts_at) |
| Notes/date browse | work_notes(user_id,local_date,occurred_at,id) |
| Habit progress | habit_logs(user_id,habit_id,local_date) WHERE undone_at IS NULL |
| Routine listing | reminder_definitions(user_id,active) |
| Next reminder | reminder_occurrences(user_id,due_at,id) |
| Dispatch | reminder_occurrences(next_attempt_at,due_at,id) partial pending/retry_wait |
| Lease recovery | reminder_occurrences(lease_until,id) partial claimed |
| Delivery history | notification_attempts(user_id,occurrence_id,started_at) |
| Proposals/actions | plan_revisions(user_id,plan_id,status); assistant_actions(user_id,status,expires_at) |
| Expiry cleanup | telegram_link_tokens(expires_at); idempotency_records(expires_at); telegram_processed_updates(expires_at) |
| Worker health | worker_heartbeats(last_seen_at) |
| Memory listing | ai_memories(user_id,active,updated_at,id) |
| Catalog | resources(active,verified_at) plus unique URL |
| Private vector eligibility | retrieval_chunks(user_id,source_type,model_revision,source_version) WHERE scope='private' |
| Public vector eligibility | retrieval_chunks(source_type,model_revision) WHERE scope='public' |
| Embedding dispatch/recovery | embedding_jobs(next_attempt_at,id) partial pending/retry_wait; (lease_until,id) partial claimed |

Exact cosine ranking uses pgvector <=> over eligible rows with ownership/source filtering and RLS. No initial ANN index: HNSW vector_cosine_ops is an optional measured optimization requiring migration and recall/isolation tests. Vector dimensions/model revision changes require explicit versioned migration/reindex, never mixed-space comparisons. RLS and API policy rules are in DATABASE_DESIGN.md; the diagram does not grant access.

## Validation against DATABASE_DESIGN.md — 2026-12-08

Documentation-level audit covers 21 application/operational entities plus the managed auth_users identity. Each schema entity has a diagram block; all diagram relationship endpoints resolve. All personal child blocks contain user_id; profiles is the keyed identity exception. Private vector/job rows have conditional owner relationships and composite owned-source FKs; public-resource rows require null owner and cannot hold private source references. vector(384), model/source versions, unique chunk/job keys, exact cosine ranking and relevant indexes agree with the schema design.

Corrections made: Auth-to-profile zero-or-one onboarding cardinality now matches prose; optional group/habit and Telegram relationships are explicit; profiles is no longer described as having user_id; context_refs explicitly stores proposal source-version evidence in both schema and diagram; deletion tombstone lifetime and generated-source-key versus public FK terminology are aligned. PK/FK markers use canonical comma spacing.

Remaining enforcement is not proven by a diagram: actual migrations must create vector extension/type, composite FKs, checks, indexes, RLS/non-bypass roles and deletion cascades; tests must verify them against real PostgreSQL+pgvector. Shared created_at/updated_at conventions remain inherited from DATABASE_DESIGN.md rather than repeated in every block. Source-version checks, consent, source hydration and JSON references require service validation. No SQL/migration/runtime isolation test or graphical Mermaid rendering was performed in this documentation-only task.
