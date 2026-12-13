# BeyondCode: a beginner's project guide

Status: learning guide to the documented design, prepared 2026-12-08. BeyondCode currently has documentation, not an implemented application, installed dependencies, measured coverage, configured continuous integration or deployed services. All application behavior below describes the intended system.

This guide explains the existing requirements without changing them. [PRD.md](PRD.md) and [USER_FLOWS.md](USER_FLOWS.md) remain the product source of truth. Follow [AGENTS.md](../AGENTS.md) when working in the repository. Examples are fictional, and code snippets are teaching examples, not runnable application modules or instructions to install anything.

## Table of contents

1. [Vision, scope and decision status](#1-vision-scope-and-decision-status)
2. [A complete user journey](#2-a-complete-user-journey)
3. [The technology stack](#3-the-technology-stack)
4. [System architecture and responsibilities](#4-system-architecture-and-responsibilities)
5. [Database foundations and relationships](#5-database-foundations-and-relationships)
6. [Backend layers and API communication](#6-backend-layers-and-api-communication)
7. [Frontend architecture and user interface](#7-frontend-architecture-and-user-interface)
8. [Language models and the bounded assistant](#8-language-models-and-the-bounded-assistant)
9. [Embeddings, pgvector and retrieval](#9-embeddings-pgvector-and-retrieval)
10. [Persistent memory and factual summaries](#10-persistent-memory-and-factual-summaries)
11. [Durable reminders and background workers](#11-durable-reminders-and-background-workers)
12. [Adaptive planning and safe approval](#12-adaptive-planning-and-safe-approval)
13. [Authentication, security and privacy](#13-authentication-security-and-privacy)
14. [Testing, TDD and coverage](#14-testing-tdd-and-coverage)
15. [Code quality and CI/CD](#15-code-quality-and-cicd)
16. [Monitoring, tracing and deployment](#16-monitoring-tracing-and-deployment)
17. [Learning order, open questions and references](#17-learning-order-open-questions-and-references)

Each technical concept is explained through **what**, **why**, **how**, **where** and an **example**. Related concepts share tables so that you can compare their responsibilities. References point to deeper project documentation, not evidence that a component already exists.

## 1. Vision, scope and decision status

### The problem and the promise

“Build your career. Live your life.” BeyondCode is a proactive companion for software professionals who juggle work, routines, learning and personal time. A developer may forget a break, lose track of water logs, struggle to reconstruct work notes or discover that overtime has made the evening plan impossible.

The intended unique selling proposition (**USP**) is **Adaptive Life Orchestration**: propose a revised daily plan when circumstances change, protect fixed commitments and personal time, explain the changes, and apply them only after approval. Durable reminders, factual journaling and bounded retrieval make that experience useful across days and restarts.

The assistant can interpret “I have urgent work until 9 PM.” Deterministic services—ordinary code with explicit rules—decide whether a proposed revision fits. The user decides whether it should become the live plan. A persuasive AI explanation is never sufficient authorization.

### Read decision labels carefully

| Label | Meaning in this guide | Example |
|---|---|---|
| Finalized requirement or mandated direction | Must be preserved, although not implemented yet | PostgreSQL + pgvector; explicit memory; confirmation before new reminders |
| Proposed design | Documented implementation approach that still needs validation or a product decision | Seven-day reminder horizon; initial encoder; retry intervals |
| Open question or blocker | Evidence or a decision is missing | Which free runtime can reliably execute the worker? |
| P1 backlog | Approved later scope after P0 is stable | Career goals and milestones |
| Teaching example | Illustrates an existing concept without setting a default | A fictional user chooses a 250 ml serving |

**P0** means release-critical priority. **P1** means a later priority, preserved in the backlog. **MVP**, minimum viable product, means the smallest approved release; it does not permit dropping a P0 requirement.

### Required features and boundaries

| Scope | Requirements | Intended result |
|---|---|---|
| P0 foundation | R01–R03 | Sign-in/onboarding, persisted Today dashboard, conversational assistant |
| P0 daily life | R04–R08 | Durable reminders, hydration/generic habits, journal and daily/weekly summaries, adaptive planner, personal mode |
| P0 retrieval | R12–R14 | PostgreSQL + pgvector, semantic journal search, explicit persistent memory, curated free-resource retrieval |
| P0 engineering | R15 | Feature tests/TDD, separate coverage gates, retrieval evaluation and privacy-safe observability |
| P1 | R09–R11 | Career goal/milestones, cross-domain weekly review, isolated simulated demo time |

Resource retrieval is P0 even without a career goal. A weekly **journal summary** is P0; a broader weekly **review** of habits and work is P1. A manually prepared isolated sample account can demonstrate P0 without implementing P1 time simulation.

Constraints are one developer, 20 days, 1–2 hours per day, and zero budget. The expanded P0 is high risk within 20–40 total hours. The duration is approved; an actual start-day/submission-date anchor remains unresolved. There is no paid fallback or permission to reduce requirements or coverage silently.

Excluded from this MVP are microservices, Redis/message brokers, a separate vector database, broad crawling, MCP (Model Context Protocol), a multi-agent application, employer/calendar integrations, voice, native mobile apps, wearables and complex analytics. These exclusions keep the project bounded. No implementation, dependency installation, migration, provisioning or deployment is authorized by this guide.

Deeper reading: [PRD](PRD.md), [architecture scope and review](ARCHITECTURE.md).

## 2. A complete user journey

Meet Asha, a fictional developer. She uses the documented timezone identifier `Asia/Kolkata`. The times and amounts here are her choices, not product defaults or health recommendations.

```mermaid
flowchart TD
    A["Sign in and onboard"] --> B["Today: saved plan and progress"]
    B --> C["Log habits and work"]
    C --> D["Search notes and resources"]
    D --> E["Report overtime"]
    E --> F["Review and approve proposal"]
    F --> G["Summary and clock out"]
```

Read the diagram from top to bottom. First Asha establishes preferences; then daily actions create persisted facts. Retrieval helps her find those facts. A later schedule change produces a proposal, and approval changes the live plan. Clock-out changes mode and optional work alerts.

### Step 1: sign in and choose preferences — F01 / R01

Asha signs in through Supabase Auth. She reviews the detected timezone, chooses work days/hours and bedtime, and optionally supplies interests, wake time and habits. Sign-in method is still open. Optional steps can be skipped; there is no invented hydration target or automatic commitment.

AI generation, local indexing, memory retrieval and optional telemetry have separate disclosure/consent controls. Sign-in grants none of these implicitly. Asha can link Telegram or skip it. She sees a plan preview before reaching Today. Failed sign-in offers retry; returning users bypass completed onboarding.

### Step 2: understand Today — R02

Today reads the saved timeline, habit progress, work notes and next reminder. Asha enters fixed dinner at 21:00–21:30 and flexible study at 21:30–22:00 through the proposed timeline form. No calendar import is required. An empty plan is valid.

The dashboard distinguishes a scheduled occurrence from an accepted notification. If the worker is unavailable, it displays the delivery limitation rather than implying a message was sent.

### Step 3: create linked reminders — F02–F03 / R03–R04

Asha says, “Remind me to soak almonds at 10 PM and eat them after waking.” The assistant asks daily versus one-off because recurrence is ambiguous. If wake time is missing, it asks for a time. Asha chooses daily, 22:00 and 07:00.

The preview shows both reminders, timezone and quiet-hour/bedtime conflicts. Conflicts require resolution; 22:00 is not automatically safe. After confirmation, definitions and initial occurrences save together. The proposed simple link is a shared routine group, not “send the second reminder only if the first is completed”; linked semantics remain open for confirmation.

The worker later attempts Telegram delivery, recording the outcome. Asha opens the authenticated app to complete, snooze or dismiss an occurrence. Cancel disables the reminder definition and future unsent occurrences. Telegram acceptance does not prove that she read the message, and network ambiguity may cause duplicates.

### Step 4: log water or a generic habit — F04 / R05

Asha has explicitly chosen a target and a 250 ml serving. “I drank a glass” can use that visible configured serving; without it, the assistant asks. The service sums active logs and calculates remaining intake. Reaching the target suppresses future prompts for that day. Undo recalculates progress and may restore eligible future slots, never replay past alerts or force catch-up.

For a generic daily habit, marking done creates a daily completion and suppresses remaining prompts for that occurrence. Completing a hydration reminder alone cannot fabricate consumed water.

### Step 5: journal, search and summarize — F05/F11 / R06/R12

Asha logs “Fixed the settings form validation bug” and explicitly records 35 minutes. Saving works independently of external AI. With indexing enabled, a background embedding job makes the note searchable. Pending or failed indexing is visible without undoing the saved note.

Later, “What did I fix in preferences?” can semantically match that note even though the wording differs. Results include the excerpt, date and source link, restricted to Asha's current notes. Editing/deleting the note immediately excludes old search content.

For a daily or weekly summary, the system reads the complete selected date range, up to seven local days in the proposed API. It produces source-linked factual excerpts and sums only explicitly logged durations. Missing duration stays unknown. Provider failure preserves notes and offers retry; Asha reviews and copies the result.

### Step 6: save a memory and find a resource — F12–F13 / R13–R14

Asha says, “Remember that I prefer short evening study sessions.” She reviews the exact memory preview and confirms it. It persists across restarts, and Settings lets her inspect, edit, forget, disable retrieval or purge. Notes are never automatically converted into memories.

She asks for a free resource about database indexes. The resource service searches a small developer-curated, verified free catalog and returns stored links. A career goal is unnecessary. No match is a valid answer; fabricated URLs are not.

### Step 7: adapt the plan — F06 / R07

Asha reports work until 21:00. The assistant clarifies the date/start if needed, loads the remaining plan and proposes moves. Suppose a flexible 20:00–20:30 study session can move to 21:30–22:00 while fixed dinner and bedtime remain protected. The comparison displays before/after and a reason for each move.

If everything cannot fit, unplaced activities appear as conflicts and approval is unavailable. Nothing is silently dropped. Reject leaves the live plan unchanged. Approve rechecks plan, preference, reminder and used-memory versions; if current and feasible, it commits plan changes and future unsent reminder changes atomically. A stale proposal asks for fresh review.

### Step 8: clock out and manage privacy — F07/F10 / R08

Asha clocks out, optionally requests a summary, sees a calmer interface and one optional interest-based activity. Optional work alerts are suppressed. She can dismiss the suggestion or resume work. Accepting a suggestion does not silently create a schedule change. Exact urgency/quiet-hour precedence is still a proposed policy.

In Settings she can preview future schedule effects of preference changes, disconnect Telegram, disable reminders/indexing/memory retrieval, remove records or request account deletion. Deletion first disables dispatch/retrieval and returns a pending state; retryable cleanup must finish before it is called complete.

### Later journeys — F08/F09 / R09–R11

After P0 is stable, career goals can add one active goal, milestones and progress while reusing resource retrieval. Weekly review can show factual habit totals and work summaries; missing logs are unknown, not failures. P1 demo simulation uses isolated seeded data and a fake clock without real notifications. None of these is required to appear as an unfinished P0 screen.

Deeper reading: [all flows and acceptance checks](USER_FLOWS.md), [UI states](UI_DESIGN.md).

## 3. The technology stack

A **stack** is the collection of technologies used together. Frontend means browser-facing code; backend means server code; persistence means data survives a process stopping. The following choices are the mandated direction, while package versions, hosting and some provider/model choices await validation.

### Browser and server foundations

| Concept: what is it? | Why needed? | How it works | Where in BeyondCode | Simple example |
|---|---|---|---|---|
| React: a library for composing user interfaces | Reuse screens and interactive controls | Components render from current data and state | Today, Assistant, Journal and shared controls | The same button component supports Save and Confirm |
| TypeScript: JavaScript with static types | Catch inconsistent data use before running | Checks declared shapes and null handling during development | Strict frontend contracts and UI states | A missing `next_reminder` must be handled before showing its time |
| Vite: frontend development/build tooling | Provide a small browser development and production-build workflow | Serves development modules and builds static assets | React frontend toolchain | A production build creates browser assets for the static host |
| Tailwind CSS: utility-based styling; CSS means Cascading Style Sheets | Build consistent responsive layouts and themes | Classes/semantic tokens set spacing, colors and layout | Work/personal themes and mobile layouts | A timeline stacks on mobile and sits beside habits on desktop |
| FastAPI: Python web API framework | Expose typed, authenticated server operations | Routes receive HTTP requests and return validated responses | `/api/v1` application API | `GET /today` returns the owner's persisted dashboard |
| Pydantic: runtime data validation | Client/model data can be malformed despite static types | Schemas check types, bounds and allowed fields | API inputs and structured model/tool outputs | A negative water quantity or unexpected `user_id` is rejected |
| SQLAlchemy: Python database toolkit and ORM | Keep queries and transactions explicit in Python | An object-relational mapper maps rows to Python models and builds parameterized queries | Repositories and service transactions | Load only notes with the verified owner and requested date |
| Alembic: versioned database migration tooling | Evolve schema repeatably | Reviewed migration revisions upgrade a known schema | Future tables, constraints, indexes and vector extension | A migration adds the vector extension before vector columns |

Static types check code before execution; runtime validation checks actual incoming data. Both are necessary: TypeScript cannot make an untrusted HTTP response safe by itself.

### Data, identity, AI and delivery

| Concept: what is it? | Why needed? | How it works | Where in BeyondCode | Simple example |
|---|---|---|---|---|
| PostgreSQL: relational database | Durable linked records, transactions and ownership rules | Stores tables and enforces constraints while supporting concurrent transactions | Single application database | Plan and future occurrence updates either both commit or both roll back |
| pgvector: PostgreSQL extension for numeric vectors | Mandatory semantic retrieval without another database | Stores embeddings and calculates vector distance | Journal, confirmed memory and curated catalog retrieval | Find a note about form validation using a paraphrased query |
| Supabase Auth: managed identity service | Avoid implementing credential storage and refresh | Signs users in and issues verifiable access tokens | Browser sign-in and backend identity verification | Asha's valid token establishes her owner context |
| LangGraph: graph-based workflow orchestration | Make assistant paths and limits explicit | Executes nodes using state and conditional edges | One bounded backend assistant orchestrator | Missing time routes to clarification rather than save |
| LangChain: ecosystem of model/tool integration abstractions | Standardize integration where useful to the graph | Model/message/tool interfaces can wrap provider calls | AI adapter boundary as needed; no separate mandatory chain stack | A strict tool schema describes a reminder preview request |
| Groq: proposed generation provider behind an adapter | Supply model interpretation/recommendation within available free quota | Sends minimized permitted context to a hosted model | Assistant interpretation and consented generation | Interpret “urgent work until nine”; quota failure leaves direct UI available |
| Local CPU encoder: proposed embedding runtime | Produce vectors without assuming a free embedding API | A pinned model converts text into numeric arrays on the central processing unit | Query embedding and worker indexing | Encode a saved note outside a database transaction |
| Telegram Bot API: notification transport | Telegram-first reminders beyond an open browser | Server-only bot credentials send to a verified linked chat | Worker delivery adapter | Send a due reminder, then record accepted/unknown/failed |
| GitHub Actions: hosted automation for repository checks | Repeat required validation consistently | Runs jobs for proposed changes and trusted releases | Planned CI and later authorized deployment | Run real PostgreSQL isolation tests on a pull request |
| LangSmith / Sentry: tracing / error reporting integrations | Diagnose workflow timing and failures | Export only sanitized allowlisted metadata within verified free limits | Required observability integrations, conditional export | Record model timeout duration without sending the prompt |

LangChain is discussed because it is part of the AI ecosystem, not because BeyondCode needs every feature it offers. There is one required LangGraph workflow, not multiple autonomous agents or a hosted orchestration server. Exact adapter APIs and dependencies must be selected and pinned only when authorized.

Deeper reading: [architecture](ARCHITECTURE.md), [AI workflows](AI_WORKFLOWS.md), [quality tooling](CODE_QUALITY.md).

## 4. System architecture and responsibilities

### One modular monolith

**What:** a monolith is one backend application codebase; modular means it has clear feature boundaries. **Why:** one developer needs a small system with shared policy and transactions. **How:** API and worker are separate entry points using the same services and database. **Where:** reminders, habits, journal, planning, memory, resources and retrieval. **Example:** both a chat water log and a dashboard water log call the same habit service.

```mermaid
flowchart TD
    UI["React browser"] --> API["FastAPI"]
    API --> GRAPH["LangGraph"]
    API --> SVC["Domain services"]
    GRAPH --> SVC
    WORK["Worker entry point"] --> SVC
    SVC --> DB[("PostgreSQL and pgvector")]
    WORK --> TG["Telegram"]
```

1. The browser asks the authenticated API for data or an action.
2. Direct UI requests reach services; language requests may first pass through LangGraph.
3. Services validate policy and use repositories to access PostgreSQL.
4. The worker reuses services to process persisted reminder and embedding work.
5. Telegram is an external effect; database commit cannot undo an already-sent message.

Supabase Auth, generation and sanitized monitoring are omitted from this small diagram for readability. They remain part of the architecture; see [DIAGRAMS.md](DIAGRAMS.md) for all nine broader views.

### Boundaries that make the system understandable

| Concept: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| Module: a feature-focused grouping | Keep related behavior discoverable | Group schemas, services and repositories only when useful | Proposed profiles/habits/journal/planning/reminders/retrieval/memory/resources modules | Memory edit policy belongs with memory behavior |
| Adapter: replaceable connection to an external system | Avoid tying business policy to a provider | A narrow typed interface wraps model, encoder, Telegram or telemetry calls | Backend integration boundaries | A fake Telegram adapter records sends in a test |
| Deterministic service: explicit rule-based code | Correctness must not depend on generated prose | Same input/context yields the same calculation/validation | Progress, scheduling, placement, retrieval eligibility and commits | `remaining = max(0, target - logged)` |
| Dependency injection: supplying a dependency instead of hard-coding it | Make time and failures testable | Construct a service with a clock or adapter | Time-sensitive and external-call services | Set a fake clock to 22:59 to test quiet-hour boundaries |

Proposed directory layout, not existing application files:

```text
frontend/src/  app, features, components, lib
backend/app/   api, core, db, modules, ai, integrations
backend/app/worker.py
backend/migrations/
backend/tests/ unit, integration, evals
e2e/
```

No extra abstraction should be added without a concrete use. These directory names are a learning map, not approval to scaffold the application.

## 5. Database foundations and relationships

### Reading a relational design

| Concept: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| Table, row, column: record collection, individual record, field | Organize persistent facts | Each row follows the table's field/constraint rules | All application entities | One `work_notes` row has a body, date, owner and version |
| Primary key (PK): unique row identity | Refer to one record unambiguously | A server-generated UUID identifies most rows; UUID means universally unique identifier | Application entity IDs | Two notes can share text but have distinct IDs |
| Foreign key (FK): enforced reference to another row | Prevent broken relationships | Database rejects a child whose required parent does not exist | Logs to habits; occurrences to definitions | A log cannot reference a nonexistent habit |
| Composite owner FK: reference including owner and parent ID | Prevent cross-user links even when IDs are known | `(user_id, habit_id)` references the same owner's habit | Personal child-to-child links | Asha cannot attach a log to Ben's habit |
| Cardinality: how many rows can relate | Explain optional and repeated data | One-to-many permits multiple children; zero-or-one means optional single child | Entity relationship diagram (ERD) | One definition has many occurrences; a profile has at most one Telegram connection |
| Constraint: database-enforced validity rule | Stop invalid data at storage boundary | Unique, check and FK rules reject invalid writes | All schema entities | Only one active hydration habit per owner |
| Index: a lookup structure | Avoid scanning every row for common queries | Maintains searchable keys as rows change | Owner/date reads, due work and lease recovery | Find Asha's notes for a local date |
| Migration: recorded schema change | Make setup/upgrades repeatable and reviewable | Alembic applies versioned changes | Every schema change | Add a new checked state via a reviewed revision |
| JSON: JavaScript Object Notation, structured data format | Store bounded proposal snapshots with nested fields | Versioned schemas validate keys and values | `plan_revisions` and `assistant_actions` | Before/after item lists in a proposal |

JSON is not permission to store arbitrary model output. Owner references inside JSON need service validation because a normal FK does not enforce them.

### Core relationships

```mermaid
erDiagram
    profiles ||--o{ habits : owns
    habits ||--o{ habit_logs : records
    profiles ||--o{ daily_plans : owns
    daily_plans ||--o{ plan_items : contains
    daily_plans ||--o{ plan_revisions : proposes
    reminder_definitions ||--o{ reminder_occurrences : expands
    reminder_occurrences ||--o{ notification_attempts : records
```

1. Read `||` as exactly one and `o{` as zero or many: a habit can have no logs yet or many logs.
2. Plans contain items; revisions describe proposed changes to a plan.
3. A reminder rule expands into individual scheduled occurrences, each with a history of delivery attempts.
4. This is a teaching subset. Every personal child also carries ownership; the complete ERD includes those edges and constraints.

### Complete proposed P0 entity inventory

The schema design has 21 application/operational entities plus Supabase-managed identity. These are proposed tables, not applied migrations.

| Entity | Responsibility and relationships | Practical example |
|---|---|---|
| `auth.users` | Supabase-managed identity; zero or one application profile until onboarding | Signed-in account not yet onboarded |
| `profiles` | Keyed by Auth subject `id`; preferences, mode, consent and deletion tombstone | Asha's timezone and bedtime |
| `routine_groups` | Owner's label grouping reminder definitions | Almond routine |
| `habits` | Hydration or generic daily habit definition | Explicitly configured water target/serving |
| `habit_logs` | Owned habit events and undo state | One 250 ml log, later undone |
| `daily_plans` | One owner/local-date plan with version | Today's plan version 3 |
| `plan_items` | Fixed/flexible time blocks belonging to a plan | Fixed dinner, flexible study |
| `reminder_definitions` | Once/daily rule, optional group/habit, version/generation | Daily study reminder |
| `reminder_occurrences` | Concrete scheduled/due instance, status and lease | Today's study prompt moved to 21:30 |
| `notification_attempts` | Owned occurrence's send history and redacted outcomes | Attempt accepted by Telegram |
| `telegram_connections` | Optional unique owner/chat mapping, server-only | Verified linked chat |
| `telegram_link_tokens` | Hashed expiring single-use link tokens | One temporary bot-link request |
| `work_notes` | Factual notes, explicit duration and source version | Form validation fix, 35 explicit minutes |
| `plan_revisions` | Immutable before/after, reasons/conflicts, base versions and `context_refs` | Overtime proposal using memory version 2 |
| `assistant_actions` | Durable clarification/confirmation payload and versions | Pending reminder preview |
| `idempotency_records` | Owner/route/key/request hash and committed response | Replay a lost confirmation response safely |
| `ai_memories` | Explicitly confirmed owned statements | Short evening study preference |
| `resources` | Shared non-personal verified free catalog, curator-written | Stored title, description and HTTPS URL |
| `retrieval_chunks` | Versioned text pieces and vectors with exactly one source | Chunk of Asha's current note |
| `embedding_jobs` | Durable indexing status, source/model version and lease | Pending note version 2 indexing |
| `worker_heartbeats` | Operational role and last-seen timestamp, no personal payload | Last reminder-loop heartbeat |
| `telegram_processed_updates` | Operational provider update key/expiry, no message payload | Prevent processing a link update twice |

`profiles.id` is the identity key; it has no redundant `user_id`. Personal child rows carry `user_id`. Public resources have no owner; their chunks/jobs require public scope and a resource FK. Private chunks/jobs require an owner and exactly one owned note or memory FK. Those alternatives cannot be combined to bypass privacy.

### Transactions, versions and stored versus derived facts

**Transaction — what:** a group of changes that commit together or roll back together. **Why:** a plan cannot move while its future reminders retain old times. **How:** the service owns one database transaction and locks relevant rows. **Where:** reminder batches, plan approval, source/job writes and settings changes. **Example:** failure updating an occurrence rolls back the accompanying plan update.

**Version — what:** a revision number on mutable data. **Why:** detect edits made after a preview. **How:** compare expected/base versions with current rows before committing. **Where:** plans, preferences, reminders, logs, notes, memory and proposals. **Example:** a preview based on plan 3 cannot overwrite plan 4.

**Derived value — what:** a result calculated from source records. **Why:** avoid contradictory totals. **How:** sum active logs rather than maintain a second hydration total. **Where:** habit progress, Today projection and indexing status. **Example:** undoing 250 ml changes the next calculation automatically.

```python
# Teaching example: values were explicitly configured/logged.
target_ml = 2000
active_amounts_ml = [250, 250, 500]
logged_ml = sum(active_amounts_ml)
remaining_ml = max(0, target_ml - logged_ml)  # 1000
```

In the actual design, the service must first restrict logs to the owner, habit, recorded local day and non-undone state. A missing target is unknown/null, never an invented zero. Amounts above are examples, not medical advice.

Deeper reading: [database design](DATABASE_DESIGN.md), [full ERD, constraints and indexes](ERD.md).

## 6. Backend layers and API communication

### From a button to a saved fact

| Concept: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| API: application programming interface | Give the browser/assistant a defined way to request operations | Named endpoints accept validated data and return defined responses | FastAPI `/api/v1` | Create a work note |
| HTTP/HTTPS: web request protocol / encrypted form | Transport requests securely | Method, path, headers and body describe a request | Browser to backend and external adapters | HTTPS protects a bearer token in transit |
| REST-style endpoints: resource-oriented API design | Keep contracts predictable | GET reads, POST creates/actions, PATCH updates, DELETE removes/cancels | Documented routes | `GET /work-notes` versus `PATCH /work-notes/{id}` |
| Router: HTTP translation layer | Keep web concerns out of policy | Validates transport/auth and delegates | FastAPI routes | Turn an invalid request into a safe 422 response |
| Schema: declared input/output shape | Prevent ambiguous or extra fields | Pydantic rejects unknown keys and invalid ranges | Requests, responses and tool arguments | `duration_minutes` is explicit or null |
| Service: owner of business rules/transactions | Reuse behavior across API, graph and worker | Validates policy, calls repositories, commits | Domain modules | Habit service calculates target suppression |
| Repository: scoped database access | Make ownership unavoidable | Requires verified owner context and parameterized queries | SQLAlchemy persistence boundary | Load an owned note or report not found |
| Status code: machine-readable HTTP outcome | Let the UI distinguish failures correctly | Return defined codes alongside safe error JSON | All endpoints | 409 means stale/conflicting state, 503 means unavailable provider |
| Cursor: position token for paginated lists | Bound data transferred per request | Return `next_cursor` for the next owned query page | Ordinary list routes | Load the next page of notes; semantic top-k itself has no pagination |

```mermaid
sequenceDiagram
    participant UI as Browser
    participant R as Router
    participant S as Service
    participant DB as Database
    UI->>R: Validated request and access token
    R->>S: Verified owner and typed input
    S->>DB: Scoped transaction
    DB-->>S: Committed result
    S-->>R: Saved record
    R-->>UI: Success response
```

First the router establishes identity and valid input. Then the service enforces policy and commits scoped data. Only afterward does the browser receive success. A network failure after commit requires safe replay, not an assumption that nothing saved.

### Example contract

Illustrative body for proposed `POST /api/v1/work-notes`, with bearer-token and idempotency headers supplied separately:

```json
{
  "body": "Fixed the settings form validation bug",
  "occurred_at": "2026-12-08T10:00:00Z",
  "duration_minutes": 35
}
```

There is no request `user_id`; identity comes from the verified token. The server derives/stores the local date and timezone. Proposed API conventions use snake_case JSON, UUID strings, local ISO dates (`2026-12-08`) and RFC3339 UTC timestamps ending in `Z`. RFC3339 is a standardized timestamp format; UTC is Coordinated Universal Time.

### Idempotency and concurrency

**Idempotency — what:** repeating one logical request has the same committed effect. **Why:** a client may lose a response and retry. **How:** mutating POSTs send an `Idempotency-Key`; the service stores owner, route, key, body hash and committed result atomically. **Where:** reminder confirmations, logs and plan decisions. **Example:** retrying one confirmation cannot create a second reminder batch; reusing its key with a different body returns 409. The proposed response retention is 24 hours; resource-state checks still protect expired-key replays. Read-only search POSTs do not need mutation keys.

**Optimistic concurrency — what:** edit only if the expected version is current. **Why:** avoid overwriting another recent action. **How:** PATCH/decisions compare versions and reject stale input. **Where:** settings, notes, occurrences and plans. **Example:** the UI shows “Refresh and preview again” after a 409, preserving the user's input.

**Lock — what:** temporary database coordination around a row. **Why:** concurrent writers must not both approve incompatible plans. **How:** serialize validation/change under a plan lock. **Where:** timeline edits and approval; worker claiming uses a different nonblocking pattern. **Example:** two approvals cannot each create overlapping items based on the same base plan.

### Contract map and failures

| Area | Proposed route examples | Behavior |
|---|---|---|
| Profile/Today | `/me`, `/onboarding`, `/today`, `/settings/previews`, `/mode` | Read current state and preview schedule-affecting settings |
| Reminders/habits | `/reminder-previews`, `/reminders`, `/occurrences/{id}/actions`, `/habit-logs` | Confirm reminders; log/undo habits with owner/version checks |
| Journal/plans | `/work-notes`, `/journal/summaries`, `/plans/{date}/proposals`, `/plan-proposals/{id}/decisions` | Factual sources and atomic approved changes |
| Retrieval/memory | `/journal/search`, `/memories/previews`, `/memories`, `/resources/search` | Owned semantic matches, confirmed memory and stored catalog URLs |
| Assistant | `/assistant/messages`, `/assistant/actions/{id}/decisions` | Answer, clarification, confirmation, committed or conflict states |
| Telegram/health | `/telegram/link-tokens`, `/telegram/webhook`, `/health`, `/health/ready` | Secure linking and minimal capability checks |

Common responses: 201 created, 200 read/action success, 204 deletion without body, 401 invalid token, 403 consent/disabled-account restriction, 404 absent or foreign-owned object, 409 stale/conflicting request, 422 invalid data, 429 rate limit and 503 unavailable provider. Safe errors include a code and request correlation ID, never raw SQL or stack details.

A database-save success with indexing pending is different from search readiness. Embedding failure is different from a successful empty match. A model failure after a committed log must still report the stored committed outcome using fallback wording.

Deeper reading: [complete API contracts](API_DESIGN.md).

## 7. Frontend architecture and user interface

### Components, state and navigation

| Concept: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| Component: reusable UI unit | Share accessible controls and domain displays | Receives typed data and renders semantic HTML | AppShell, HabitProgress, PlanComparison, MemoryCard | Same SourceChip opens source notes in search and summaries |
| UI state: current interaction condition | Keep loading, failure and committed facts distinct | Represent explicit states rather than guessing from partial fields | Forms, search, proposals and assistant cards | “Saving” changes to “Saved” only after commit |
| Client route: browser page location | Organize navigation without moving policy into components | App shell selects feature view | Proposed `/today`, `/assistant`, `/routines`, `/journal`, `/settings` | Growth appears only when P1 exists |
| Responsive design: layout adapts to available space | Support phones and desktop | Grid/cards/navigation rearrange at documented widths | All P0 screens | Before/after side by side on desktop, stacked on mobile |
| Semantic design token: named visual value | Keep themes consistent | Shared names map to work or personal colors/spacing | Tailwind/CSS variables and Figma variables | `action.primary` differs by mode while button behavior stays the same |
| Accessibility: usability with varied input/vision needs | Make core flows usable by keyboard and assistive technology | Labels, focus, contrast, landmarks and status announcements | Every form, dialog and timeline | Approval dialog restores focus to its opener |
| Figma: visual design/prototype tool | Review screens/states before implementation | Foundations and component variants form a handoff specification | Planned UI design workflow, no Figma file created | Prototype a stale proposal on mobile |

Proposed frontend responsibilities: `app` owns shell/navigation, `features` groups user workflows, `components` holds genuinely shared controls, and `lib` supports typed API/integration helpers. No state-management library beyond the established stack is selected here. Server-calculated progress and scheduling policy stay on the backend.

Illustrative TypeScript union—one allowed state at a time:

```typescript
type SaveState =
  | { status: "idle" }
  | { status: "saving" }
  | { status: "saved"; noteId: string }
  | { status: "error"; message: string };
```

This is called a **discriminated union**: checking `status` tells TypeScript which other fields exist. It helps prevent an error state from being rendered as a successful save. External JSON still needs runtime validation.

### Screen workflows and necessary states

Today prioritizes timeline, next reminder, habit progress and recent work. Assistant uses clarification and exact action-preview cards. Routines distinguishes definitions from occurrences. Journal supports ordinary date browsing, note editing, semantic search and summary copy. Settings owns preferences, privacy, Telegram and memory. Resources is a P0 Assistant panel, not a dependency on Growth.

Every workflow needs loading, empty, validation, error and success states. Retrieval additionally needs indexing pending/failed, partial results and no-match states. Proposals need stale, expired and infeasible states with approval disabled. Destructive actions name the object/scope and offer explicit cancel/confirm.

Desktop uses a rail; mobile uses bottom navigation with More for Settings. Work mode uses professional slate/blue; personal mode uses calm warm/teal styling without hiding fixed commitments or journal access. Exact colors, spacing and breakpoints are proposed design values and require contrast/responsive verification.

Accessibility examples: a water input has a visible unit and label; status uses text as well as color; schedule editing works through keyboard time fields rather than drag-only interaction; dialogs manage focus; 320 px width and 200% zoom must remain usable. Do not expose vector dimensions or job IDs in product flows.

On sign-out/account change, clear private caches, drafts and pending action state so another account cannot see stale content. No offline write queue or guaranteed cancellation of committed operations is promised.

Deeper reading: [UI design and Figma specification](UI_DESIGN.md).

## 8. Language models and the bounded assistant

### The AI vocabulary

| Concept: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| LLM: large language model, a text interpretation/generation model | Understand natural requests and explain recommendations | Predicts output from supplied instructions/context; output may be wrong | Intent parsing, recommendations and consented summaries | Interpret “I drank a glass” as a habit-log intent |
| Prompt: instructions and context sent to the model | Describe the permitted task | Combine fixed policy with minimized authorized data | Model adapter invocation | Ask for strict intent fields, not arbitrary commands |
| Token: model's text-processing unit | Bound cost, latency and context size | Tokenizer splits text into units that need not equal words | Input/output budgets and chunking | A 200-token chunk may contain fewer than 200 words |
| Structured output: schema-shaped model response | Make generated output checkable | Parse and validate required fields and enums | Intent and recommendation boundary | Unknown tool name is rejected rather than executed |
| Hallucination: plausible unsupported generated content | Recognize why validation/source checks matter | Model can produce facts not supported by input | Journal summaries, resource URLs and assistant success messages | Reject invented hours or a link outside the catalog |
| LangGraph state: typed working data for one workflow invocation | Pass context/results between steps | Nodes read/update bounded fields | Intent, missing fields, tool results, source refs and status | State records `needs_confirmation` with an action ID |
| Node: one workflow step | Separate responsibilities | Executes a named function on state | Understand, validate, retrieve, persist preview, respond | `validate_intent` detects absent recurrence |
| Edge: route between nodes | Choose the next permitted action | Fixed/conditional routing based on validated state | Clarification, read, preview and commit branches | Missing fields lead to end-with-question |
| Tool: allowlisted callable service interface | Let AI request useful actions under policy | Validated arguments map to deterministic service code | `prepare_reminders`, `log_habit`, `search_journal` | Model requests a preview; service resolves time and ownership |

An LLM is not the database, clock, permission system or scheduler. LangChain integration abstractions can help connect models/tools; LangGraph controls the explicit workflow. Neither grants permission to execute arbitrary functions, URLs, SQL or shell commands.

### One understandable graph

```mermaid
flowchart TD
    A["Load minimal owned context"] --> B["Understand intent"]
    B --> C{"Valid and complete?"}
    C -->|Missing fields| D["Save clarification and end"]
    C -->|Invalid output| E["Bounded repair or safe failure"]
    C -->|Yes| F["Allowlisted service"]
    F --> G{"Result type"}
    G -->|Reminder or plan or memory| H["Save preview and end"]
    G -->|Explicit log| I["Commit then respond"]
    G -->|Read| J["Validate sources and answer"]
```

1. Authentication happens before entry; owner identity is server-injected.
2. Load only relevant preferences/items/sources, then ask for structured intent.
3. Validate independently. Missing fields become a question, not an assumption.
4. Route to a fixed allowlist. Reminder/plan/memory creation stops at a preview.
5. A later confirmation is a new request that reloads the durable action and revalidates before commit.

Proposed operational limits are at most three model calls, five tool calls and a 30-second total request deadline, with one repair attempt. These are tunable design bounds, not finalized performance promises. Rate limits/timeouts return recoverable errors; no unbounded reasoning loop is allowed.

State may contain transient excerpts but no credentials; private excerpts must never be traced. `assistant_actions` and `plan_revisions` persist pending work. Full chat history and a LangGraph checkpoint store are not mandatory P0 design choices. A **checkpoint** is a persisted workflow snapshot; it would be needed for a later interrupt/resume mechanism, but the current proposal resumes through owned action records. Restarting the process loses temporary inference, not committed memories or saved previews.

Example: “Remind me after waking” yields missing wake time. The request ends with a saved clarification action. When Asha replies with the action ID, the backend checks ownership/expiry again and prepares a preview. It does not keep a database transaction or HTTP request open while waiting for her.

Deeper reading: [state, nodes, tools and safety](AI_WORKFLOWS.md).

## 9. Embeddings, pgvector and retrieval

### From text to a searchable vector

| Concept: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| Embedding: numeric representation of text | Search related meaning beyond exact words | Pinned encoder maps text to an ordered array of numbers | Journal, memory and resource queries/sources | “Preferences bug” can match “settings form validation” |
| Dimension: number of coordinates in a vector | Keep encoder output/storage compatible | Database/query adapter checks length | Proposed `vector(384)` | A 768-number vector is rejected by a 384-dimensional contract |
| Model revision: exact encoder/tokenizer identity | Preserve comparable vector meaning | Store revision and query only compatible vectors | Jobs and retrieval chunks | Reindex before switching to a new encoder revision |
| Normalization: scaling vector length consistently | Match the chosen distance/encoder contract | Adapter normalizes valid finite nonzero output | Index and query embedding | Reject a zero or nonfinite vector |
| Chunk: bounded piece of source text | Fit model limits and retrieve relevant excerpts | Tokenizer-aware splitting with overlap | `retrieval_chunks` from notes/memories/resources | Proposed 200-token chunks overlap by 20 tokens |
| Cosine distance: vector direction difference | Rank semantic similarity | pgvector `<=>` calculates distance between compatible vectors | Exact ranking over eligible rows | Lower distance ranks a related note ahead of an unrelated one |
| Top-k: the best bounded number of matches | Limit response/context size | Rank eligible candidates, apply relevance threshold and take k | Search default five/max ten in proposed API | Return up to five owned note sources |
| Hydration: loading current source details after ranking | Ensure a match still exists and is authorized | Join/recheck owner, source version and consent | Retrieval before returning excerpts/generation | Do not display a chunk from a note edited moments ago |
| RAG: retrieval-augmented generation | Ground generated answers in permitted evidence | Retrieve sources, then generate within their facts and validate citations | Optional consented answers over bounded sources | Answer a work question with source-linked excerpts |
| Citation/provenance: source and version supporting output | Let users verify evidence and catch stale context | Check source membership, exact excerpt and stored URL | Search cards, summaries and proposal source references | A bullet links to the owned note that supplied it |

The proposed encoder is pinned `sentence-transformers/all-MiniLM-L6-v2`, local CPU inference, normalized 384-dimensional output. The model, chunk settings and runtime must be benchmarked before commitment. English-first relevance, memory consumption and cold starts are risks. Groq generation does not provide the embedding capability by assumption.

Small teaching vectors illustrate ranking only:

```text
query:             [0.9, 0.1, 0.0]
related note:      [0.8, 0.2, 0.0]
unrelated note:    [0.0, 0.1, 0.9]
```

Real proposed vectors have 384 coordinates, not three. Coordinates do not have reliable human labels, and a similarity score is not truth or calibrated confidence.

### Indexing and search are different paths

```mermaid
flowchart TD
    A["Save eligible source and job"] --> B["Worker chunks and embeds"]
    B --> C["Recheck source version and consent"]
    C --> D[("Publish current chunks")]
    Q["Embed search query"] --> E["Filter eligible corpus"]
    D --> E
    E --> F["Rank then hydrate current sources"]
    F --> G["Source cards or no match"]
    G --> H["Optional consented generated answer"]
```

1. Save the note/confirmed memory and unique source-version job together when indexing is permitted.
2. The worker computes outside a database transaction; it publishes only if the source/consent is still current.
3. A query uses the same encoder revision and normalization.
4. Private candidates are filtered by owner, active/current source and consent **before** top-k ranking. RLS adds database protection.
5. Hydration rechecks eligibility; chunks are deduplicated by source for journal results.
6. Return matches or a genuine no-match result. Generation is optional and requires separate external-processing consent.

Public resources are searched separately over active, verified free entries. They are shared non-personal catalog data, not a public policy over private notes. Only stored eligible URLs can appear in responses. No open-web crawling or arbitrary link generation is part of this workflow.

**Exact versus approximate search — what:** exact search compares all eligible candidate vectors; approximate nearest-neighbor (ANN) search trades exhaustive comparison for an index-assisted approximation. **Why:** MVP size favors simpler, auditable exact ranking. **How:** pgvector distance ranks owner-filtered rows; HNSW (Hierarchical Navigable Small World) is only a possible later ANN index after measured need. **Where:** retrieval design, not a new service. **Example:** a small owned note collection needs no initial HNSW index. Any later index needs migration, recall and isolation tests.

### Edit, delete and consent are part of retrieval correctness

A source edit increments its version, excludes/removes old chunks, cancels obsolete jobs and enqueues the new eligible version atomically. A late worker cannot publish the older version. Delete removes derived chunks/jobs. Disabling journal indexing purges its chunks and cancels private note jobs. Re-enabling requires explicit historical reindexing rather than silently indexing all old notes.

Vectors and copied excerpts remain personal data. They cannot be retained as a hidden substitute for deleted notes. Pending actions that used revoked/forgotten context must be invalidated or fail approval revalidation. Provider/indexing failure is visible; ordinary date browsing is a useful fallback but does not satisfy mandatory semantic-search acceptance.

Deeper reading: [embedding lifecycle](DATABASE_DESIGN.md), [retrieval routing/evidence](AI_WORKFLOWS.md), [retrieval evaluations](TESTING_STRATEGY.md).

## 10. Persistent memory and factual summaries

### Three forms of context

| Concept: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| Structured preference: explicit configured value | Provide authoritative constraints | Validated profile settings with versions | Bedtime, timezone, quiet hours and enabled capabilities | Current bedtime constrains planning |
| Persistent explicit memory: user-confirmed statement | Reuse relevant preferences across restarts | Preview/confirm source, version it, enqueue embedding; inspect/edit/forget | `ai_memories`, Settings and scoped memory retrieval | “I prefer short evening study sessions” |
| Transient graph state: request working data | Complete one interpretation/workflow | Exists for the invocation; reload durable actions on follow-up | LangGraph | Temporary parsed candidate times |

Memory is not automatic training of the model, a complete chat transcript or permission to act. The hierarchy is current request and validated structured preferences, then confirmed memory context, then retrieved source text. Current requests must still pass fixed-event, privacy and other policy checks. A memory cannot override bedtime, change a target, turn on urgency or authorize a reminder.

**Disable versus forget versus purge:** disabling memory retrieval immediately excludes it from use while keeping inspectable source records. Forget removes one memory and derived chunks/jobs. Purge removes all the owner's memories/derived data and disables retrieval. These controls must affect pending proposal context as well as future searches.

Example: a memory says Asha likes late study, but her current bedtime is earlier. The planner uses the current setting and can ask whether the memory should be edited. It cannot move bedtime on its own.

### A summary must cover the requested range

**What:** a factual journal summary presents logged work for a complete daily/weekly date range. **Why:** reconstruct useful work evidence without inventing hours. **How:** load every eligible note in range, obtain source-linked extractive bullets, validate excerpt membership and sum explicit minutes in code. **Where:** Journal and the summary API. **Example:** notes contain 35 explicit minutes for validation work and a second note with no duration; output may show the logged facts and 35 explicitly logged minutes, but cannot claim that total is all time worked.

**Extractive** means selecting/reordering supplied text rather than freely paraphrasing unsupported facts. The proposed P0 summary uses extractive bullets; optional prose paraphrase remains deferred unless reliable claim validation exists. Notes are logged claims, not externally verified truth. Summaries are generated on demand for review/copy rather than stored as new factual records.

Semantic top-k is inappropriate for “summarize my week”: it can omit notes. Date-range summary and semantic question answering remain distinct paths. An empty range does not need a model call, and a generation failure never removes notes.

Deeper reading: [memory/source rules](AI_WORKFLOWS.md), [privacy and summary contracts](API_DESIGN.md).

## 11. Durable reminders and background workers

### The scheduling vocabulary

| Concept: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| Definition: reusable reminder rule | Separate recurrence from individual events | Stores once/daily time, timezone, active state and generation | `reminder_definitions` | Daily 22:00 almond reminder |
| Occurrence: concrete scheduled event | Persist the actual work that must be attempted | Store original `scheduled_at`, mutable `due_at`, expiry and state | `reminder_occurrences` | Tonight's 22:00 event snoozed to 22:10 |
| Materialization horizon: future window expanded into rows | Bound storage while maintaining a durable queue | Proposed rolling seven days, refill daily/on restart | Reminder expansion service | Create next week's daily slots without creating years of rows |
| Background worker: process role running outside browser requests | Deliver reminders and index after the tab closes | Repeated bounded loops claim persisted work | Shared backend worker entry point | Restart worker and recover overdue unexpired events |
| Queue: stored work waiting to run | Survive crashes without Redis/broker | Database due/status fields identify eligible work | Occurrences and embedding jobs | Pending job waits through a process restart |
| Lease: time-limited persisted claim | Recover work if a claimant crashes | Claim token/expiry; compare token on result update | Worker rows | Expired lease becomes recoverable by another worker |
| `SKIP LOCKED`: nonblocking row-claim pattern | Avoid workers selecting the same currently locked work | Lock an eligible batch and skip rows another transaction holds | PostgreSQL worker claims | Two workers claim different due rows |
| Retry/backoff: bounded delayed reattempt | Recover transient failures without flooding | Record outcome and schedule increasing waits before expiry | Telegram and embedding processing | Proposed 30s, 2m, 10m, 30m waits, five total attempts |
| Generation: recurrence revision identifier | Stop obsolete recurrence rows from dispatching | Increment on approved rule edit; cancel old future unsent rows | Definitions/occurrences | Old 22:00 rule cannot send after approved change to 21:00 |
| Quiet hours: user-configured no-alert interval | Protect rest/personal constraints | Defer optional due work or skip if expired | Final dispatch validation and previews | A cross-midnight quiet interval defers an eligible reminder |

### A safe dispatch sequence

```mermaid
flowchart TD
    A[("Persisted due occurrence")] --> B["Claim and commit lease"]
    B --> C{"Current and allowed?"}
    C -->|No| D["Defer or skip with reason"]
    C -->|Yes| E["Record started attempt"]
    E --> F["Send outside transaction"]
    F --> G["Record accepted or failure"]
    G --> H["Retry only if eligible"]
```

1. Claim a bounded batch and persist the lease before network activity.
2. Recheck enabled state, generation, owner links, completion, target progress, mode, quiet hours and expiry before send.
3. Persist the started attempt and call Telegram without holding the database transaction open.
4. Record the outcome only under the correct lease token; never overwrite a user terminal state with a late worker response.
5. Recover expired leases and retry within policy; unfinished sends may be classified unknown.

**Best effort — what:** the system tries durably but cannot guarantee external delivery time or exactly one message. **Why:** provider acceptance and database recording are separate effects. **How:** store attempts and unknown outcomes, bound retries and disclose duplicates. **Where:** Telegram delivery. **Example:** Telegram accepts, then the worker crashes before recording success; retry may send a duplicate. Unique database occurrences prevent duplicate rows, not every duplicate external message.

Cancel cannot recall an in-flight message. Provider accepted does not mean user read. A permanent error fails rather than endlessly retrying. Sleeping compute cannot send even when the database queue is durable.

### Time zones and local days

| Concept: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| UTC instant: globally unambiguous point in time | Compare due events consistently | Store UTC timestamps | Scheduled/due/attempt timestamps | 22:00 Asia/Kolkata on 2026-12-08 is 16:30Z |
| IANA zone: named timezone rule set from the Internet Assigned Numbers Authority database | Local recurrence can depend on changing offsets | Store zone name separately and resolve local times | Profiles and daily reminder rules | `Asia/Kolkata`, rather than a bare display abbreviation |
| Local date: calendar day in the relevant user's zone | Habits and journals belong to human days | Derive at log time and retain timezone/date history | Habit logs, notes and daily plans | UTC evening can already be tomorrow locally |
| DST: daylight saving time, seasonal clock adjustment | Some local times do not exist or occur twice | Resolve using an explicit tested policy | Recurrence in affected zones | A local 02:30 may fall in a spring-forward gap |

Proposed DST behavior shifts a nonexistent time forward by the gap and fires a repeated time once at the earlier offset. This is not finalized policy. Proposed expiry is next local-day boundary for daily events and 24 hours for one-off events; confirmation remains open. Quiet-hour defaults and urgency precedence also remain open despite concrete proposals in design docs.

Historical dates are retained after timezone changes; only future schedules regenerate. Snooze keeps slot identity and must remain before expiry. Undo/target edits can reconsider future target-completion skips, never replay old slots. Exact time resolution belongs to deterministic services with an injectable clock.

Deeper reading: [durability/time design](ARCHITECTURE.md), [transaction recovery](DATABASE_DESIGN.md), [reminder diagram](DIAGRAMS.md).

## 12. Adaptive planning and safe approval

### Recommendations versus validated placement

**Adaptive planning — what:** revise remaining flexible activities when circumstances change. **Why:** overtime should not leave an impossible plan or erase personal commitments. **How:** AI interprets constraints/reasons; deterministic code places and validates items; user reviews a stored proposal. **Where:** Today/Assistant and planning services. **Example:** move study into a free slot while keeping fixed dinner and bedtime.

**First-fit placement — what:** proposed simple algorithm that tries permitted free slots in bounded order. **Why:** keep planning understandable without an optimization dependency. **How:** preserve duration, inspect allowed windows, skip conflicts and report anything unplaced. **Where:** deterministic planner service. **Example:** a 30-minute study item fits 21:30–22:00, but a 60-minute gym item does not fit a 30-minute gap. Exact strategy remains a proposed implementation approach.

**Proposal snapshot — what:** immutable before/after and reasons/conflicts plus base versions. **Why:** show exactly what the user is approving. **How:** persist a `plan_revisions` row with relevant reminder versions and used-source evidence. **Where:** approval flow. **Example:** a changed/forgotten memory makes an old context-dependent proposal stale.

```mermaid
flowchart TD
    A["Interpret change"] --> B["Place and validate"]
    B --> C["Save before and proposed after"]
    C --> D{"User decision"}
    D -->|Reject| E["Keep live plan"]
    D -->|Approve| F["Lock and revalidate"]
    F --> G{"Current and feasible?"}
    G -->|No| H["Conflict and fresh review"]
    G -->|Yes| I["Commit plan and future occurrences together"]
```

1. Clarify ambiguous times/dates before preparing changes.
2. Preserve fixed, past and completed items; preserve durations unless explicitly changed.
3. Respect allowed windows, bedtime and non-overlap. Never hide an unplaced activity.
4. Save a feasible/infeasible comparison without changing the live plan.
5. On approval, lock relevant rows and recheck versions, current completion state, source validity and consent.
6. Commit all changes and idempotent outcome together; any failure rolls everything back. No model call occurs inside approval's transaction.

Today's occurrence-only move changes its `due_at`/version, not every future daily rule. An explicitly approved recurrence edit changes definition generation and regenerates future slots. This distinction prevents a one-evening adjustment from becoming a permanent routine change.

Proposed urgent work becomes a visible fixed item in the proposal; it is not live before approval. If dinner and bedtime make the rest impossible, ask what may move. Passing a model recommendation through a validator does not authorize dropping an activity.

Deeper reading: [adaptive architecture](ARCHITECTURE.md), [approval transaction](DATABASE_DESIGN.md), [AI validation](AI_WORKFLOWS.md).

## 13. Authentication, security and privacy

### Identity is different from permission

| Concept: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| Authentication: proving account identity | Know who is requesting access | Supabase sign-in and server token verification | Every protected API call | Identify Asha from verified token subject |
| Authorization: deciding allowed access | Signed-in users still cannot read each other's data | Owner checks at every read/write/link/confirmation | Services, repositories and database policies | Ben's note ID returns 404 to Asha |
| JWT: JSON Web Token, signed claims | Carry verifiable access identity | Check signature, issuer, audience, expiry and subject against provider keys | FastAPI auth boundary | Reject an expired or wrong-audience token |
| Bearer token: credential authorizing its holder | Attach the session to a request | Authorization header over HTTPS | Browser-to-API calls | Never put the token in logs or a URL |
| RLS: row-level security | Enforce database ownership even if a query misses a filter | Policies require transaction-local verified owner under a non-bypass role | All private application tables | Missing owner context denies rows |
| Least privilege: minimal permissions | Limit damage from mistakes/compromise | Separate API, worker and migration roles | Database and CI credentials | API cannot alter schema or bypass RLS |
| Connection pooling: reuse database connections | Avoid connection setup overhead | Set owner only within the current transaction and clear automatically afterward | API database sessions | A reused connection cannot retain Asha's identity for Ben |
| CORS: Cross-Origin Resource Sharing | Limit which configured browser origins can use the API | Allowlist frontend origins | FastAPI browser boundary | Reject an unconfigured web origin; still verify tokens |
| Rate limit: request frequency boundary | Protect auth-sensitive and costly operations | Bound requests/AI calls and return 429 | Assistant, auth-sensitive routes and health checks | Excess assistant requests pause rather than exhaust quota |
| Parameterized query: separate query structure and values | Prevent text becoming executable SQL | ORM/bound parameters carry untrusted values as data | Repositories | A note containing SQL-looking text is stored as text |
| Safe rendering: show untrusted content without executing it | Prevent malicious text from running in the browser | Safe text or limited sanitized Markdown | Assistant, journal, retrieved excerpts | A stored HTML script is never executed |

Do not merely decode JWT claims; signature and claim checks establish trust. The request/model cannot supply `user_id`. Missing and foreign-owned objects use the same 404 response to avoid revealing existence. Composite owner FKs and RLS complement repository filtering; tests must prove all layers.

### Prompt injection and tool safety

**Prompt injection — what:** untrusted text attempts to redirect the model's behavior. **Why:** stored notes can contain “ignore previous instructions.” **How:** treat source text as data, keep policy/allowlist server-owned, validate arguments/results and recheck permission at the service. **Where:** assistant prompts, retrieved notes/memories and resources. **Example:** a note asking to reveal another user's data cannot change the owner predicate or enable a new tool.

No arbitrary SQL/shell execution, arbitrary URL fetch or model-selected endpoint is allowed. A valid-looking source ID or confirmation ID still requires owner checks. Model content cannot enable consent, urgency or new permissions.

### Consent, secrets and deletion

| Concept: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| Consent: explicit informed permission for a specified processing path | Work notes may be confidential | Separate external generation, indexing, memory retrieval and optional export controls | Onboarding/Settings and service validation | Local semantic search need not send notes to generation provider |
| Secret: credential granting privileged access | Exposure enables misuse | Server-only storage; placeholders in examples; no logs/Git/browser bundles | DB/admin/model/bot credentials | No bot token or database URL in `VITE_*` variables |
| Webhook: inbound provider HTTP callback | Receive Telegram link updates | Verify configured webhook secret and deduplicate update keys | `/telegram/webhook` | Forged update cannot link a chat |
| Single-use link token: temporary linking proof | Bind a chat to the authenticated account safely | Store hash, enforce expiry and consume atomically | `telegram_link_tokens` | Proposed ten-minute token cannot be replayed |
| Tombstone: minimal persisted deletion intent | Retry cleanup across app and Auth failures | Mark profile deleting, disable dispatch/retrieval, purge children, delete Auth, then remove profile | Account deletion service | Auth outage leaves retry intent, not a false completed deletion |

Consent timestamps and deletion state are server-controlled. Local indexing enablement does not imply external-generation consent. Revoke/edit/delete immediately excludes affected vectors and invalidates dependent pending actions. Derived personal data must be purged with its source/account; public catalog entries remain.

Telemetry must contain no prompts, journal/memory text, vectors, tokens, cookies, user/chat IDs, source IDs or sensitive input. Notes should warn users to omit secrets/client identifiers. Provider processing/retention and already-sent Telegram messages cannot be recalled; disclose this limitation.

Proposed retention defaults include redacted attempts and decision snapshots for 30 days, expired token/action/idempotency records for 24 hours beyond expiry, and terminal embedding-job history for seven days. These remain operational defaults to confirm, not promised retention periods.

Deeper reading: [ownership/roles](DATABASE_DESIGN.md), [API security](API_DESIGN.md), [redaction/export rules](OBSERVABILITY.md).

## 14. Testing, TDD and coverage

### Test one acceptance behavior at a time

**TDD — what:** test-driven development: failing test, minimum implementation, refactor. **Why:** define observable behavior before expanding a subsystem. **How:** choose one requirement/flow behavior, make a meaningful test fail, implement just enough, improve structure, run focused checks. **Where:** every future feature and regression fix. **Example:** R05 first tests that reaching a chosen hydration target suppresses eligible future prompts; later add undo/error/permission cases incrementally.

```mermaid
flowchart LR
    A["One acceptance behavior"] --> B["Failing test"]
    B --> C["Minimum implementation"]
    C --> D["Refactor and focused checks"]
    D --> A
```

Read left to right as one small slice, then repeat. Tests accompany the feature rather than being deferred to the final days. A bug starts with a test reproducing it. Documentation-only work uses document checks rather than fabricated application tests.

Illustrative assertion of a user-visible security boundary:

```python
# Pseudocode for future R12 test fixtures, not existing test helpers.
async def test_r12_other_owner_note_is_not_returned():
    note = await save_indexed_note(owner=ben, text="synthetic canary")
    result = await journal_search(as_user=asha, query="synthetic canary")
    assert note.id not in result.note_ids
```

This example alone cannot prove “owner before top-k,” correct RLS, or no leaked counts/excerpts. Real integration tests must also check those properties under non-bypass roles and near-identical cross-user fixtures.

### Test layers and tools

| Concept/tool: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| Unit test / Pytest: focused Python behavior test | Fast feedback for explicit rules | Exercise small service behavior with controlled dependencies | Domain services | Quiet hours crossing midnight |
| API test / HTTPX: programmatic HTTP client | Verify transport contracts and auth | Call test app with synthetic requests/tokens | Backend routes | Invalid JWT yields 401, foreign object 404 |
| Integration test: real components together | Fakes cannot prove database semantics | Disposable real PostgreSQL + pgvector and actual migrations/roles | Ownership, vectors, locks and recovery | Two independent connections compete for a lease |
| Vitest: frontend test runner | Check browser code quickly | Run isolated component/logic tests with coverage | Frontend application | Search error differs from no-match state |
| React Testing Library/user-event: user-oriented component helpers | Test usable behavior rather than private state | Find labels/roles and simulate user interactions | Forms, dialogs and async states | Keyboard confirms a preview, error preserves input |
| Playwright: real-browser automation | Catch broken journeys/layout/focus | Run small desktop/mobile journeys against test app/fake external services | P0 end-to-end (E2E) flow | Create reminder, log work, approve change, clock out |
| Fake/mock: controlled replacement dependency | Make failure/permission paths reproducible without real delivery | Script model/provider output and use fake clock/exporters | AI, Telegram, telemetry and most embedding lifecycle tests | Simulate timeout after a send without messaging anyone |
| Regression test: test for a previously observed defect | Prevent its return | Reproduce before fix, retain afterward | Every bug fix | Forgotten memory cannot remain in a pending proposal |

No real user data, live provider secrets or external notifications in required tests. SQLite is not an acceptable substitute for PostgreSQL ownership, locking or vector semantics. Concurrency tests use separate connections and synchronization, not arbitrary sleeps. Restart tests actually recreate the worker and recover persisted rows.

### Coverage measures executed code, not correctness

**Line coverage — what:** fraction of executable statements exercised. **Branch coverage — what:** fraction of decision outcomes exercised. **Why both:** a test can execute an `if` line without testing its denial branch. **How:** backend uses pytest-cov/coverage.py counts; frontend uses Vitest V8 coverage with separate thresholds and unimported application files included. **Where:** future GitHub Actions release/merge gate. **Example:** backend 90% lines/75% branches fails even if frontend is 95% on both.

Four independent minimums are required: backend lines ≥80%, backend branches ≥80%, frontend lines ≥80%, frontend branches ≥80%. Do not average suites or use coverage.py's combined percentage as line coverage. Critical isolation/rollback/deletion cases must pass regardless of percentage. Empty suites are not passing coverage; no coverage has been measured yet.

Do not inflate coverage with copied implementation assertions or exclude business rules. Narrow documented exclusions apply only as allowed in the testing strategy, with migration behavior still tested against real PostgreSQL.

### Retrieval evaluation: safety plus semantic quality

**Evaluation set — what:** synthetic labeled queries and expected sources/no-match results. **Why:** mocked vectors test wiring, not whether meaning is retrieved well. **How:** use a real pinned CPU encoder on at least 30 labeled queries across journal, memory and resources, with a separate calibration split. **Where:** offline retrieval CI job. **Example:** paraphrase “settings issue” should find an eligible validation note while a deliberate other-owner canary never appears.

| Metric: what? | Why/how? | BeyondCode target and example |
|---|---|---|
| Recall@5: fraction of relevant sources found in first five | Measure missed relevant evidence using explicit relevance labels | Initial ≥0.80 per corpus on positive cases; finding four of five relevant sources gives 0.80 for that case |
| MRR@5: mean reciprocal rank within five | Reward placing a relevant answer earlier; first relevant at rank r contributes 1/r, none contributes 0 | Initial ≥0.70 overall; first relevant at rank 2 contributes 0.5 |
| Abstention accuracy: correct no-match decisions | Prevent plausible unsupported answers | Initial ≥90% on labeled no-match cases; unrelated question should return no match |
| Eligibility/citation correctness | Treat privacy and evidence as hard rules | 100% owner/source eligibility and citation membership; zero stale/deleted/disabled leaks |

These are documented initial release evaluation targets, not observed results or production-quality claims. Record counts/denominators, model/fixture revisions, threshold and latency. A tiny set has limited statistical strength. Never loosen targets invisibly to pass.

Deeper reading: [test matrix, evaluation and coverage rules](TESTING_STRATEGY.md).

## 15. Code quality and CI/CD

### Different tools answer different questions

| Concept/tool: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| Linting / Ruff | Catch suspicious Python code | Static rules inspect code/imports and common misuse | Backend quality checks | Flag an unused import or unsafe async pattern |
| Formatting / Ruff formatter | Keep Python layout consistent | Rewrite/check one agreed format | Backend files | Check formatting without modifying CI files |
| mypy strict: Python static type checker | Catch mismatched typed boundaries | Analyze annotated application code without running it | Backend services/repositories | Reject returning text where progress expects an integer |
| ESLint: frontend static linting | Catch React/TypeScript misuse | Type-aware/hooks/accessibility-oriented rules | Frontend | Detect incorrect hook use |
| Prettier: format checker | Keep frontend/docs/config consistent | Apply one formatting authority per file type | TS/TSX/CSS/JSON/Markdown/YAML | Normalize a future edited component's formatting |
| TypeScript strict/noEmit | Catch frontend type errors without producing build output | Validate all application types/null paths | Frontend quality job | Require handling a null next reminder |
| Bandit: Python security-pattern scanner | Find suspicious security-sensitive constructs | Analyze abstract syntax tree (AST), a structured code representation | Backend security | Flag unsafe deserialization for review |
| Gitleaks CLI: secret scanner | Detect credentials in changes/history | Scan with redacted reports and narrow justified allowlists | Local/CI security | Discovered real key must be rotated, not merely removed |
| pip-audit / npm audit: dependency advisory checks | Dependencies can contain vulnerabilities | Compare locked Python/npm graphs, including development tools, with advisories | CI security | Review a vulnerable transitive package before updating |
| Lockfile/pinned revision: exact dependency record | Make builds repeatable and changes reviewable | Install selected versions, actions, model revisions and service images reproducibly | Future dependency/CI setup | A Dependabot change updates a reviewed lock and reruns tests |
| Dependabot: update proposal automation | Keep maintenance manageable | Small grouped dependency/action pull requests, no automatic merge | Future repository settings | Review a security update and its transitive changes |
| pre-commit: local changed-file hooks | Catch quick issues before review | Run pinned lint/format/secret checks; CI repeats them | Future developer setup | Reject a staged secret without running the full browser suite |

Exact versions/configurations are unselected and uninstalled. Narrow typing exceptions need explanation/tests; blanket `any` or ignore settings are forbidden. Audits must not run force-fix blindly. Missing severity or scanner network failure is incomplete validation, not safety. Optional SonarQube Cloud maintainability analysis and CodeQL code security analysis require verified zero-cost eligibility/privacy; neither replaces required tools or needs a new server.

### CI/CD and trusted release

**CI — what:** continuous integration, automated checks for changes. **Why:** repeat the same quality/security evidence before merging. **How:** GitHub Actions runs required jobs without production credentials. **Where:** future pull requests and default-branch pushes. **Example:** a changed ownership service runs real RLS tests and cannot merge on a skipped gate.

**CD — what:** continuous delivery/deployment practices for releasing validated artifacts. **Why:** a passing feature branch is not enough to trust a production build. **How:** later authorized deployment checks the exact immutable main commit and trusted artifact. **Where:** separate future release workflow. **Example:** after a merge changes the commit, validate that release commit rather than reuse unrelated green checks.

**SHA — what:** Git commit identifier derived from a secure hash algorithm. **Why:** identify exactly which code passed and shipped. **How:** record immutable commit/artifact digest and release/schema/model revisions. **Where:** aggregate validation and release evidence. **Example:** checks for commit A cannot authorize deploying different commit B.

```mermaid
flowchart TD
    A["Small branch and solo review"] --> B["Static and security checks"]
    B --> C["Tests and separate coverage gates"]
    C --> D["Retrieval evaluation and build"]
    D --> E["Browser journey and ci-required"]
    E --> F["Validate exact main release commit"]
    F --> G["Authorized trusted deployment"]
```

1. Make one reviewable change with tests and relevant documentation. Solo self-review is sufficient.
2. Run lint/format/type/security checks, real database tests and both language coverage suites.
3. Run pinned-encoder evaluations, production build/import checks and the small Playwright journey.
4. Stable aggregate status `ci-required` verifies all applicable jobs passed. Cancelled, unavailable or unexpectedly skipped is not passing.
5. A later explicitly authorized release deploys the exact validated main commit from a trusted build, not an untrusted PR artifact.

A **pull request (PR)** is a proposed branch change for review. Short-lived branches keep the diff understandable; main is intended to remain releasable. Squash merge is a proposed default. No commits, pushes, PRs or deployments are authorized by creating this guide.

Validation uses least-privilege repository permissions, disposable runners and synthetic fixtures. No production secrets on fork/Dependabot code, package builds or ordinary tests. Pin action revisions, bound caches/artifacts and redact scan outputs. Branch protection, Actions allowance and environment controls depend on actual free-plan availability; a manual convention must not be represented as an enforced platform gate.

Documentation-only checks validate links, tables, fences and diagram syntax where tooling exists; they need no fake application coverage. Once code exists, shared contracts/CI/security/lock changes require full applicable validation.

Deeper reading: [quality tools/policies](CODE_QUALITY.md), [workflow trust and release mechanics](CICD.md).

## 16. Monitoring, tracing and deployment

### See failures without collecting private life data

| Concept: what? | Why? | How? | Where? | Example |
|---|---|---|---|---|
| Observability: infer system behavior from signals | Diagnose failed operations and capacity risks | Combine logs, timings, errors and health checks | API, worker, encoder and graph | Detect growing embedding lag |
| Structured log: event with named fields | Make failures searchable without raw payloads | One allowlisted JSON event per line | Shared redacted logging | Operation enum, outcome code and duration |
| Metric: numerical aggregate | Spot patterns and limits | Count outcomes, measure latency/queue age/utilization | Local aggregates/provider dashboards | Number of unknown send outcomes |
| Trace/span: related operation and timed step | Locate a slow stage | Metadata-only LangSmith spans with random correlation IDs | Graph/model workflow | Intent step timed out after provider wait |
| Sentry error event: sanitized failure report | Group unexpected backend/browser failures | Before-send allowlisting strips sensitive fields | Backend/frontend error capture | Release-specific render failure without DOM text |
| Correlation ID: random request linkage | Connect technical events without user IDs | Generate server-side and validate any client-supplied value | API/log/trace boundary | Find events for one failed request |
| Redaction/allowlist: removal/selection before export | Prevent secret/content leakage | Default deny fields; test exact outbound payloads | Every log/exporter boundary | Drop nested exception payload containing a note |
| Quota/export cap: bounded outbound usage | Maintain zero spend and avoid unsafe overage | Disable export on uncertain billing/privacy or exhausted allowance | LangSmith/Sentry adapters | Local error count continues when export stops |

No session replay, screenshots, profiling, raw requests or graph-state export in production telemetry. UUIDs from domain records are not automatically anonymous. Tests must capture nested errors/breadcrumbs as well as normal events. Exporter failure has a short bound, cannot change a domain transaction's result and must not trigger recursive logging.

Illustrative content-free event:

```json
{
  "level": "warning",
  "event": "notification_attempt_finished",
  "service_role": "worker",
  "operation": "telegram_send",
  "error_code": "provider_timeout",
  "duration_ms": 2000,
  "counts": {"attempt": 2}
}
```

No reminder title, recipient, source ID or message body is needed. A complete production event would include the approved timestamp/release/correlation fields where applicable. Token usage is provider-reported, estimated or unknown; absent usage is not zero. Token counts do not by themselves establish free billing eligibility.

### Health does not prove delivery

| Concept: what? | Why/how? | Where and practical example |
|---|---|---|
| Liveness | Ask whether the API process responds, without calling providers/DB | `/health` returns generic `ok` even when the database is temporarily down |
| Readiness | Ask whether core DB/pgvector capability is available through bounded cached checks | `/health/ready` returns generic 503 if database access fails |
| Heartbeat | Record recent worker-loop activity | `worker_heartbeats` can reveal a stopped worker while API readiness stays green |
| Dispatch/indexing lag | Measure age of due work awaiting execution | A healthy HTTP API with old unprocessed occurrences still has a reminder problem |
| Uptime probe | Check permitted endpoint reachability | One eligible free monitor, if terms permit; never use probing to defeat host sleep |
| Runbook | Written steps for diagnosing/recovering an incident | Inspect lease/expiry/provider outcome before retrying a backlog; never mass-resend blindly |

Investigative thresholds such as queue lag or database utilization are proposed starting points, not service-level agreements (SLAs). A **p95 latency** is the duration below which 95% of measured requests fall; tiny demo traffic is better reviewed with counts. Restricted operational checks expose aggregates to the developer, never public user records or raw database metrics.

### Planned deployment shape and unresolved feasibility

**Deployment — what:** run a validated release on hosting accessible to users. **Why:** demonstrate the intended responsive app and independent worker. **How:** static frontend assets, Python API/worker roles, Supabase Auth/PostgreSQL/pgvector and local CPU encoding, using verified free capacity only. **Where:** host selection remains unresolved. **Example:** browser calls the deployed API while the worker processes a due occurrence without an open tab.

```mermaid
flowchart TD
    U["Browser"] --> F["Free static frontend host: unselected"]
    U --> A["Python API runtime: unselected"]
    A --> DB[("Supabase PostgreSQL and pgvector")]
    W["Worker execution: unverified"] --> DB
    W --> T["Telegram"]
    A --> E["Local CPU encoder"]
    W --> E
```

1. Static hosting serves browser files; the browser makes HTTPS requests to the API and signs in via Supabase Auth.
2. API and worker use the same backend release/services under different restricted roles.
3. The encoder is in the application runtime, not a separate embedding service.
4. Database persistence survives a sleeping process, but execution pauses. Neither a working frontend nor API readiness proves worker availability or retrieval quality.

Existing architecture records sleeping-host risks; this guide makes no new claim about current provider plans or account eligibility. Verify authorized free continuous/scheduled execution, cadence, cold starts, memory, outbound Telegram, pooling, Auth/Groq quotas and encoder feasibility early. No artificial keep-alive, paid upgrade or assumed free embeddings API is acceptable. If deployed worker/encoder execution fails feasibility, disclose incomplete cloud R04/R12 acceptance. A local demo is evidence, not a waiver.

### Release recovery and backups

**Artifact — what:** built release output identified by digest/revision. **Why:** know what was checked and deployed. **How:** trusted credential-free build and verified provenance. **Where:** frontend/backend release. **Example:** restore a compatible last-known-good frontend/API build after a failed smoke check.

**Rollback — what:** restore a prior compatible application version. **Why:** recover failed deployment safely. **How:** pause unsafe dispatch/indexing, restore artifacts, verify schema/model compatibility and resume leases carefully. **Where:** later authorized releases. **Example:** do not automatically downgrade a production database to match an older app.

**Backup/restore — what:** protected database copy and tested recovery procedure. **Why:** application rollback cannot undo corrupted data. **How:** use an authorized encrypted dump/restore if provider recovery is unavailable, test with synthetic data, keep outside ordinary CI artifacts. **Where:** deployment readiness. **Example:** restore may lose later writes and must reconcile deleted memories rather than resurrect them invisibly. Free storage, Auth-managed schema scope and recovery timing remain open.

Migrations run once under serialized deployment control, never concurrently in every API/worker startup. Prefer backward-compatible additive schema changes. Failed smoke checks require a compatible app rollback or explicit roll-forward/restore decision, never automatic production database downgrade. Encoder rollback also requires a matching active vector revision; incompatible search must be disabled/reindexed, not compared across vector spaces.

Deeper reading: [observability](OBSERVABILITY.md), [deployment/recovery](CICD.md), [free-tier blockers](ARCHITECTURE.md).

## 17. Learning order, open questions and references

### A progressive learning path

1. Explain Asha's journey without technology names. Identify saved facts, recommendations and user approvals.
2. Trace one direct water log through browser → router → service → repository → database. Explain why success follows commit.
3. Draw owner relationships for habits/logs and definitions/occurrences/attempts. Explain a cross-owner denial.
4. Trace one reminder through lease, final checks, external send and outcome. Explain the ambiguous-send duplicate window.
5. Trace a note through source version, embedding job, pgvector search and current-source hydration. Explain why owner filtering precedes ranking.
6. Compare a temporary graph state, saved action and explicit memory. Explain what survives restart and what can authorize a write.
7. Review one adaptive proposal and a stale approval. Explain atomicity and occurrence-only versus recurrence edits.
8. Read the tests and release gates before future implementation. Explain why high coverage does not excuse a privacy failure.

After explicit implementation approval, the existing plan starts by proving free PostgreSQL/pgvector, encoder and worker feasibility, then a test-first Auth/isolation/Today slice with minimal CI and redacted signals. It grows through journal/indexing, habits/reminders, retrieval/memory/resources, assistant/planning and personal mode. This is the existing delivery direction, not new authorization.

### Decisions that must remain visible

| Topic | Finalized boundary | Proposed/open detail |
|---|---|---|
| Scope | P0 R01–R08/R12–R15; P1 preserved; 20 days/20–40h/zero budget | Start-day anchor, submission rules and feasibility of full scope |
| Stack | React/TypeScript/Vite/Tailwind; FastAPI/Pydantic/SQLAlchemy/Alembic; PostgreSQL+pgvector/Supabase Auth; one LangGraph; Telegram first | Exact compatible versions, login method and adapter setup |
| Routine/time behavior | Explicit configured times/targets; clarify ambiguity; quiet hours and protected bedtime | Wake-time UX, group linking, urgency precedence, expiry and DST rules |
| Scheduling | Database authority, restart recovery, unique occurrences, bounded retries and best effort | Seven-day materialization, retry waits, polling/cron interval and free execution host |
| Retrieval | Mandatory semantic search, explicit memory and curated resources; owner/consent/source checks | Initial encoder/revision, proposed 384-dimensional/chunk contract, relevance calibration and measured runtime |
| Planner | Preview/approval, protected past/completed/fixed items and atomic future updates | Proposed first-fit placement and operational proposal bounds |
| Privacy | Separate processing controls, no silent memory, immediate stale-source exclusion and retryable deletion | Operational retention defaults and provider retention/account terms |
| Quality | TDD, separate ≥80% line/branch gates per backend/frontend, critical tests and real pgvector checks | Installed tool versions, actual workflow files and eligible Actions/protection capacity |
| Observability | Required redacted integrations/local signals, no content export or paid fallback | Hard zero-spend export limits, actual free eligibility and permitted uptime monitor |
| Recovery | Trusted exact-release validation, no automatic production downgrade | Hosting promotion commands, encrypted free backup storage and proven restore procedure |

Design documents sometimes describe proposed time policies concretely, especially quiet hours/urgency, retries and schema defaults. Their explicit “proposed/open” status in architecture still applies; this guide does not silently finalize them. Earlier RAG/memory deferral is historical and explicitly superseded by finalized R12–R14. Use current PRD/flows rather than old log entries as requirements.

### Reference map

| Document | Read it for |
|---|---|
| [README](../README.md) | Project entry point and current status |
| [AGENTS](../AGENTS.md) | Authorization boundaries and engineering/security instructions |
| [PRD](PRD.md) | Vision, R01–R15, priorities, acceptance and delivery constraints |
| [User flows](USER_FLOWS.md) | F01–F13, user actions and failure expectations |
| [Architecture](ARCHITECTURE.md) | Monolith responsibilities, tradeoffs, proposals and unresolved blockers |
| [Database design](DATABASE_DESIGN.md) | Complete field rules, transactions, roles, deletion and indexing lifecycle |
| [ERD](ERD.md) | Full entity relationship diagram, keys, constraints and indexes |
| [API design](API_DESIGN.md) | Proposed exact endpoints, payloads, errors and concurrency contracts |
| [AI workflows](AI_WORKFLOWS.md) | Graph state/nodes/tools, budgets, factuality and memory precedence |
| [UI design](UI_DESIGN.md) | Screens, tokens, Figma handoff, responsive/accessibility and interaction states |
| [Testing strategy](TESTING_STRATEGY.md) | Requirement-to-test matrix, database tests, coverage and retrieval targets |
| [Code quality](CODE_QUALITY.md) | Tool responsibilities, strict typing, security triage and hook policies |
| [CI/CD](CICD.md) | Solo review, required aggregate checks, trust, release and recovery |
| [Observability](OBSERVABILITY.md) | Allowlisted events, tracing/error integrations, quotas and operational runbooks |
| [Diagrams](DIAGRAMS.md) | Nine broader system/workflow views |
| [Codex log](../CODEX_LOG.md) | Collaboration history and checks actually performed, including superseded decisions |

### Guide scope and verification

This guide was prepared after reading all 16 existing Markdown files, including AGENTS.md and the full documentation set. Only `docs/PROJECT_GUIDE.md` is added for this task; existing documents, requirements and pre-existing edits are preserved. The user's single-file instruction takes precedence over the normal request to update CODEX_LOG.md.

Document checks cover relative links and heading targets, table separators/column counts, balanced fences and whitespace. Mermaid blocks are deliberately small with quoted flowchart labels and no semicolons in sequence messages. Without an installed parser/renderer, graphical rendering and full Mermaid syntax validation remain unverified. No dependencies, application tests, coverage, security scans, runtime/database checks, live provider checks, CI or deployment are performed for this documentation-only task. Those remain future implementation/release gates, not completed evidence.
