# Acceptance register

Baseline at f3ef90b plus the incoming uncommitted core API. Status covers complete flows.

| ID | Expected | Found at audit | Gap at audit | Test target | Status |
| --- | --- | --- | --- | --- | --- |
| R01 | Sign in and configure | JWT and profile API | Browser auth | test_postgres_profiles | PARTIAL |
| R02 | Persisted Today | TodayService | Live dashboard | test_core_postgres | PARTIAL |
| R03 | Natural language tools | Scripted chat | Graph and provider | Assistant | MISSING |
| R04 | Durable alerts | Worker and previews | Live Telegram and browser | test_telegram_delivery | PARTIAL |
| R05 | Habits and water | Logs and suppression | Live controls | test_core_postgres | PARTIAL |
| R06 | Journal and summary | CRUD and summary | Live journal and search | test_core_postgres | PARTIAL |
| R07 | Approve revisions | Single item edits | Proposals and approval | test_adaptive | PARTIAL |
| R08 | Clock out | Mode endpoint | Browser connection | test_core_postgres | PARTIAL |
| R09 | Career | Prototype | Persistence | Growth | PARTIAL |
| R10 | Review | Prototype | Aggregation | Review | PARTIAL |
| R11 | Simulation | Isolated mock | Time simulation | prototype.spec | PARTIAL |
| R12 | Semantic notes | Vector schema | Encoder and retrieval | test_postgres_profiles | PARTIAL |
| R13 | Explicit memory | Schema | Save and recall | New integration needed | PARTIAL |
| R14 | Free resources | Schema | Catalog and ranking | New evaluation needed | PARTIAL |
| R15 | Quality and operations | CI and logs | Exporters and final gates | ci.yml | PARTIAL |

## Release review

The preceding table preserves the incoming audit. This table supersedes its status column for this local candidate. Verified means the specified local behavior was exercised, with synthetic identities and no live delivery.

| ID | Existing plus delivered behavior | Outstanding evidence or implementation | Tests and evidence | Status |
| --- | --- | --- | --- | --- |
| R01 | Browser SDK auth, onboarding, preference preview and save, server JWT | Live registration, refresh and logout, privacy and deletion lifecycle | Auth.test, test_auth, test_postgres_profiles, sandbox | PARTIAL |
| R02 | Current plan, reminder list, progress, notes and mode refresh after writes | Live account and large list pagination | sandbox.mjs and test_core_postgres | VERIFIED |
| R03 | Groq model listing, LangGraph extraction, typed validation, explicit clock and reminder day checks, clarification and UI confirmation | Live provider, multi-action parsing, durable dialogue and full tool tracing | test_assistant, test_chat | PARTIAL |
| R04 | Preview, confirm, repeat, cancel, snooze, dispatch, attempts, link and disconnect | Live webhook and delivery, full edit UI and wake-time clarification | test_core_postgres, test_telegram_delivery | PARTIAL |
| R05 | Configurable habits, target, serving, log, undo and suppression | Habit-linked reminder controls and general log history UI | test_core_postgres, Sandbox.test | PARTIAL |
| R06 | Note CRUD, summaries up to seven days, copy and semantic lookup | Previous-day source navigation and date-filtered semantic UI | test_search, test_core_postgres, browser | PARTIAL |
| R07 | Approval, rejection, fixed events, bedtime, stale guard, injected rollback, reminder movement | Live model proposal and more complex conflicts | test_adaptive, test_decisions, sandbox | PARTIAL |
| R08 | Clock-out, preference suggestion, resume, suppression | Live delivery remains outside the local test | test_core_postgres and personal.png | VERIFIED |
| R09 | Original design preview | Connected goals and milestones | Growth.test | PARTIAL |
| R10 | Original design preview | Connected weekly aggregation | Review component | PARTIAL |
| R11 | Temporary database, signed local identity, no real bot | Interactive time simulation | local_demo.py, sandbox.mjs | PARTIAL |
| R12 | Pinned MiniLM, normalized vectors, current owner filtering, invalidation on edit/delete | Date filtering, automatic background indexing and accurate per-note status | test_search, test_postgres_profiles | PARTIAL |
| R13 | Confirm, list, edit, forget, purge API, disable and local recall | Server-issued preview token, long-term restart evidence and recommendation use | test_decisions, test_search | PARTIAL |
| R14 | Two reviewed free sources, public vectors, stored URLs, semantic ranking | Broader no-match evaluation | test_search | VERIFIED |
| R15 | Independent gates, structured HTTP logs, CI model installation | Hosted run, safe external exporters, quotas and uptime verification | [Results](README.md) | PARTIAL |

## Proposal contract

POST /api/v1/plans/{date}/proposals accepts expected_plan_version and an explicit offset-aware busy_until for today. POST /api/v1/plan-proposals/{id}/decisions accepts decision and expected_plan_version. Both require an idempotency key. A fixed conflict, expired preview or stale schedule returns 409. No automatic skipping.
