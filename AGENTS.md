# BeyondCode project instructions

## Authority and scope

Current authorization (2026-12-25): implement PostgreSQL/pgvector storage and migrations, Supabase token verification, owned onboarding/profile/preferences APIs, and PostgreSQL integration validation for the December 27 submission. Deliver directly during the hackathon. Frontend integration, reminder behavior, adaptive planning, AI, deployment, commits and pushes remain outside this authorization.

Current authorization (2026-12-24): complete backend foundation phases 2–5 for the December 27 submission, including FastAPI setup, settings, health, CORS, safe errors and logs, locked test/quality tools, and validation CI. Implement directly during the hackathon without the learning approval pauses below. Database connectivity, authentication, business APIs, AI functionality, deployment, commits and pushes still require separate authorization.

Read docs/PRD.md and docs/USER_FLOWS.md completely before changes. They are the product source of truth. Read relevant architecture, database, API and AI design sections before implementation. Proposed defaults/open questions in design docs are not approved product decisions. Surface contradictions rather than silently choosing a new feature. User instructions take precedence.

Earlier authorization (2026-12-09): frontend scaffolding and interactive UI prototype implementation only, using React, TypeScript, Vite, Tailwind CSS and shadcn/ui. Frontend dependencies, ESLint/Prettier/strict TypeScript, Vitest/React Testing Library and local browser validation are authorized. Use realistic isolated mock data for login/onboarding, Today, assistant, habits/hydration, journal/search, adaptive planner, career growth, personal mode, weekly review and settings. Growth and weekly review are authorized prototype previews; production P1 priority is unchanged. Do not implement backend functionality, real authentication, database connections, LLM integrations or external services. No migrations, provisioning, deployment, paid services or production integration until separately authorized. Do not edit source requirements without explicit instruction. Never discard user changes or commit/push unless requested.

Solo developer, 20 days, 1–2 hours/day, zero development/deployment budget. P0 R01–R08 and R12–R15 first. PostgreSQL + pgvector, semantic journal search, persistent explicit AI memory, embedding generation, user-scoped retrieval and curated resource retrieval are mandatory MVP scope. P1 career goals, weekly review and demo simulation remain approved backlog. No paid service or trial requiring spend. No microservices, Redis/broker, broad crawling/ingestion, MCP, multi-agent application, employer/calendar integrations, voice, native apps, wearables or complex analytics. Do not delegate to sub-agents unless the user explicitly asks.

## Architecture and conventions

React/TypeScript/Vite/Tailwind frontend; FastAPI/Pydantic/SQLAlchemy/Alembic backend; mandatory PostgreSQL + pgvector/Supabase Auth; one LangGraph orchestrator; Telegram first. API and worker share domain services. Keep modules small and names clear. Avoid abstractions without a concrete use. Typed Python boundaries, strict Pydantic schemas, TypeScript strict mode, explicit error states. Choose/pin compatible versions only when dependency installation is authorized.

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

Use incremental test-driven development: choose one small acceptance behavior, write a failing meaningful test, implement the minimum, refactor, then run focused checks before starting the next slice. Every feature includes corresponding tests in the same change, including error and permission paths; every bug fix includes a regression test. Follow docs/TESTING_STRATEGY.md: Pytest/HTTPX backend, Vitest/React Testing Library frontend, Playwright journeys, mocked LLM and RAG evaluations, and real PostgreSQL+pgvector integration checks. Enforce at least 80% line and branch coverage separately for backend and frontend application code in GitHub Actions. Never inflate coverage with mirrored assertions or exclude business rules to pass. Combined coverage percentages are insufficient; enforce each metric independently per CODE_QUALITY.md.

Test cross-user read/write/link/retrieval denial, pooled context leakage, invalid JWT, replay/concurrency, restart, quiet hours/DST/timezone edits, hydration target/undo, stale/infeasible proposals, rollback, vector invalidation/deletion and provider failure. Never use live user data or real external delivery in tests. Model/embedding/Telegram/telemetry adapters must be replaceable by fakes; use real pinned embeddings for the small offline retrieval evaluation.

Maintain a small Playwright P0 journey and responsive/keyboard check. Follow docs/UI_DESIGN.md for Figma and UI implementation; test user behavior and interaction states rather than implementation details. No application tests or dependencies required for documentation-only changes. Record checks actually run and limitations; never claim unrun tests passed. Verify free worker and embedding feasibility early; sleeping hosting is a documented limitation, not reliable delivery. Never upgrade a paid plan to resolve it.

## Retrieval, observability and documentation

Follow DATABASE_DESIGN.md and ERD.md together. Owner filter and RLS must apply before top-k retrieval and at source hydration; never retrieve globally then filter private results. Validate model/revision/dimension, source version and consent. Revoke/edit/delete immediately excludes old vectors; derived data is personal data. Memory cannot override current preferences, act as user approval or silently change schedules. Only approved curated catalog URLs may be returned.

Instrument each feature per docs/OBSERVABILITY.md with redacted structured events, latency/outcomes and failure signals. LangSmith/Sentry export must be quota-bounded and allowlisted; no prompt, journal, memory, vector, token, cookie or user/chat identifiers leave through telemetry. Disable unsafe/exhausted export, retain local redacted signals; observability outages must not break user operations. Test redaction before enabling any exporter.

Before finishing a slice reconcile PRD, flows, architecture, schema, ERD, API, AI workflow, testing, observability, UI, DIAGRAMS.md, CICD.md and CODE_QUALITY.md as applicable. Validate Markdown table column counts and separators, links and fenced blocks; do not rely only on whitespace checks. Add requirement IDs to tests and record telemetry/test evidence in CODEX_LOG.md. Document migrations, retention and free-tier limitations. Requirement removal, lowered coverage or spending requires explicit user decision. Frontend prototype authorization does not authorize production integrations or backend implementation.

## Required engineering and CI gates

Follow docs/CODE_QUALITY.md and docs/CICD.md. Use Ruff lint/format, strict mypy, ESLint, Prettier and TypeScript strict/noEmit; narrow typing suppressions need rationale and tests, never blanket any/ignore settings. Use Bandit, redacted Gitleaks CLI, pip-audit and npm audit; review dependency/lockfile changes and Dependabot PRs. Configure quick pinned pre-commit hooks only after dependency/tooling authorization. SonarQube Cloud and CodeQL are optional only if free eligibility/privacy is verified; no paid subscription or extra server.

All applicable required lint, format, type, security, test, separate coverage, RAG evaluation and build checks must pass on the exact change/release SHA before merge/release. CI not configured, cancelled, unavailable or unexpectedly skipped is not passing. Do not bypass a failed gate, silently suppress a finding, force an audit fix or deploy from an untrusted PR artifact. Use one stable aggregate required status, least-privilege Actions permissions and no production secrets in validation. Solo self-review is sufficient; no second-person approval requirement. No commits/pushes/PRs/deployments without task authorization.

Use parameterized SQL/ORM, validated tool inputs, safe text rendering and no arbitrary model-driven shell/URL execution. Each feature emits allowlisted structured logs with request correlation, outcome code and duration; never raw personal content or secrets. Test redaction and exporter failure independently of domain transactions. Validate pgvector/source version/user isolation with real PostgreSQL, not a superuser-only test or SQLite substitute. Preserve deletion retry tombstone until Auth cleanup and never roll back deployed databases automatically. Free hosting, security-scanner network/CI allowances and backup/restore limitations must be disclosed rather than worked around with paid services.

Update relevant docs and CODEX_LOG.md for meaningful collaboration: user request, files changed, decisions, actual verification and remaining issues. Keep changes reviewable. End with outcome, checks, unresolved limitations and next task. Wait for separate approval before expanding beyond the currently authorized scope.


## Learning and implementation approach
BeyondCode is both a production-oriented application and a hands-on learning project.

For frontend engineering and CI work, explain the proposed structure, execution flow, dependencies, trade-offs and quality gates before implementation. Afterwards explain the changed configuration and how to run, inspect and debug it, distinguishing locally verified results from GitHub-only checks. Provide practical Git and pull request guidance when relevant. Preserve the existing incremental testing and security requirements.

During backend and AI implementation:

- Implement only one small feature at a time.
- Before coding, explain the concepts, architecture, request flow and implementation approach.
- Explain why each dependency, design pattern and abstraction is necessary.
- After implementation, explain the files, important functions and execution flow with practical examples.
- Explain alternative approaches and their trade-offs.
- Write and explain meaningful tests alongside implementation.
- Explain agent state, nodes, edges, tools, memory, retrieval and tracing wherever applicable.
- Provide a small independent coding exercise to verify my understanding.
- Do not move to the next feature until I approve the current implementation.

Preserve all existing project requirements, security standards and testing policies.
