# BeyondCode evidence pack

**Build your career. Live your life.** Overtime often makes a previously sensible evening plan impossible. BeyondCode keeps recorded work separate from suggestions and asks for approval before shifting activities or linked alerts.

Start with the [runnable setup](../../README.md), [walkthrough](demo.md), [requirement register](matrix.md), [original submission prompt](submission-request.txt) and [session log](../../CODEX_LOG.md).

## Lifecycle and provenance

| Stage | Repository evidence | What to inspect |
| --- | --- | --- |
| Requirements | 1dc5a8f and [PRD](../PRD.md) | Scope, privacy, explicit confirmation |
| Design | f15a5fe and [flows](../USER_FLOWS.md) | Adaptive timeline and retrieval boundaries |
| Interface | 11d606e and b4c8da0 | Prototype screens and responsive diagnostics |
| Validation | 8cadeb8 and e43e187 | Quality tools and [CI](../../.github/workflows/ci.yml) |
| API | f79eb92 and f3ef90b | Foundation, asymmetric token verification and owner RLS |
| Incoming work | Uncommitted when this session began | [Durable worker and core APIs](../CORE_BACKEND.md) |
| Integration | [Connected UI](../../frontend/src/Connected.tsx) and [planner](../../backend/app/modules/adaptive.py) | Approval, personal mode and persistence |
| Retrieval | [Search](../../backend/app/modules/search.py) and [evaluation](../../backend/tests/test_search.py) | CPU embeddings, authorization, source invalidation |
| Delivery | [Isolated server](../../backend/tests/local_demo.py) and [browser journey](../../frontend/scripts/sandbox.mjs) | Real database and synthetic identity |

## Decisions and debugging

The API and worker share services. The demo creates an isolated database, restricted roles and a temporary signing key. The test signer exists only in the test harness. A five-minute token limits each session. The sandbox never starts a delivery worker.

The planner shifts activities forward in schedule order. It preserves durations, stops at bedtime and refuses a conflicting fixed activity. A ten-minute revision stores both snapshots, preference and plan versions, and linked occurrence versions. A profile lock serializes writes. A stale decision cannot partially update the calendar.

The local encoder uses the [MiniLM repository](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) at revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41. The installed tokenizer required compiling the configuration before encoding. The installer verifies both hashes and a 384-dimensional inference. A bounded request indexes up to eight missing sources, with inference outside transactions, then checks consent and versions again before publishing. An edit trigger removes stale derived data. Public vectors are reproducible with `python -m scripts.catalog` using the [Python tutorial](https://docs.python.org/3/tutorial/) and [PostgreSQL tutorial](https://www.postgresql.org/docs/current/tutorial.html). Private ranking materializes eligible sources before cosine ranking and deduplication.

Docker returned engine errors, so testing used existing native PostgreSQL 16.2 binaries and pgvector. Slow startup initially caused connection refusal and a 503. A readiness check and a retry after installation completed enabled the browser run. The first reminder linkage test had required privileged SQL to create a link. It now exercises the user-facing preview and confirmation instead.

## Codex use and model discipline

Codex read the attached request and repository, inspected Git and package versions, edited multiple files, ran terminal checks, exercised PostgreSQL and Chromium, inspected screenshots, and checked provider documentation. No delegated agents. No model or effort switching control was available in this session.

| Work | Model | Effort and rationale |
| --- | --- | --- |
| Earlier commits | Unknown | No retrospective inference from commit style |
| Current development | GPT-6 based Codex | Actual effort unknown. Medium suggested for routine UI and docs, higher for isolation, concurrency and release review |
| Application generation | Operator-configured Groq model | Checked against account model listing at runtime. No live provider result claimed |
| Application retrieval | Pinned MiniLM CPU ONNX | Offline repeatable semantic evaluation |

## Review the interface

[Proposal](proposal.png) · [Dashboard](today.png) · [Mobile personal mode](personal.png) · [Semantic search](semantic.png). All screenshots use synthetic data.

## Local test record

Windows working tree, December 27. The results below are local observations. No hosted CI success is implied. [Coverage by source file](coverage.json) extracts the measured counters from coverage.py and V8 without local machine paths.

| Check | Outcome | Scope |
| --- | --- | --- |
| Pytest with PostgreSQL and pgvector | 72 passed | Includes fake provider, actual LangGraph, real MiniLM, owner and version isolation, approval and replay |
| Backend coverage | 2169 of 2296 lines (94.47%), 430 of 532 branches (80.83%) | Independent gates in scripts/check_coverage.py |
| Vitest | 27 passed across 15 files | Includes mocked Supabase rejection and assistant clarification, cancelled actions and confirmed writes |
| Frontend coverage | 526 of 612 lines (85.94%), 427 of 500 branches (85.40%) | Separate V8 thresholds, unchanged at 80% |
| Browser | Connected sandbox journey passed | Temporary signed session, real FastAPI, PostgreSQL and MiniLM, desktop and 390px mobile |
| Browser baseline | 10 prototype checks passed before connected UI changes | Separate from the database demo |
| Build | Production Vite bundle built | No live credentials |
| Backend quality | Ruff lint and formatting, strict mypy and Bandit passed | Local Python 3.14.11 |
| Dependency audit | pip-audit and npm audit found no known vulnerabilities | Lockfiles with AI and browser dependencies |
| Secret checks | Redacted Gitleaks history and rescanned candidate reported no leaks | The incoming environment example had a credential-like URL removed. Rotate if genuine. The public tokenizer SHA-256 triggered an initial heuristic finding and was independently verified |
| Documentation | 24 Markdown files checked | Relative links, table format and fences |

Reproduce with the [root instructions](../../README.md). The sandbox script uses a daytime browser timezone, starts a one-time reminder linked to a plan item, approves a shift, logs and undoes water, creates a journal entry, retrieves it semantically, saves and finds a memory, forgets it, opens the free resource search and exercises personal mode. A transient 503 while loading reminders required a fresh browser run. No real provider delivery, cloud worker, or hosted login was tested.

## Release decision

**Hold release.** The recorded percentages are from completed passing test runs. The later backend rerun after adding rollback coverage showed failures under concurrent local load. The latest prototype suite had nine passes and a navigation timeout before the desktop header assertions. A focused retry does not certify a complete run. Windows Prettier flagged four unchanged CRLF files, all four passed the same formatter with canonical LF input. Run all gates on the final commit before release. See the collaboration log for updates.

Local candidate only. No hosted run, public visibility, deployment or delivery guarantee is asserted. [Render free instances](https://render.com/docs/free) do not establish continuous background worker availability. [Supabase free allowances](https://supabase.com/pricing) include a limited database budget. Verify account eligibility, storage, cold start, worker uptime and recovery before deploying. No paid fallback. Cloud release still needs owner approval, final SHA checks, hosted smoke tests, and account configuration.
