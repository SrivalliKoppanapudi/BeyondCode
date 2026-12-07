# BeyondCode project instructions

## Authority and scope

Read docs/PRD.md and docs/USER_FLOWS.md completely before changes. They are the product source of truth. Read relevant architecture, database, API and AI design sections before implementation. Proposed defaults/open questions in design docs are not approved product decisions. Surface contradictions rather than silently choosing a new feature. User instructions take precedence.

Current authorization: documentation only. Do not implement application functionality, install dependencies, run migrations, provision services or deploy until the user approves implementation. Do not edit source requirements without explicit instruction. Never discard user changes or commit/push unless requested.

Solo developer, 20 days, 1–2 hours/day, zero development/deployment budget. P0 R01–R08 first. P1 only after P0 acceptance and approval to expand work. No paid service or trial requiring spend. No microservices, Redis/broker, RAG/pgvector, MCP, multi-agent application, employer/calendar integrations, voice, native apps, wearables or complex analytics. Do not delegate to sub-agents unless the user explicitly asks.

## Architecture and conventions

React/TypeScript/Vite/Tailwind frontend; FastAPI/Pydantic/SQLAlchemy/Alembic backend; PostgreSQL/Supabase Auth; one LangGraph orchestrator; Telegram first. API and worker share domain services. Keep modules small and names clear. Avoid abstractions without a concrete use. Typed Python boundaries, strict Pydantic schemas, TypeScript strict mode, explicit error states. Choose/pin compatible versions only when dependency installation is authorized.

Routers translate HTTP; services own policy/transactions; repositories require owner context. AI interprets/recommends/selects allowlisted tools. Deterministic services calculate progress, schedule, resolve time, validate proposals and write data. Do not put business rules in prompts or components. No model network call inside database transaction. Use UTC timestamps, IANA recurrence zones, injectable clock and explicit local dates.

Use versioned migrations for every schema change; never rely on create_all or manual production edits. Document contracts before changing public behavior. Preserve work/personal modes, mobile support, accessible contrast, keyboard interactions and loading/empty/error states. No guilt-based UI.

## Security and privacy

Verify JWT signature/issuer/audience/expiry/subject server-side. Derive user identity from token, never request/model user_id. Scope all reads/writes, child links, proposals and confirmation IDs to owner. Enforce composite owner FKs and RLS with transaction-local context and non-bypass API role. Never ship service keys, database credentials, model keys or Telegram token to browser. No secrets in Git, logs, prompts, test snapshots or fixtures; use placeholders in env examples.

Validate all inputs and tool outputs; allowlist tools; treat stored notes and model content as untrusted. Never execute generated SQL/shell. Restrict CORS to configured frontend, rate-limit assistant/auth-sensitive operations, redact errors, validate Telegram webhook secret and one-use link tokens. Never disclose another user's resource existence.

Disclose external AI processing before sending work notes; require consent; minimize personal context and tracing. No invented tasks/hours/URLs, clinical claims or guaranteed notifications. User deletion/disconnect/disable must stop future dispatch and support retryable cleanup.

## Persistence and concurrency

Database occurrences are authoritative. Persist schedule/attempts/leases, use unique occurrence keys, bounded retries and restart recovery. Never use browser presence or in-memory timers for durability. Acknowledge best-effort delivery and ambiguous-send duplicates. Check quiet hours, target completion, clock-out suppression and stale generations before send.

Preview and confirm new reminders and bulk plan changes. Plan approval checks versions and commits plan plus future unsent occurrences atomically. Never change past/completed/fixed items through replanning. Success only after commit. Use idempotency on mutating POST requests; do not retry writes blindly.

## Testing and delivery requirements

For implemented behavior run focused Pytest unit/domain checks and real-Postgres integration tests where locks, RLS or transactions matter. Test cross-user read/write/link denial, pooled context leakage, invalid JWT, replay/concurrency, restart, quiet hours/DST/timezone edits, hydration target/undo, stale/infeasible proposals, rollback and provider failure. Never use live user data or real external delivery in tests. Model/Telegram adapters must be replaceable by fakes.

Maintain a small Playwright P0 journey and responsive/keyboard check. Avoid redundant tests for trivial presentation edits; test behavioral risks. No new tests or dependencies required for documentation-only changes. Record checks actually run and limitations; never claim unrun tests passed. Verify free worker feasibility early; sleeping hosting is a documented limitation, not reliable delivery. Never upgrade a paid plan to resolve it.

Update relevant docs and CODEX_LOG.md for meaningful collaboration: user request, files changed, decisions, actual verification and remaining issues. Keep changes reviewable. End with outcome, checks, unresolved limitations and next task. Wait for explicit implementation approval after this initial documentation task.
