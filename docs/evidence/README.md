# BeyondCode evidence pack

**Build your career. Live your life.** Overtime often makes a previously sensible evening plan impossible. BeyondCode keeps recorded work separate from suggestions and asks for approval before shifting activities or linked alerts.

Start with the [runnable setup](../../README.md), [walkthrough](demo.md), [requirement register](matrix.md), [original submission prompt](submission-request.txt), [session log](../../CODEX_LOG.md), and the [hackathon submission pack](submission/README.md).

## Judging guide

| Criterion | Marks | Evidence to inspect |
| --- | --- | --- |
| Lifecycle Coverage and Depth | 30 | Follow the commit trail below from requirements and flows through integration, regression tests and release checks. The [register](matrix.md) distinguishes partial requirements. |
| Codex Capability Use and Fit | 25 | [Request](submission-request.txt), [work log](../../CODEX_LOG.md), multi-file changes in 66a92ac and c698a24, failing schedule cases and the [Windows launcher](../../backend/scripts/native.ps1). |
| Model and Reasoning-Effort Discipline | 20 | Model provenance below, fixed encoder revision, deterministic scheduling checks and explicit limits on historical evidence. |
| Working Result and Engineering Craft | 15 | Run the [sandbox](../../README.md), inspect the [coverage counters](coverage.json), then compare the proposal and saved timeline screenshots. |
| Problem Worth Solving and Originality | 10 | A late work request collides with personal time. The user previews a feasible move, keeps fixed commitments and updates the linked reminder with one approval. |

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

### Final regression checks

Two earlier runs each had seven failures in changing tests. Connection attempts exceeded the three-second budget while Windows PostgreSQL was starting sessions. A readiness error and failed database requests followed. This identifies the observed failure path. The reason for fluctuating host latency was not independently measured. The disposable fixture requests a bounded 15-second loopback handshake. Hosted connections retain three seconds. The isolated rerun applied migrations, exercised restricted roles and downgraded the disposable database. The native build logged a missing timezone directory. This demo uses Python timezone conversion and does not establish PostgreSQL named-zone support.

Three [schedule regressions](../../backend/tests/test_assistant.py) failed before the fix. The graph now compares the requested time with the proposed clock and checks the reminder day and recurrence. Tests include a conflicting AM/PM, a missing date and recurrence, a different day, and ambiguous disruption times. Generation was simulated. The guard covers a limited English vocabulary.

The earlier browser timeout occurred during initial navigation. A subsequent Vite development server also missed startup. The prototype suite now previews a dedicated prebuilt bundle with a single worker. The production bundle is tested separately with the database harness. The first preview run passed eight tests. Minification changed #ffffff to #fff. The contrast helper had read a single channel, reporting 3.797 instead of a valid RGB comparison. It now expands shorthand, asserts three channels and applies the original 4.5 threshold. All ten cases passed with unchanged test deadlines.

Backend changes are in eab9d00 and browser changes in 1db3bbc. The verification directory was first installed from a clean source extraction. The final source was overlaid while retaining locked dependencies and model files. A separate fresh cluster was used for the connected browser run. The [demo script](demo.md) describes the tested controls. Its timing is a guide.

## Codex use and model discipline

Codex read the attached request and repository, inspected Git and package versions, edited multiple files, ran terminal checks, exercised PostgreSQL and Chromium, inspected screenshots, and checked provider documentation. No delegated agents. No model or effort switching control was available in this session.

| Work | Model | Effort and rationale |
| --- | --- | --- |
| Earlier commits | Unknown | No retrospective inference from commit style |
| Current development | GPT-6 based Codex | Actual reasoning effort was unavailable. No retrospective effort labels assigned |
| Application generation | Operator-configured Groq model | Checked against account model listing at runtime. No live provider result claimed |
| Application retrieval | Pinned MiniLM CPU ONNX | Offline repeatable semantic evaluation |

## Review the interface

[Proposal](proposal.png) · [Dashboard](today.png) · [Mobile personal mode](personal.png) · [Semantic search](semantic.png). All screenshots use synthetic data.

## Local test record

Native Windows release extraction, December 28. The results below are local observations. No hosted CI success is implied. [Coverage by source file](coverage.json) extracts the measured counters from coverage.py and V8 without local machine paths.

| Check | Outcome | Scope |
| --- | --- | --- |
| Pytest with PostgreSQL and pgvector | 84 passed | Includes fake provider, actual LangGraph, real MiniLM, owner and version isolation, approval and replay |
| Backend coverage | 2200 of 2326 lines (94.58%), 445 of 548 branches (81.20%) | Independent gates in scripts/check_coverage.py |
| Vitest | 28 passed across 15 files | Includes mocked Supabase restoration, refresh, logout and rejection and assistant clarification, cancelled actions and confirmed writes |
| Frontend coverage | 529 of 612 lines (86.43%), 430 of 500 branches (86.00%) | Separate V8 thresholds, unchanged at 80% |
| Browser | Connected sandbox journey passed | Temporary signed session, real FastAPI, PostgreSQL and MiniLM, desktop and 390px mobile |
| Browser baseline | 10 of 10 passed in 56.3 seconds on the final prototype build | Separate from the database demo |
| Build | Production Vite bundle built, TypeScript, ESLint and Prettier passed | No live credentials |
| Backend quality | Ruff lint and formatting, strict mypy and Bandit passed | Local Python 3.14.11 |
| Dependency audit | Previous pip-audit and npm audit found no known vulnerabilities | Lockfiles with AI and browser dependencies |
| Secret checks | Redacted Gitleaks history and rescanned candidate reported no leaks | The incoming environment example had a credential-like URL removed. Rotate if genuine. The public tokenizer SHA-256 triggered an initial heuristic finding and was independently verified |
| Documentation | 24 Markdown files checked | Relative links, table format and fences |

Reproduce with the [root instructions](../../README.md). The sandbox script uses a daytime browser timezone, starts a one-time reminder linked to a plan item, approves a shift, logs and undoes water, creates a journal entry, retrieves it semantically, saves and finds a memory, forgets it, opens the free resource search and exercises personal mode. HTTP readiness returned 200. A fresh profile returned the expected 404 before onboarding. Both the activity and linked alert showed 21:00 after approval. Memory survived browser reload and returned no hits after forgetting. No real provider delivery, cloud worker, or hosted login was tested.

## Release decision

The verified local path uses a synthetic signed account. Use only synthetic data. A production release needs all checks on the exact candidate commit, live authentication, provider and worker verification, and a deployment review.

The incoming uncommitted backend/.env.example contained a database connection string and stray fields. Commit 66a92ac stores replacement placeholders. No affected credential-bearing commit was identified in the scanned reachable local or public history. Rotate a genuine or uncertain password before using that project. Update dependent connections privately. The historical frontend/test-results.zip is excluded from the source package.

Local candidate only. The feature branch has not been published. Hosted CI and deployment remain unverified. [Render free instances](https://render.com/docs/free) do not establish continuous background worker availability. [Supabase free allowances](https://supabase.com/pricing) include a limited database budget. Verify account eligibility, storage, cold start, worker uptime and recovery before deploying. No paid fallback. Cloud release still needs owner approval, final SHA checks, hosted smoke tests, and account configuration.
