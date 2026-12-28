# REST API Design

Base /api/v1. JSON uses snake_case, UUID strings, ISO dates, RFC3339 UTC timestamps with Z and IANA timezone strings. Auth uses Supabase SDK directly; the application has no password endpoint. Health, onboarding and profile/settings routes are implemented. Other routes remain proposed.

## Common contract

Bearer access token required except health and Telegram webhook. Derive owner from JWT; reject user_id in input. Return 404 for missing or foreign-owned resources. Reject unknown fields. 201 for creation, 200 for reads/actions/updates, 204 with no body for deletion. Errors: {"error":{"code":"stale_version","message":"Refresh and preview again.","fields":{},"request_id":"uuid"}}. Codes: 400 invalid_request, 401 invalid_token, 403 consent_required, 404 not_found, 409 stale_version/idempotency_conflict, 422 validation_failed, 429 rate_limited, 503 provider_unavailable. Never expose stack traces, SQL or personal content in errors.

Lists: {"items":[],"next_cursor":null}; cursor scoped to authenticated query, limit default 20/max 100. Mutating POST requests use Idempotency-Key (UUID); persist response in mutation transaction for 24 hours. Same key/body returns same committed result; different body returns 409. After expiry resource state/version checks still prevent reapproving a proposal. PATCH requires expected_version where a version exists. Account deletion is independently idempotent.

Input limits: assistant message 2000 chars; note 4000; title 200; interests 20 x 80; summary range at most seven local days; proposal at most 30 remaining items and seven-day preview horizon. No arbitrary URLs/tool names accepted from client/model.

## Contract types

- Profile: {timezone, work_days:[0..6], work_start:"09:00", work_end:"18:00", bedtime:"23:00", wake_time:null|"07:00", quiet_start:null|"23:00", quiet_end:null|"07:00", interests:[], mode:"work"|"personal", reminders_enabled:true, ai_consent_at:null|timestamp, onboarding_completed_at:null|timestamp, preferences_version:1}. Times are local, work_days uses Monday=0. Consent is a distinct explicit UI control, not inferred from chat.
- Profile also includes journal_indexing_enabled, memory_retrieval_enabled, indexing_consent_at and memory_consent_at. Consent timestamps are server-owned; client submits explicit booleans through onboarding/settings, not fabricated timestamps. Generation consent, local indexing and memory retrieval are independent controls.
- Profile is a response shape, not a blanket mutation schema. Onboarding/settings accept only editable preferences and explicit ai_consent/indexing_consent/memory_consent booleans with enable flags as applicable; IDs, consent timestamps, deletion/onboarding timestamps and versions are server-controlled. expected_version is a concurrency precondition, not an arbitrary client version assignment. Confirmed source context is stored in plan_revisions.context_refs and assistant_actions.base_versions, not client-authoritative input.
- ReminderInput: {title, recurrence:{kind:"once",at:timestamp}|{kind:"daily",local_time:"22:00",timezone:"Asia/Kolkata",starts_on:date,ends_on:null|date}, category:"work"|"personal", urgent:false, habit_id:null|uuid, group_id:null|uuid}. Reminder adds id, active, version, generation. One-off timezone used for display comes from profile.
- Occurrence: {id,definition_id,scheduled_at,due_at,expires_at,status,skip_reason:null|string,version}. Version increments on state mutations; use for action conflicts.
- Habit: {id,title,kind:"hydration"|"daily",target_ml:null|2000,serving_ml:null|250,active:true,version}. Amounts are user examples, not defaults.
- HabitLog: {id,habit_id,occurred_at,local_date,amount_ml:null|250,undone_at:null|timestamp,version}. Version required for edits/undo.
- PlanItem: {id,title,starts_at,ends_at,fixed,category,status,earliest_at:null|timestamp,latest_end_at:null|timestamp}.
- Proposal: {id,status,base_plan_version,base_preferences_version,expires_at,before:[PlanItem],after:[PlanItem],changes:[{item_id,reason}],conflicts:[{item_id,code,message}],can_approve:boolean}. Unresolved conflicts cannot be approved.
- WorkNote: {id,body,occurred_at,local_date,duration_minutes:null|integer,version}. Local date derived server-side; timezone_at_log stored server-side.
- Progress: {habit_id,local_date,logged_ml:null|integer,target_ml:null|integer,remaining_ml:null|integer,completed:boolean}. remaining=max(0,target-logged); missing target is null, not zero.

## Profile, dashboard and privacy

| Endpoint | Request | Response |
|--- | --- | ---|
| GET /health | None | {status:"ok"}; no secrets or infrastructure details |
| GET /me | None | Profile; creates no implicit health preferences |
| POST /onboarding | Required Profile fields, optional habits:[], explicit ai_consent:boolean; notification linking may be skipped | 201 {profile,plan:{id,version,items:[]}}; empty plan allowed, no invented commitments |
| POST /settings/previews | {expected_version,changes:partial Profile} | {preview_id,expires_at,changes,affected_occurrences,conflicts}; durable validated action, no live mutation |
| PATCH /me | {expected_version,preview_id,changes:partial Profile} | Profile; requires matching unexpired preview for schedule-affecting changes; returns 409 on stale input |
| GET /today?date=YYYY-MM-DD | Optional date defaults to user's local today | {date,timezone,mode,plan:{id,version,items},habit_progress:[],work_notes:[],activity_summary,upcoming_reminders:[],next_reminder:null or Occurrence,delivery_status:{channel_connected,worker_last_seen_at:null or timestamp,limitations:[]}} |
| POST /mode | {mode:"personal" or "work",expected_version} | {profile,suppressed_count,suggestion:null or {text,source:"preferences"}}; optional summary uses separate endpoint |
| DELETE /me | {confirm:true} | 200 {status:"deletion_pending"}; repeat safe, disable delivery immediately, client signs out; cleanup retries on external Auth failure |

Today is a bounded projection, not a new source of truth. Worker health is operational metadata without personal records. Leisure suggestion can be a deterministic preference fallback when model unavailable; accept/dismiss need no schedule mutation or tracking entity.

## Routines and logs

| Endpoint | Request | Response |
|--- | --- | ---|
| GET /reminders | Cursor, active filter | Reminder list |
| GET /reminders/{id} | None | Reminder |
| POST /reminder-previews | {reminders:[ReminderInput],group_title:null or string} | {action_id,expires_at,reminders,resolved_occurrences,conflicts,requires_confirmation:true}; no live reminder writes |
| POST /reminders | {action_id} | 201 {group_id:null or uuid,reminders:[],occurrences:[]}; confirms persisted preview atomically |
| PATCH /reminders/{id} | {expected_version,changes:partial ReminderInput}; schedule changes first use /reminder-previews with reminder_id and expected_version | Reminder plus affected occurrence count; require preview action_id for schedule edits |
| DELETE /reminders/{id}?expected_version=N | None | 204; cancels definition/future unsent occurrences, retains history |
| GET /occurrences?from=timestamp&to=timestamp | Bounded seven-day window/cursor | Occurrence list |
| POST /occurrences/{id}/snooze-preview | {expected_version,snooze_until:timestamp} | {due_at,requires_confirmation:true}; resolves quiet hours with no live writes |
| POST /occurrences/{id}/actions | {action:"complete" or "dismiss" or "snooze",expected_version,snooze_until:null or timestamp,preview_due_at:null or timestamp} | {occurrence,progress:null or Progress}; confirm the resolved due time and use a future time before expiry |
| GET /habits | Cursor | Habit list |
| POST /habits | {title,kind,target_ml:null or integer,serving_ml:null or integer} | 201 Habit; no auto-reminders without explicit configured times |
| PATCH /habits/{id} | {expected_version,title?,target_ml?,serving_ml?,active?} | {habit,progress,affected_occurrences}; pause=active:false |
| DELETE /habits/{id} | None | 204; removes habit/logs, cancels linked future reminders in transaction |
| GET /habit-logs?habit_id=uuid&date=date | Cursor | HabitLog list |
| POST /habit-logs | {habit_id,occurred_at,amount_ml:null or integer} | 201 {log,progress}; hydration amount required or resolved from configured serving before confirmation |
| PATCH /habit-logs/{id} | {expected_version,amount_ml?,occurred_at?} | {log,progress}; owned habit kind cannot change |
| DELETE /habit-logs/{id}?expected_version=N | None | 204; semantic undo, soft-deactivates row and recalculates suppression |

Completing a generic-habit occurrence writes the daily completion log atomically; hydration completion alone never invents consumed amount. Complete/snooze/dismiss apply to an occurrence; cancel applies to a definition. Repeated complete is safe, conflicting terminal transition returns 409.

## Journal and planning

| Endpoint | Request | Response |
|--- | --- | ---|
| GET /work-notes?from=date&to=date | Cursor | WorkNote list |
| GET /work-notes/{id} | None | WorkNote |
| POST /work-notes | {body,occurred_at,duration_minutes:null or integer} | 201 WorkNote |
| PATCH /work-notes/{id} | {expected_version,body?,occurred_at?,duration_minutes?} | WorkNote |
| DELETE /work-notes/{id}?expected_version=N | None | 204 |
| POST /journal/summaries | {from:date,to:date,ai_consent?:boolean} | {status:"generated" or "empty",text,source_note_ids:[],explicit_duration_minutes:null or integer}; max seven days, local recorded-only summary; external AI processing belongs to a later phase |
| GET /plans/{date} | None | {id,local_date,timezone,version,items:[]} |
| POST /plans/{date}/items | {expected_plan_version,item:PlanItem without id} | 201 {plan_version,item}; validate window/overlap, no inferred events |
| PATCH /plan-items/{id} | {expected_plan_version,changes} | {plan_version,item}; past/completed guarded |
| DELETE /plan-items/{id}?expected_plan_version=N | None | 204; bump version/cancel associated future unsent occurrences atomically |
| POST /plans/{date}/proposals | {expected_plan_version,message:"I have urgent work until 9 PM"} | 201 Proposal or {status:"needs_clarification",action_id,question}; no schedule mutation |
| GET /plan-proposals/{id} | None | Proposal |
| POST /plan-proposals/{id}/decisions | {decision:"approve" or "reject",expected_plan_version} | {proposal_id,status,plan_version,updated_occurrence_count}; stale/infeasible gets 409/422, zero partial updates |

Direct timeline edits are explicit user actions. Assistant-driven/bulk changes always use a proposal; existing reminders linked to items update in the same edit transaction. No public arbitrary SQL/tool execution endpoints.

## Assistant and Telegram

POST /assistant/messages takes {message,action_id:null|uuid}; response is {status:"answer"|"needs_clarification"|"needs_confirmation"|"committed"|"conflict",text,action_id:null|uuid,preview:null|object,result:null|object}. action_id must belong to current user and remain valid. Explicit log requests can commit after validated intent; new/edited reminders and plan changes require previews. For confirmation use POST /assistant/actions/{id}/decisions {decision:"confirm"|"reject"}, returning same envelope. Plan decisions delegate to the identical plan approval service. Retried confirmation cannot double-write. No mandatory streaming or saved chat history.

POST /telegram/link-tokens {} -> 201 {link_url,expires_at}; one-use token expires after ten minutes. GET /telegram/connection -> {connected:boolean,linked_at:null|timestamp}. DELETE /telegram/connection -> 204, disable delivery/delete chat mapping.

POST /telegram/webhook accepts Telegram update shape and validates configured webhook secret, bounded body and update deduplication before processing /start token. Store a minimal operational processed-update key with expiry (no payload); create ownership mapping only via valid one-use token. Forged/expired links fail safely. P0 notifications link back to authenticated app; no unauthenticated complete/snooze callback actions. Bot tokens stay server-side. Worker has no public tick endpoint.

## Examples

Reminder preview request: {"reminders":[{"title":"Soak almonds","recurrence":{"kind":"daily","local_time":"22:00","timezone":"Asia/Kolkata","starts_on":"2026-12-08","ends_on":null},"category":"personal","urgent":false,"habit_id":null,"group_id":null}],"group_title":"Almond routine"}. Response includes the resolved UTC occurrence 2026-12-08T16:30:00Z, quiet-hour conflicts and an action_id; persist only after confirmation.

Planner request: {"expected_plan_version":3,"message":"I have urgent work until 9 PM"}. Resolve local date/start/end through clarification if ambiguous. Response displays fixed items unchanged and proposed flexible moves; if dinner/bedtime leaves no feasible slot, conflicts are explicit and can_approve=false. Approving against changed version 4 returns 409; no partial reschedule.

Provider failure returns 503 with retryable error and no false success; durable pending action remains available. Summary failure never alters journal. Domain changes already committed must be reported from stored result even if response wording generation fails.

## Mandatory semantic search, memory and resource contracts (P0)

Existing endpoints remain. All routes here require JWT; every private lookup scopes owner before ranking and hydration. Queries use POST to avoid personal search text in access-log URLs. Search POSTs are read-only and do not require idempotency keys; mutation POSTs retain the common idempotency rule. No search query history/cache persisted. Search input: query 1–500 chars; top_k default 5/max 10, dates optional local dates (from <= to, maximum 366 days). Query vectors never accepted from or returned to client. A 503 embedding_unavailable is distinct from a successful empty match. 403 indexing_disabled/consent_required is explicit, not an empty list that hides a failed request.

| Endpoint | Request | Response |
|--- | --- | ---|
| POST /journal/search | {query,from:null or date,to:null or date,top_k:5} | 200 {status:"ready" or "partial",items:[{note_id,source_version,local_date,excerpt,similarity}],indexing:{pending_count,failed_count},next_cursor:null}; counts are owned and filtered to range; source-deduplicated semantic top-k has no pagination |
| POST /memories/previews | {content} or {memory_id,expected_version,content} for edit | 201 {action_id,content,expires_at,requires_confirmation:true}; explicit memory preview, no source saved |
| POST /memories | {action_id} | 201 {id,content,active:true,version:1,confirmed_at,indexing_status:"pending"}; confirmation commits memory and job |
| GET /memories | Cursor | {items:[{id,content,active,version,confirmed_at,indexing_status}],next_cursor}; current user's confirmed records only |
| PATCH /memories/{id} | {action_id,expected_version} | 200 memory with bumped version/indexing_status; matching confirmed edit preview required |
| DELETE /memories/{id}?expected_version=N | None | 204; forget source/chunks/jobs and invalidate dependent pending actions |
| POST /memories/purge | {confirm:true} | 200 {deleted_count}; remove all current user's memories/chunks/jobs, disable memory retrieval and bump preference version |
| POST /memories/search | {query,top_k:5} | 200 {items:[{memory_id,source_version,excerpt,similarity}]}; disabled retrieval returns 403; no external generation implied |
| POST /resources/search | {query,top_k:5} | 200 {items:[{id,title,description,url,verified_at,similarity}]}; active verified free curated catalog only; no goal required |
| POST /indexing/retries | {source_type:"note" or "memory",source_id,expected_source_version} | 200 {indexing_status:"pending" or "ready"}; bounded owned current-source retry, never arbitrary job execution |
| POST /journal/reindex | {confirm:true} | 202 {status:"queued",source_count}; explicit consent-enabled historical backfill, unique jobs prevent duplicates |

Use /settings/previews and PATCH /me for enabling/disabling indexing/memory retrieval and consent changes; purge chunks/cancel jobs and invalidate affected actions atomically on indexing disable. Disabling memory retrieval retains inspectable memory records; purge/forget deletes them. Re-enable does not silently index historical notes. WorkNote and memory responses add indexing_status:"disabled"|"pending"|"ready"|"failed" derived from current source version. A successful source write with pending indexing is real save success, not search-ready success. Retry source-version mismatch returns 409; invalid source type 422; other-user ID 404. Local search works without external generation consent but requires indexing disclosure/enablement for private notes and memory enablement for memory use.

Assistant messages can now request journal_search, resource_search or explicit memory_save. Responses use existing answer/clarification/confirmation envelope and add sources:[{type:"note"|"memory"|"resource",id,version,excerpt:null|string,url:null|string}]. Domain-source IDs are returned only to their owner; public URLs from catalog only. Absent evidence returns no-match answer, never invented sources. Plan approval also checks used-memory source versions and consent/preference version.

Health addition: GET /health/ready unauthenticated returns 200 {status:"ready"} or 503 {status:"not_ready"} after bounded DB/pgvector capability checks; generic errors only, rate-limited/cached. Existing /health remains liveness. No public raw database metrics, queue/admin data or worker tick routes. See OBSERVABILITY.md for restricted operational checks and export rules.

Foundation behavior: readiness returns `503 {"status":"not_ready"}` with `Cache-Control: no-store` while the restricted DB capability check is unavailable. The HTTP layer returns the common error envelope for routing, validation and unexpected request errors. Validation messages omit raw input, with `fields: {}`. The server generates `X-Request-ID` on each HTTP response and uses the same UUID in an error envelope. The health payloads and browser CORS preflights use their own protocol responses.

The database/authentication slice implements `GET /me`, `POST /onboarding`, `POST /settings/previews` and `PATCH /me`. New sessions have no implicit profile. An owned settings preview lasts ten minutes and is consumed on successful confirmation. While scheduler reconciliation is unavailable, previews report conflicts for schedule-affecting changes when active reminders or planned items exist, and confirmation fails without a partial write. [Supabase setup](DATABASE_SETUP.md) documents the roles, token configuration and launch sequence.

Deletion consistency: DELETE /me disables dispatch/indexing/retrieval first and returns deletion_pending only after committed intent. Repeated deletion is safe; other normal application operations reject deleting accounts with 403 account_deleting. The server retains a minimal profile tombstone through personal-child purge and Auth cleanup, then Auth FK cascade removes it. Do not report completed cleanup while Auth deletion is still failing. Health/operations diagnostics never expose deletion state for other users. Contract/security/redaction tests are required by CODE_QUALITY.md and CICD.md before release.

## December 27 local candidate contracts

See [acceptance register](evidence/matrix.md) for deviations from the target specification. Paths below are relative to /api/v1. POST reminder-previews also accepts plan_item_id on a one-time reminder matching an owned planned activity, category and start. The confirmation transaction links the occurrence. POST plans/{day}/proposals takes busy_until and expected_plan_version. The decision endpoint takes approve or reject and the expected plan version.

POST memories requires content and confirmed=true after a browser preview. PATCH memories/{id} adds expected_version. POST memories/purge accepts confirmed=true. GET memories and DELETE memories/{id} remain available when retrieval is disabled. POST journal/search, memories/search and resources/search take query and optional top_k up to 10. Results contain source_id, source_version, excerpt, similarity and applicable local_date or catalog fields. An incomplete batch returns 409 and requires an explicit new search.

POST assistant/messages accepts message and optional clarification with explicit external-processing consent. Results select clarification, retrieval, plan, habit, journal, reminder or memory. The browser routes confirmed drafts to the relevant authenticated mutation endpoint. The server never treats generated content as a user decision.
