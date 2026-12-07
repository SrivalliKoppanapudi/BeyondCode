# BeyondCode Architecture

Status: proposed implementation baseline, 2026-12-07. PRD.md and USER_FLOWS.md remain authoritative. No application implementation authorized yet.

## Repository and release scope

Initial repository contains Git metadata and two untracked source documents only. No code, dependencies, tests, deployment configuration or existing AGENTS.md. Both source documents were read completely and remain unchanged.

R01–R08 are the release gate. Weekly journal summaries are P0 even though cross-domain weekly review is P1. Career goals/resources, weekly review and simulated demo time remain P1. An isolated manually prepared sample account can demonstrate P0 without a simulation engine.

## Requirements review

| Gap or tension | Risk | Proposed resolution / decision |
|---|---|---|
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

One repository, one Python backend codebase, one PostgreSQL database and one React frontend. API and reminder worker are two entry points sharing domain services; they are not separate microservices. No Redis, broker, vector store or orchestration server.

Browser React/TypeScript/Vite/Tailwind -> authenticated HTTPS FastAPI -> services -> SQLAlchemy -> PostgreSQL. Supabase Auth owns login. LangGraph calls domain tools; model adapter initially targets Groq subject to quota. Worker uses the same reminder services and a Telegram adapter.

Proposed layout: frontend/src/{app,features,components,lib}; backend/app/{api,core,db,modules,ai,integrations}; modules/{profiles,habits,journal,planning,reminders}; backend/app/worker.py; backend/migrations; backend/tests/{unit,integration}; e2e. Create only when implementation is approved.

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

After approval: validate free deployment feasibility; build Auth/schema/owner isolation/onboarding/Today; add routines/habits/durable Telegram worker; add journal and bounded AI tools; add atomic adaptive approval; add personal mode/accessibility; run P0 journey. Only then consider P1 and demo simulation.

Use Pytest domain tests and real-Postgres integration tests for RLS, locks and transactions; small Playwright P0 journey; mocked external calls in CI. Cover cross-user reads/writes/links, JWT rejection, pooled context reset, concurrent claims/approval, post-send crash, DST/quiet hours/timezone edits, hydration undo, AI failure and unsupported summary facts. No installation or application tests performed during this documentation task.
