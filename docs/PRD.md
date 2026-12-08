# BeyondCode — Product Requirements Document
Version 1.1 | Hackathon MVP | Working product name | Requirements finalized 2026-12-07

## Vision
Build your career. Live your life. A proactive AI companion for software professionals that coordinates work, wellness, career goals and personal routines. Its flagship capability is adaptive daily planning, with user-approved changes and protected personal time.

## Constraints and goals
Solo developer; 20 days; 1–2 hours/day (20–40 hours); zero budget; Codex-first implementation; responsive web app with hybrid professional/calm design. Deliver a deployed, demonstrable vertical slice. No claim of clinical benefit or guaranteed notification delivery. Free hosting and provider quotas must be validated early.

## Personas
- Busy developer: forgets breaks and struggles to reconstruct work logs.
- Career switcher: needs manageable learning activities around work.
- Routine-oriented professional: wants recurring and linked personal reminders.

## Requirements and acceptance criteria
| ID | Priority | Requirement | Acceptance criteria |
|--- | --- | --- | ---|
| R01 | P0 | Authentication and onboarding | User signs in, sets timezone, working hours, bedtime, interests and optional habits; can edit preferences; cannot access another user's records. |
| R02 | P0 | Today dashboard | Shows today's schedule, habit progress, work notes and next reminder from persisted data; usable on mobile and desktop. |
| R03 | P0 | Conversational assistant | Validated tool calls create reminders, log water/habits/work and request plan changes; ambiguous requests ask clarification; success only after database commit. |
| R04 | P0 | Reminders | One-off and daily recurring reminders persist across restart; snooze, complete and cancel work; quiet hours respected; delivery attempts recorded. Telegram first, Web Push optional. |
| R05 | P0 | Wellness and habits | User-defined hydration target and serving size; log/undo consumption; remaining progress calculated deterministically; stop reminders when target reached; no forced catch-up or medical advice. Generic daily habits support linked morning/evening reminders. |
| R06 | P0 | Work journal | Add/edit/delete notes; generate daily or weekly factual summary; copy output; hours only if explicitly logged; no employer integration required. |
| R07 | P0 | Adaptive planner | User reports schedule change; system proposes a conflict-free revision respecting fixed events and bedtime; displays before/after and reasons; approve or reject; approval updates future reminders atomically. If infeasible, explain conflict. |
| R08 | P0 | Personal mode | Manual clock-out switches interface and suppresses optional work alerts; suggests one optional activity from preferences; user may resume work mode. |
| R09 | P1 | Career growth | Store one active goal, milestones and progress; suggest one relevant free resource from curated verified links; preserve existing plan. |
| R10 | P1 | Weekly review | Display simple habit totals and work journal summaries without judgmental scores. |
| R11 | P1 | Demo mode | Isolated seeded account or sandbox; simulated time advances through reminders and replanning without sending real notifications. |
| R12 | P0 | PostgreSQL + pgvector retrieval | Mandatory pgvector migration; generate versioned embeddings; semantic journal search returns only current user's active notes with sources; edit/delete invalidates stale vectors. |
| R13 | P0 | Persistent AI memory | Explicitly approved memories persist across restarts; user can inspect, edit, forget and disable retrieval; embeddings and owner-filtered retrieval never override current preferences or authorize actions. No automatic confidential-note memorization. |
| R14 | P0 | Resource retrieval | Retrieve relevant free resources from a small curated verified catalog using embeddings; return stored source URLs or say no match. Retrieval is mandatory independently of P1 goals/milestones; no open-web crawling. |
| R15 | P0 | Quality and observability | Every feature includes corresponding tests, using TDD; at least 80% meaningful backend/frontend line and branch coverage; mocked AI/RAG evaluations and real PostgreSQL+pgvector integration tests in GitHub Actions. Redacted LangSmith/Sentry integrations, structured logs, health/uptime/database/worker monitoring, latency and token usage within free-tier limits. |

## Scope boundaries
P0 R01–R08 and R12–R15 is the release gate. Existing P0 functionality remains required. P1 is implemented only after P0 is stable, except a minimal demo mode is desirable for judging. PostgreSQL + pgvector, bounded RAG, semantic journal search, persistent memory, embeddings and resource retrieval are mandatory MVP scope, superseding version 1.0 deferral. Defer GitHub/Jira/calendar integrations, Web Push if Telegram works, broad document ingestion/crawling, MCP, voice, native apps, wearables, multi-agent architecture and complex analytics. These remain product roadmap items, not abandoned goals.

## UX
Professional work mode: compact dashboard, neutral slate/blue palette, clear tasks and journal. Personal mode: warm neutral/teal palette, optional activities, reduced work emphasis. Shared navigation: Today, Assistant, Routines, Journal, Growth (if implemented), Settings. Accessible contrast, keyboard controls, responsive layout, loading/error/empty states. No guilt-based streaks.

## Data and safety
Store user profile, preferences, reminders, reminder occurrences, habit logs, work notes, plan items, plan revisions, notification attempts, confirmed memories, embedding chunks/jobs, optional goals and curated resource links. All personal records and derived embeddings are user-scoped; the curated public resource catalog is explicitly non-personal and read-only to users. Store timestamps in UTC and recurrence timezone separately. User can edit/delete data and disable reminders, indexing and memory retrieval. Do not send confidential work notes to external providers without clear disclosure; avoid secrets and client identifiers. Separate local indexing/memory consent from external generation consent. Edit/delete/revocation excludes stale vectors immediately; forget/purge and account deletion remove derived data. Validate AI outputs; do not expose tokens in frontend or logs. Telemetry exports no prompts, notes, memory text or embeddings.

## Technical direction
React/TypeScript/Vite/Tailwind; FastAPI/Pydantic/SQLAlchemy/Alembic; mandatory PostgreSQL + pgvector and Supabase Auth; one LangGraph orchestrator with validated domain/retrieval tools; Groq generation subject to quota; local CPU embedding model subject to hosting feasibility; persistent reminder/embedding worker and Telegram delivery. Pytest/HTTPX, Vitest/React Testing Library, Playwright, mocked LLM and RAG evaluations, GitHub Actions; redacted LangSmith and Sentry integrations with free-tier-only export controls. Scheduler must run independently of browser and survive restarts. Use database-backed due occurrences, unique occurrence keys and bounded retries; delivery is best effort, not exactly-once. Hosting remains unresolved; test a free always-running or scheduled execution option before committing. If only sleeping hosting is available, disclose reminder limitations and demonstrate locally plus deployed interactive flows. Local demonstration does not satisfy unresolved cloud execution requirements.

## Success criteria
End-to-end: sign in, create reminder by chat, log habit, log work, semantically find an owned journal note, confirm/retrieve/forget a persistent memory, retrieve a verified free resource, propose/approve revised plan, generate factual summary, switch to personal mode. Verify isolation including retrieval, restart persistence, vector invalidation, duplicate handling, quiet hours and failure states. Required tests, RAG evaluations, coverage and redaction/health checks pass before release. Demonstrate the flagship flow in 90 seconds using isolated sample data; use focused additional evidence for remaining acceptance checks. Record Codex contributions and actual test results. Post-launch pilot measures opt-in reminder usefulness and voluntary repeat usage, not medical outcomes.

## Delivery plan (20-day deadline retained)
Use one test-first vertical slice at a time; tests and telemetry are included in every phase, never deferred to the final days. Detailed risks and checkpoints: ARCHITECTURE.md.

- Days 1–3 (3–6h): updated docs; after implementation approval, prove free PostgreSQL/pgvector, embedding runtime, API/worker feasibility; Auth, CI/test skeleton and redacted health/logging.
- Days 4–6 (3–6h): migrations, user isolation, onboarding/Today, journal CRUD plus versioned embedding job foundation.
- Days 7–9 (3–6h): routines/habits, restart-safe reminder worker, Telegram and deterministic progress.
- Days 10–12 (3–6h): semantic journal search, explicit memory CRUD/retrieval, curated resource retrieval and RAG evaluations.
- Days 13–15 (3–6h): bounded assistant tools, factual summaries, adaptive proposal/atomic approval.
- Days 16–17 (2–4h): personal mode, responsive/accessibility states, complete LangSmith/Sentry and operational checks.
- Days 18–20 (3–6h): regression/coverage gates, deployment limitation disclosure, demo and submission; fix defects. P1 remains approved backlog, only if time remains after P0.

Total remains 20–40h. Expanded mandatory scope is high risk even at 40h and unlikely at 20h; this plan is a target, not a feasibility guarantee. Do not silently remove requirements or lower test gates to fit; report a missed checkpoint and seek an explicit scope/time decision.

## Engineering standards (2026-12-08)
DIAGRAMS.md captures the nine required workflow/system views; ERD.md records static schema/isolation validation. CICD.md and CODE_QUALITY.md define solo branches/PRs, required free lint/format/type/test/security/build checks, incremental TDD, separate backend/frontend >=80% line and branch gates, least-privilege secrets and authorized deployment/rollback. These implement existing R15 without adding new product features or extending the deadline. Optional SonarQube Cloud/CodeQL must remain zero-cost and must not displace mandatory work. No workflow, dependencies or application code is implemented by these documents.

## Open decisions
Free backend/worker/embedding hosting, provider and telemetry quotas, hackathon submission requirements and name availability are unverified for the actual accounts. Telegram first; bounded retrieval over curated resources, explicit memories and journal notes; structured preferences remain authoritative over memory. PostgreSQL + pgvector and R12–R15 are finalized requirements, not open scope decisions. Prior unresolved routine/time-policy questions remain in ARCHITECTURE.md. External telemetry must be disabled at quota/privacy failure while local redacted signals continue; no paid fallback.
