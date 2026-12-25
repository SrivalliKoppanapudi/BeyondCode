# Testing Strategy

Frontend prototype status (2026-12-10): Vitest/RTL, separate 80% line/branch thresholds and Playwright desktop/mobile tests now exist in frontend/. See [FRONTEND_PROTOTYPE.md](FRONTEND_PROTOTYPE.md) and CODEX_LOG.md for actual results. Mock UI checks do not establish database isolation, real semantic quality, durable delivery or backend coverage. The future-system strategy below remains required before production acceptance.

P0 R15: every feature includes corresponding tests. Tests must protect user-visible behavior and failure recovery, not mirror implementation. PRD acceptance takes precedence over coverage metrics.

## Incremental TDD and release gates

Backend database/auth update (2026-12-25). Pytest and HTTPX exercise the real FastAPI ASGI stack. The database suite uses a disposable PostgreSQL/pgvector database and an unprivileged API login to verify migration upgrade/downgrade, transaction rollback, vector dimensions and ranking, source-version eligibility, cross-user isolation and pooled owner reset. Authentication tests use locally signed synthetic tokens and synthetic public keys. CI requires the database fixture and checks independent line and branch coverage with `backend/scripts/check_coverage.py`. Worker, other domain APIs, model and retrieval quality tests apply when those slices are implemented.

For each small behavior: identify requirement/flow -> write a failing test -> implement minimum behavior -> refactor -> run focused suite -> update relevant contracts/docs/log. Include permission, invalid-input and failure cases as part of the slice. Do not implement an entire subsystem before testing. A defect begins with a regression test. Pure documentation changes require consistency checks, not artificial application tests.

At least 80% line AND branch coverage separately for backend application code and frontend application code. Backend: pytest-cov/coverage.py; frontend: Vitest V8 coverage with all application source included, including unimported files. Do not average languages together or rely on only changed-line coverage. Report changed-code coverage as additional feedback. Narrow exclusions allowed for generated client code, migrations' declarative boilerplate and static entry wiring, documented in configuration; migrations still have real database tests. Never exclude services, authorization, retry paths, retrieval or components merely to pass. Critical invariants below must pass even when percentage is above 80%.

Definition of done: new behavior tests pass; affected integration tests pass; lint/format/type/security/build checks pass; separate coverage gates hold; redaction/failure telemetry verified; API/schema/ERD/UI/AI/diagrams/docs consistent; no secrets or live personal data; actual results recorded in CODEX_LOG.md. Flaky or quarantined critical tests block release rather than count as pass. No live provider calls in required CI. CODE_QUALITY.md defines exact tool ownership and security triage; CICD.md defines aggregate checks, trusted release SHA, deployment and rollback.

## Test layers and tools

| Layer | Tooling | Meaningful checks |
|--- | --- | ---|
| Python domain | Pytest, fake clock | Hydration sums/undo, day boundaries, recurrence/DST, quiet hours, first-fit planner, state transitions, idempotency, source-version validation |
| HTTP contracts | Pytest + HTTPX ASGI transport | JSON contracts/statuses/limits, JWT failures, request validation, ownership, confirmation/replay, consent and recoverable errors; explicitly run app lifespan fixture |
| Database integration | Pytest + disposable real PostgreSQL with pgvector | Alembic upgrade from empty DB; owner FKs/RLS with non-owner role, pooled context reset, SKIP LOCKED, competing approvals/claims, crash recovery, vector queries/purge/version replacement |
| Frontend unit/component | Vitest + React Testing Library + user-event, mocked HTTP | User-level labels, keyboard actions, form errors, async states, approval disabled when stale, search indexing/no-match, themes/navigation; avoid asserting private hook state |
| Browser | Playwright | Small P0 journeys against test API/real test DB and fake external adapters; mobile/desktop, keyboard/focus, no cross-account leakage after sign-out |
| AI workflow | Pytest with scripted fake model/embedding/provider | Strict schema, allowlisted tools, clarification, confirmation, bounded calls/timeout, injection, deterministic fallback and no false success |
| Retrieval evaluation | Pytest offline fixtures + pinned real CPU embedding model | Semantic relevance, source eligibility, abstention, exact ranking, memory precedence, public/private separation and citations |
| Observability | Pytest/Vitest captured fake exporters | Allowlisted event shape, redaction, quota drop, unavailable exporter, token accounting unknown state, latency labels and worker failure signals |

SQLite is not a substitute for PostgreSQL RLS, locking, timezone or vector semantics. HTTP dependency fakes do not replace database ownership tests. Auth token verification tests use local signing fixtures and mocked JWKS; CI never needs a real Supabase user/admin key. Frontend mocked HTTP must match API contract fixtures.

## Requirement-to-test matrix

| Requirement | Required scenarios |
|--- | ---|
| R01/F01/F10 | JWT invalid/expired/issuer/audience; onboarding optional skips; other-user GET/PATCH/DELETE/FK/confirmation returns denial; settings preview staleness; delete retry disables dispatch immediately |
| R02 | Today from persisted data; empty/errors/loading; local date/timezone; next reminder reflects committed state only; responsive keyboard use |
| R03 | Ambiguous recurrence/wake/serving/date asks; malformed/unknown tool output fails; log succeeds only after commit; idempotent follow-up after restart |
| R04/F02/F03 | One-off/daily persistence; expansion uniqueness; quiet hours crossing midnight; DST gap/fold; snooze/complete/dismiss/cancel; two workers claim once; lease expiry; transient/permanent/unknown send; post-send crash duplicate risk recorded; webhook secret/token/replay |
| R05 | Target/serving explicit; positive units; totals/remaining never negative; generic daily uniqueness; target reached suppresses future prompts; undo restores only future eligible slots; pause/date rollover |
| R06/F05 | CRUD owner/version checks; empty daily/weekly ranges; only source facts; explicit duration sum; copy; provider failure preserves notes; date-range summary includes all eligible notes |
| R07/F06 | Fixed/past/completed unchanged; no overlap/duration loss; bedtime/window respected; infeasible explains; before/after; stale preference/plan/memory source; approve transaction rollback; concurrent approve/reject; no reminder mutation before approve |
| R08/F07 | Clock-out suppresses optional work only; urgent still respects quiet hours; resume; one optional preference-based suggestion; mode theme/navigation keyboard behavior |
| R12/F11 | Real vector semantic query; owner predicate before ranking; source-loading owner recheck; source edits/deletes immediately exclude stale chunks; model mismatch; failed indexing visible; retries/restart; no empty/nonfinite query vectors |
| R13/F12 | Explicit memory preview/confirm; restart persistence; inspect/edit/forget/purge/disable; no auto-memorizing notes; memory cannot override current preferences or authorize action; pending action invalidates after forget |
| R14/F13 | Verified free catalog matches; exact stored URL only; no-match abstention; inactive/unverified entry excluded; private data never visible through resource route; no goal required |
| R15 | Coverage/CI gates; redacted LangSmith/Sentry/log events; health/readiness distinctions; exporter/quota failures harmless; worker/DB/vector failure signals |

P1 features, when implemented, also require tests: goal uniqueness/progress and verified links (R09), unknown-versus-zero review aggregates (R10), isolated clock/no real notification delivery (R11). Preserved backlog does not require pretending unimplemented tests pass.

## Mocked LLM and deterministic evaluation

Use scripted response sequences, fixed seeds/data and fake clocks. Test valid tool call, extra fields, invalid JSON, invalid IDs, injection hidden in retrieved documents, unsupported request, fabricated source IDs/URLs, timeout/429, retry exhaustion and response generation failure after commit. Count calls to enforce graph budget. Assert persisted effects and API status, not exact prose. Fake embeddings support lifecycle/failure tests only; they do not prove semantic quality.

RAG evaluation set: at least 30 synthetic labeled queries distributed across journal, memory and resource retrieval, including paraphrases, irrelevant/no-match questions, duplicates, stale/deleted sources and deliberate cross-user canaries. Use two or more owners with near-identical notes to make leakage detectable. Maintain expected relevant source IDs and no-match labels under version control with no personal data.

Run real pinned encoder locally/in CI using cached public model weights after implementation approval. CPU-only, no paid inference or LLM-as-judge dependency. Initial release targets: Recall@5 >=0.80 per corpus on positive cases, MRR@5 >=0.70 overall, at least 90% correct abstention on labeled no-match cases; 100% owner/source eligibility and citation membership, and zero stale/deleted/disabled-source leaks. Validate exact-source excerpts for factual answers and no invented URLs/hours. Metrics use explicit denominators and tiny-set results are provisional, not production claims. Report counts as well as percentages. Calibrate similarity thresholds on a separate small calibration split; do not tune on held-out acceptance queries. If labels disagree, review them explicitly rather than loosen thresholds invisibly.

Record encoder/tokenizer revision, normalization, chunk policy, top-k, threshold, fixture revision and measured query latency in evaluation artifact. Test model revision/dimension mismatch fails closed. Optional manual real-provider smoke tests require free quota/consent, synthetic inputs and must not replace deterministic gates.

## Database test execution

Use throwaway database/schema in a pgvector-capable PostgreSQL container with pinned image/version verified during setup. Separate migration role, API role and worker role. Execute RLS tests as non-owner/non-bypass role; a superuser test falsely bypasses the protection. Test missing context, context reset after pool reuse, composite FK cross-owner inserts and private/public retrieval policy boundaries.

Run concurrency tests using independent connections and synchronization barriers, not timing sleeps. Persist data, stop worker process and recreate it for restart tests. Inject crash points before send, after send and before result commit. Assert allowed duplicate delivery recording rather than impossible exactly-once external behavior. Migration smoke upgrades empty DB; next migrations additionally upgrade previous schema with synthetic data. Never point test connection strings at production.

## GitHub Actions plan

The configured frontend-only workflow is described in [FRONTEND_CI_GUIDE.md](FRONTEND_CI_GUIDE.md). The complete future CI workflow must also cover the backend and retrieval jobs below. Trigger pull requests and default-branch pushes; use read-only repository permissions and cancel superseded runs. Pin action revisions and dependency lockfiles. Jobs:

1. Static/docs/security: CODE_QUALITY.md lint/format/type/security tools; relative links, valid Markdown table headers/column counts, schema/entity consistency and Mermaid parse check when a renderer is available.
2. Backend: isolated PostgreSQL+pgvector service, migrations, Pytest/HTTPX unit/integration/mocked workflow tests, coverage XML/HTML; fail under either 80% threshold.
3. Frontend: install locked dependencies, Vitest/RTL tests and line/branch coverage, production build.
4. Offline retrieval: cached pinned public model weights and fixture corpus; compute thresholds/isolation/citation gates; no external inference secrets.
5. Playwright smoke after backend/frontend pass: one Chromium run, desktop/mobile viewports and fake adapters; capture traces/screenshots only with synthetic data and on failure.

Use Linux standard hosted runners only within eligible free allowance; public repository free-runner terms differ from private included minutes. Verify repository visibility/allowances first. No CI provisioning/deployment or secrets on untrusted PR code. Do not use pull_request_target to run fork code with credentials. Cache public dependencies/model weights, never DB dumps or user payloads. Keep synthetic test artifacts seven days and bounded size. Live Supabase/Groq/Telegram/LangSmith/Sentry credentials are unnecessary for required checks.

This section describes credential-free validation. Authorized deployment after passing exact-SHA checks is a separate trusted phase defined in CICD.md, never a PR-side effect. Its serialized migration, application rollback and backup checks do not require a second permanent environment. Security/audit network failures are incomplete validation, not a reason to mark checks green. pytest-cov's combined coverage fail-under alone cannot enforce separate branch/line percentages; the future gate must read coverage.py JSON counts for both. Vitest uses independent line/branch thresholds.

## Feasibility limits

No coverage figure is claimed until code/tests exist. CPU embeddings plus browser/integration CI may be slow and consume quotas; avoid broad matrices and repeated full runs. Run focused tests during slices and full gate before merge/release. Verify local Docker/runner availability without assuming it is installed. If free CI/model-download execution is unavailable, document the failed gate and local evidence; do not claim full automated release acceptance. Expanded P0 plus TDD is high risk in 20–40h; preserve deadline and flag unfinished scope rather than remove tests.

Primary references, verify against pinned versions during implementation: [HTTPX async testing](https://www.python-httpx.org/async/), [Vitest coverage](https://vitest.dev/guide/coverage), [Testing Library principles](https://testing-library.com/docs/guiding-principles/), [Playwright CI](https://playwright.dev/docs/ci), [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions). These are tooling references, not evidence that a workflow already exists.
