# BeyondCode — Product Requirements Document
Version 1.0 | Hackathon MVP | Working product name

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
|---|---|---|---|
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

## Scope boundaries
P0 is the release gate. P1 is implemented only after P0 is stable, except a minimal demo mode is desirable for judging. Defer GitHub/Jira/calendar integrations, Web Push if Telegram works, full RAG/pgvector, MCP, voice, native apps, wearables, multi-agent architecture and complex analytics. These remain product roadmap items, not abandoned goals.

## UX
Professional work mode: compact dashboard, neutral slate/blue palette, clear tasks and journal. Personal mode: warm neutral/teal palette, optional activities, reduced work emphasis. Shared navigation: Today, Assistant, Routines, Journal, Growth (if implemented), Settings. Accessible contrast, keyboard controls, responsive layout, loading/error/empty states. No guilt-based streaks.

## Data and safety
Store user profile, preferences, reminders, reminder occurrences, habit logs, work notes, plan items, plan revisions, notification attempts, optional goals and resource links. All records user-scoped. Store timestamps in UTC and recurrence timezone separately. User can edit/delete data and disable reminders. Do not send confidential work notes to external providers without clear disclosure; avoid secrets and client identifiers. Validate AI outputs; do not expose tokens in frontend or logs. Minimize tracing of personal content.

## Technical direction
React/TypeScript/Vite/Tailwind; FastAPI/Pydantic/SQLAlchemy/Alembic; PostgreSQL and Supabase Auth; one LangGraph orchestrator with validated domain tools; Groq initially subject to quota; persistent reminder worker and Telegram delivery; Pytest and Playwright; optional LangSmith with redaction. Scheduler must run independently of browser and survive restarts. Use database-backed due occurrences, unique occurrence keys and bounded retries; delivery is best effort, not exactly-once. Hosting remains unresolved; test a free always-running or scheduled execution option before committing. If only sleeping hosting is available, disclose reminder limitations and demonstrate locally plus deployed interactive flows.

## Success criteria
End-to-end: sign in, create reminder by chat, log habit, log work, propose/approve revised plan, generate factual summary, switch to personal mode. Verify isolation, persistence, duplicate handling, quiet hours and failure states. Demonstrate in 90 seconds using isolated sample data. Record Codex contributions and test results. Post-launch pilot measures opt-in reminder usefulness and voluntary repeat usage, not medical outcomes.

## Delivery plan (existing phases)
- Days 1–3: docs, repo, auth, schema, Today skeleton (3–6h).
- Days 4–8: routines, persistent reminder worker, Telegram, progress logic (5–10h).
- Days 9–13: assistant tools, journal, adaptive planner (5–10h).
- Days 14–17: personal mode, optional career resource and review (4–8h).
- Days 18–20: tests, deployment, demo and submission (3–6h).

## Open decisions
Free backend/worker hosting, provider quotas, hackathon submission requirements and name availability not verified. Proposed defaults: Telegram first, curated resource links before RAG, structured preferences before vector memory. User may approve or revise these scope decisions.
