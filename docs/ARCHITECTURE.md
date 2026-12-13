# BeyondCode Architecture

Status: engineering consistency review updated 2026-12-08. PRD v1.1 and USER_FLOWS.md remain authoritative. R12–R15 are finalized requirements; implementation choices below remain proposed. A frontend-only mock prototype was authorized 2026-12-09; see [FRONTEND_PROTOTYPE.md](FRONTEND_PROTOTYPE.md). Backend and production integrations remain unauthorized. Earlier implementation-status statements below describe the design review at that time.

## Repository and release scope

At the initial review the repository contained Git metadata and two untracked source documents only, with no code, dependencies, tests, deployment configuration or AGENTS.md. Both source documents were read completely. They are now updated under explicit user authorization for finalized R12–R15 requirements; prior functionality is preserved.

R01–R08 and R12–R15 are the release gate. Weekly journal summaries remain P0; cross-domain weekly review is P1. Resource retrieval is now P0 independently of P1 career goals/milestones. P1 weekly review and simulated demo time remain preserved backlog. An isolated manually prepared sample account can demonstrate P0 without a simulation engine.

## Requirements review

| Gap or tension | Risk | Proposed resolution / decision |
|--- | --- | ---|
| F02 uses wake time, absent from R01 | Cannot resolve after waking | Optional wake time in preferences; otherwise ask for explicit time. Confirm UX. |
| Almond example assumes recurrence from ambiguous wording | Unwanted recurring alerts | Ask one-off versus daily unless explicit; preview both actions before saving. |
| Linked reminders lack dependency semantics | Overbuilt workflow engine | Proposed P0 link: shared routine group, two configured daily times; no event dependency engine. Confirm. |
| Fixed commitments and durations lack entry flow | Planner has no reliable constraints | Minimal Today timeline item form: title, start/end, fixed/flexible. No calendar integration. |
| Quiet hours, urgency, work suppression lack precedence | Inconsistent delivery | Disabled/completed/cancelled wins; suppress optional work alerts in personal mode; defer remaining alerts during quiet hours; skip expired alerts. Urgency bypasses work suppression only. Confirm. |
| F03 dismiss differs from complete/cancel | Lifecycle ambiguity | Dismiss skips one occurrence; complete records completion; cancel disables definition and future occurrences. |
| Demo calls work summary a timesheet | Invented hours | Factual summary; hours only from explicit duration logs. No billing/export feature. |
| Bedtime may conflict with 10 PM example | Unexpected late alert | Preview conflict and request another time or preference edit. |
| Expiry not specified | Alert flood after outage | Proposed daily expiry at next local-day boundary; one-off after 24 hours. Confirm. |
| Timezone edit and habit rollover unclear | Duplicate prompts/history changes | Regenerate future only; historical logs retain recorded local date and timezone. |
| Quiet-hour default unspecified | Hidden suppression | Suggest bedtime-to-wake only when both supplied; otherwise ask or leave disabled with clear preview. Confirm. |
| Hydration cadence unspecified | Invented health advice | User-configured daily times, target and serving size; no medical default. |
| Account deletion crosses app/Auth | Partial deletion | Disable delivery first; idempotent app purge then Auth deletion, with retry. |
| All P0 in 20–40 hours | Schedule overrun | Complete one vertical slice; no P1 until isolation, durable delivery and atomic approval checks pass. |

These are proposed defaults, not additions silently treated as approved requirements. Other open decisions: DST policy below, actual free hosting/quotas, hackathon submission rules and name availability.

## Modular monolith

One repository, one Python backend codebase, one PostgreSQL database with mandatory pgvector, and one React frontend. API and worker are two entry points sharing domain services; they are not separate microservices. Worker handles reminder dispatch and durable embedding jobs in bounded separate loops so embedding work cannot starve reminders. No Redis, broker, separate vector database or orchestration server.

Browser React/TypeScript/Vite/Tailwind -> authenticated HTTPS FastAPI -> services -> SQLAlchemy -> PostgreSQL. Supabase Auth owns login. LangGraph calls domain tools; model adapter initially targets Groq subject to quota. Worker uses the same reminder services and a Telegram adapter.

Proposed layout: frontend/src/{app,features,components,lib}; backend/app/{api,core,db,modules,ai,integrations}; modules/{profiles,habits,journal,planning,reminders,retrieval,memory,resources}; backend/app/worker.py; backend/migrations; backend/tests/{unit,integration,evals}; e2e. Retrieval owns embedding/chunk/ranking code reused by journal, memory and resources. Observability is shared core infrastructure, not a service. Create only when implementation is approved.

Routers own transport/auth validation; domain services enforce policy and own transactions; repositories require owner context. A module needs schemas, service and repository only when useful. Cross-domain approval uses one SQLAlchemy session/transaction. AI never writes SQL. Inject a clock into time-sensitive services.

## Authentication and ownership

Supabase manages credentials and refresh. API verifies JWT signature, issuer, audience, expiry and subject against provider keys. Derive user_id from verified subject, never client input or model output. No browser direct application-table access.

Every personal table carries user_id. All queries/mutations scope by owner and composite foreign keys prevent cross-owner links. Enable RLS as defense in depth. Proposed API database role is non-owner and non-BYPASSRLS, with transaction-local authenticated user context; policies compare user_id to that context, denying missing context. Migrations use a separate privileged role. Worker uses a separate server-only restricted role to claim due records across users and rechecks owner links. Do not use a general service-role key for API database access. Validate custom-role connection and pooling early; do not silently remove isolation if unavailable.

## Durable scheduling and time

Database occurrences are the durable schedule and queue. No in-memory timer is authoritative. Materialize a rolling seven-day horizon, refill daily/on restart and create one-offs immediately. Unique generation/local-slot keys prevent duplicate rows. Scan overdue rows after restart and skip expired ones instead of flooding catch-up alerts.

Store UTC instants plus IANA recurrence timezone. Proposed DST rule: nonexistent times shift forward by the gap; repeated times fire once at the earlier offset. Show resolved time in preview and test it. Quiet hours may cross midnight. Calculations and validation are deterministic.

Worker claims bounded batches with SELECT FOR UPDATE SKIP LOCKED, persists a lease, then releases transaction before network I/O. Recheck generation, completion, target progress, mode and quiet hours before send. Reclaim expired leases; retry transient failures with bounded backoff. Telegram acceptance does not mean read; ambiguous provider failures can duplicate delivery. No exactly-once or guaranteed on-time claim. Cancellation cannot recall an in-flight message; final checks minimize that race.

## Adaptive Life Orchestration

AI interprets change requests and recommends moves/reasons. A deterministic bounded first-fit service places flexible items in free slots, respecting durations, allowed windows, fixed commitments and bedtime. No optimization dependency. Completed/past items stay unchanged. Never silently delete an activity; unplaced items become explicit unresolved conflicts requiring user choice.

Persist before/after proposals with base plan and preference versions and expiry. Approval locks relevant plan/definitions, checks versions, revalidates current completion/log state, then updates plan items and future unsent occurrences in one transaction. Rejection leaves live state unchanged. Provider calls happen outside transactions; approval works without another model call.

## Free deployment and unresolved limits

Target free static frontend hosting, Supabase Auth/Postgres and a free Python runtime only after actual account eligibility/quotas are verified. No selected host is asserted to satisfy continuous execution.

Render documents free web-service idle spin-down after 15 minutes; this cannot establish an always-running reminder worker. Source reviewed 2026-12-07: https://render.com/docs/free . Persistent rows survive sleep; execution does not. Do not depend on artificial keep-alive traffic.

Validate worker or sanctioned cron availability, minimum interval, cold starts, timeouts, outbound Telegram, database pooling/limits, Auth email limits and model free quotas early. Scheduled execution can use the same bounded worker entry point, but adds scheduler latency. If no free execution option works, disclose deployed reminders delayed/unavailable while asleep and demonstrate delivery locally alongside deployed interactive flows. That remains an unresolved cloud P0 limitation, not full R04 acceptance. Supabase inactivity/quotas and Groq availability remain unverified for this account. No paid fallback.

Supabase RLS reference: https://supabase.com/docs/guides/database/postgres/row-level-security . Validate library APIs against pinned versions during implementation.

## Implementation order and verification

Follow the revised 20-day plan in PRD.md: days 1–3 feasibility/Auth/CI/telemetry; 4–6 schema/isolation/Today/journal/embedding jobs; 7–9 routines/habits/worker/Telegram; 10–12 semantic search/memory/resources/evaluations; 13–15 assistant/summary/adaptive approval; 16–17 personal mode/UI/operational checks; 18–20 deployment/regression/demo. Each phase includes failing test -> minimum implementation -> refactor -> checks and redacted telemetry. Every feature needs corresponding tests. No application implementation until approval.

Use TESTING_STRATEGY.md for Pytest/HTTPX, Vitest/React Testing Library, Playwright, mocked LLM tests, RAG evaluations and GitHub Actions. Real PostgreSQL+pgvector tests verify RLS, vectors, locks and transactions. At least 80% meaningful line and branch coverage for each backend/frontend application suite is a release gate. No installation or application tests performed during this documentation task.

## Mandatory bounded retrieval and persistent memory

PostgreSQL + pgvector is the only vector store. Enable extension through Alembic; store vector(384) chunks beside versioned source FKs. Proposed embedding model: pinned sentence-transformers/all-MiniLM-L6-v2, normalized 384-dimensional output, local CPU inference with tokenizer-aware chunks up to 200 tokens and 20-token overlap. Model card: https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 . Model choice is an implementation default; benchmark relevance, memory and cold-start time before commitment. English-first embedding quality is a risk, not a language-support promise. Groq generation does not establish embedding availability; no assumed free embeddings API.

Write note/memory/resource source and pending embedding job in one transaction. Generate outside transactions; publish chunks atomically only if source version still matches. Deleted/edited/revoked sources are excluded immediately, even if jobs retry. Exact cosine search over owner-filtered active rows is sufficient for MVP and avoids approximate-index recall issues. pgvector is mandatory even without an HNSW index; introduce ANN only after measured need and isolation/recall tests. Extension reference: https://supabase.com/docs/guides/database/extensions/pgvector .

Private journal and memory retrieval always filters current owner, consent, model revision and source version before ranking; recheck owner/source at hydration. Resource catalog is a separate non-personal read-only dataset maintained by the developer, not an unrestricted shared private index. Queries are user-authenticated; memory/journal never enter another user's retrieval. Curated public resources can be shared explicitly without exposing query history. No web ingestion, uploads, broad RAG platform or separate vector service.

Persistent memory means explicit confirmed statements users can inspect/edit/forget, not all chat history or automatic personality inference. Structured preferences and current instructions take precedence; memory is context, never authority to act. Settings can disable retrieval and purge derived data. Search can return matches without generation; RAG answers use bounded sources and citations and abstain with no match. Daily/weekly summaries still read the complete selected date range, not an incomplete semantic top-k.

## Observability and expanded feasibility risks

OBSERVABILITY.md specifies structured logs, LangSmith graph/model traces, Sentry errors, uptime/readiness probes, database/worker checks and latency/token counters. Integrations are required deliverables; external export is disabled on privacy failure, unavailable free quota or missing credentials. Local redacted signals continue. No self-hosted monitoring stack. UI_DESIGN.md guides Figma and implementation. ERD.md is the schema companion, not an independent schema authority.

| Risk or contradiction | Decision / checkpoint |
|--- | ---|
| Earlier docs excluded pgvector/RAG and career resources from P0 | Superseded explicitly by R12–R14; only goals/milestones remain P1. Existing P0 preserved. |
| More P0, TDD and telemetry with unchanged hours | Target upper 40h; high risk even there, unlikely at 20h. Day 3 feasibility, day 9 durable-delivery and day 15 approval/RAG checkpoints. If missed, report incomplete acceptance and request scope/time decision; never silently drop requirements. |
| CPU model plus API/worker may exceed free RAM/cold-start limits | Benchmark pinned lightweight model/runtime, bounded batches and one model instance per execution role. No GPU/paid inference assumption. Local-only embeddings would leave deployed R12 incomplete. |
| Embeddings and snapshots increase free DB usage | Exact search, small catalog, bounded chunks and retention; monitor table/index sizes and queue age. Vectors are personal data too. |
| Free telemetry quotas or commercial-use eligibility may change | Verify actual LangSmith/Sentry/uptime/Actions terms and hard limits before enabling; no auto-upgrade. Report gaps rather than assume unlimited service. |
| Memory/tracing expands confidentiality exposure | Explicit consent, metadata-only export, deletion propagation, source provenance and redaction tests; no confidential content exported through telemetry. |
| Free sleeping backend/cron cannot guarantee notification timing | Prior unresolved hosting limitation remains; uptime probes must not be a keep-alive workaround. |

No P1 functionality is removed by this plan; time previously earmarked for optional work is reassigned to new mandatory P0. Coverage percentage alone does not establish quality; critical acceptance/security scenarios must pass regardless of coverage.

## Engineering standards and consistency audit — 2026-12-08

DIAGRAMS.md provides nine system/application/agent/RAG/auth/reminder/planning/CI/deployment views. CICD.md defines trusted GitHub Actions validation/release, solo self-review, secrets and rollback. CODE_QUALITY.md defines Ruff/mypy/Pytest/pytest-cov, ESLint/Prettier/TypeScript/Vitest/RTL/Playwright, security scans and pre-commit. SonarQube Cloud/CodeQL are optional only with verified zero-cost eligibility. No separate quality server or deployment infrastructure is introduced.

Keep the existing day allocations: minimal CI/tooling in days 1–3, feature tests/scans/types/structured telemetry in every slice, trusted deployment/recovery checks in days 18–20. No implementation or dependency installation occurs now. Coverage requires independent >=80% line and branch measures per backend/frontend, not a single combined coverage number. Required validation failures or unavailable scans block release. Deployment is a later authorized action on an exact validated SHA, never a PR side effect.

| Inconsistency found | Resolution / status |
|---|---|
| Table separator rows contained “or” instead of column pipes | Repair malformed separators and check table column counts across docs; previous whitespace/link checks did not catch this. |
| ERD permits Auth user without profile but schema prose claimed unconditional 1:1 | Align prose to zero-or-one until onboarding; each profile has one Auth identity. |
| Generic ownership wording implied profiles.user_id | Identity row uses profiles.id; all personal child tables carry user_id; public catalog/operational rows are explicit exceptions. |
| Plan source-version evidence was required but storage unspecified | Add explicit plan_revisions.context_refs to database/ERD; actions reuse base_versions. |
| Account purge could delete profile before retrying Auth deletion | Keep deleting profile tombstone through child purge/Auth cleanup; deny normal operations while deleting. |
| Five notification attempts had only three specified waits | Specify four proposed waits 30s/2m/10m/30m for five total attempts; policy still bounded by expiry. |
| Approval prose could imply every daily move rewrites recurrence | Today's occurrence-only moves update occurrence version/due_at; definition generation changes only for explicit recurrence edits. |
| Test CI section had no release trust/rollback design | Separate credential-free validation from explicitly authorized trusted deployment in CICD.md. |
| Some tooling/security eligibility assumed by generic “free” language | Use mandatory free CLIs; verify platform entitlement; optional hosted analysis is not required. |

Unresolved release blockers: actual free API/worker/encoder hosting; Supabase pgvector/custom role/pooling and database capacity; reliable restart-independent worker execution; Groq/Auth/telemetry quotas; repository visibility/Actions allowance/branch and environment gate availability; free backup storage and tested restore approach. No deployed R04/R12 acceptance is claimed until execution is demonstrated. API readiness alone cannot validate worker delivery or embedding quality. If no eligible hard zero-spend telemetry boundary exists, export stays off and that monitoring gap remains disclosed.

Open product/implementation decisions remain: sign-in method; wake/linked-routine semantics; quiet-hour/urgency defaults; expiry/DST policy; pinned runtime/library/encoder revisions; relevance calibration; actual hackathon submission date/start-day anchor and rules/name availability. The duration remains 20 days, not an invented calendar deadline. These decisions are recorded, not silently finalized by diagrams. Expanded P0 remains high risk within 20–40h; missing gates require an explicit scope/time decision, not paid fallback, requirement removal or CI bypass.
