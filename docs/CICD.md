# CI/CD Standards

Foundation CI update (2026-12-24): [.github/workflows/ci.yml](../.github/workflows/ci.yml) feeds the frontend, browser, repository security and backend foundation jobs into `ci-required`. See [FRONTEND_CI_GUIDE.md](FRONTEND_CI_GUIDE.md) for the frontend jobs and [CODEX_LOG.md](../CODEX_LOG.md) for local evidence. The revised workflow's hosted execution and repository settings remain unverified.

Frontend prototype update (2026-12-10): the earlier frontend validation workflow has been replaced by the frontend CI workflow above. [FRONTEND_PROTOTYPE.md](FRONTEND_PROTOTYPE.md) distinguishes prototype checks from the full production gate below. No deploy workflow, host, branch protection or secrets were configured.

The plan below describes the complete future system. The current authorization covers the frontend and backend foundation validation. Production integrations and deployment are separate phases. Preserve the 20-day, 20–40h, zero-budget plan and mandatory PostgreSQL + pgvector. TESTING_STRATEGY.md owns test scenarios/coverage; CODE_QUALITY.md owns tools/policies; this document owns workflow/release mechanics. DIAGRAMS.md visualizes the pipeline.

## Solo branch and pull request workflow

Use main as the releasable branch. Create short-lived feat/<topic>, fix/<topic> or docs/<topic> branches for one reviewable behavior. Include requirement/flow IDs, corresponding tests, implementation, migration if needed, relevant docs and CODEX_LOG evidence. Never require a second engineer's approval for this solo project. Self-review the diff and PR description against acceptance, isolation, failure handling and scope; successful CI is required before merge. Squash merge is the proposed default. Agents do not create commits, PRs, pushes or deployments without task authorization.

Use GitHub branch/ruleset protections and required status checks only where available on the actual free repository plan. Do not buy a plan for private-branch protection or required environment reviewers. If unavailable, enforce the same main-only release/check-SHA policy operationally and report that GitHub cannot enforce it. Never claim a manual convention is a protected gate. No GitFlow release branches, mandatory staging service or merge queue required.

PR template content (future configuration): concrete behavior/requirement, scope, tests/results, migrations/backward compatibility, security/privacy/telemetry impact, UI evidence with synthetic data, known limitations. Do not claim unrun tests passed. No secrets or personal test data in PR/artifacts.

## GitHub Actions validation

Trigger validation on pull_request and push to main (actual default branch to confirm). Run on one pinned supported Linux/Python/Node toolchain rather than a large matrix. Pin action full commit SHAs, pgvector service image digest, model/tokenizer revision and dependency lockfiles; Dependabot proposes updates. Use reproducible npm ci and locked Python requirements installed only after implementation/dependency authorization. Verify expected package artifacts; do not use unpinned curl-to-shell setup commands.

Logical jobs may be grouped into a few jobs to reduce cold-start cost; preserve named aggregate required status ci-required. Design:

| Job / phase | Checks | Failure behavior |
|---|---|---|
| docs-static | Relative links, valid table headers, fenced Mermaid syntax with a pinned renderer when authorized; schema/entity consistency; changed requirements reflected in docs | Fail inconsistent contracts; documentation-only changes need these checks, no fabricated application coverage |
| python-quality | Ruff lint + format check, mypy strict application code, Bandit | Fail on lint/typing errors or untriaged blocking security findings |
| frontend-quality | ESLint, Prettier check, TypeScript noEmit | Fail on lint/format/type errors |
| security | Gitleaks CLI on relevant Git history, pip-audit locked Python graph, npm audit frontend graph including development dependencies | Findings triaged per CODE_QUALITY.md; scanner/network failure is an incomplete check, never green |
| backend-tests | Pytest/HTTPX + pytest-cov; real throwaway PostgreSQL + pgvector; migrations, owner/RLS/locking, retrieval and fake-adapter tests | Enforce separate backend line and branch >=80%; critical cases pass regardless of percentage |
| frontend-tests | Vitest/V8 coverage + React Testing Library | Enforce separate frontend line and branch >=80%; include unimported application files |
| rag-eval | Pinned local CPU encoder, synthetic labeled fixtures, Recall@5/MRR/abstention/citation/isolation gates | No paid/live LLM judge; encoder download failure is an incomplete evaluation |
| build | Frontend production build and backend package/import validation using selected locked packaging layout | Fail compilation/import/package issues; verify no server secrets in browser artifact |
| e2e | Playwright Chromium desktop/mobile against test app/DB, fake Telegram/model/telemetry | Run after app tests/build; fail broken P0 journeys; no real notifications |
| ci-required | Always runs and verifies every applicable required job passed, none failed/cancelled/unexpectedly skipped | Stable status name used for merge/release gate |

Once code exists, changes to shared docs/contracts/CI/security/lockfiles run full validation. Only provably documentation-only changes may skip app suites with a visible applicability record; the aggregate gate must not silently treat a required skipped test as success. No empty coverage pass before application code exists. Workflow changes validate in CI but privileged deployment workflow changes require explicit self-review of trust/permissions.

Cancel superseded validation runs by branch/PR; bound job timeouts, use a single supported browser and cache public dependencies/model weights keyed by locks/model revision. Keep artifacts small and synthetic, seven-day proposed retention. Do not cache DB dumps, .env, auth sessions or personal prompts. Store coverage XML/HTML, RAG metrics, redacted audit reports and failure-only Playwright traces. Gitleaks output must redact detected values before any artifact/log upload. Git history depth must include scanned commits; shallow missing history cannot be labeled a complete scan.

The [CI workflow](../.github/workflows/ci.yml) runs a backend job alongside the existing frontend, security and browser jobs. The backend uses pinned uv and Python, locked installation, Ruff, strict mypy, Bandit, Pytest/HTTPX and pip-audit over the locked runtime and development graph. A digest-pinned PostgreSQL/pgvector service supplies disposable database integration checks. CI fails if the backend test fixture is unconfigured. It checks line and branch coverage independently and uploads available JSON and XML reports for seven days. `ci-required` requires all four job results to be successful. RAG evaluation and deployment remain later checks. Dependabot tracks npm, uv and GitHub Actions.

## Trust, permissions and secrets

Validation token permissions default contents:read. Grant extra permissions only in the particular job that needs them; optional CodeQL upload may require security-events:write. Do not grant write-all. Do not use pull_request_target with untrusted checkout or interpolate PR titles/messages into executable shell. Pass untrusted text as data. Fork/Dependabot PRs get no production secrets and no privileged runner. All jobs executing PR code use disposable hosted runners, never a privileged self-hosted machine.

Use Gitleaks as pinned CLI/binary with verified checksum rather than requiring a hosted action license. Dependency audits send package metadata to their advisory services; no credentials or proprietary source content should be included. Package install/build can execute lifecycle hooks, so no production environment secrets in those jobs even on trusted builds. Restrict caches/artifact promotion: a deployment must not consume a PR-produced artifact, an arbitrary workflow_run artifact, or a user-supplied artifact URL. Verify repository, workflow, exact SHA, successful conclusion and immutable artifact digest of a trusted main build. Prefer a small explicit workflow_dispatch release over a complex cross-workflow trust chain.

Use GitHub environment/repository secrets for deployment credentials where supported, and host-managed secrets for runtime DB, Auth admin, bot, model and telemetry credentials. Prefer short-lived OIDC only if the chosen free host supports it; otherwise a narrowly scoped rotatable deploy token. Never expose secrets in frontend VITE_* configuration. Only intended public Auth URL/publishable configuration and ingestion-only frontend Sentry DSN may be public. Migration credentials are distinct from non-bypass API and restricted worker roles. Runtime credentials need not exist in GitHub validation. Masking is supplemental: do not echo secrets, enable shell debug, upload .env or print raw scan/error bodies.

## Deployment after successful validation

Deployment is a later authorized release operation, not implied by this documentation request. Default release process after implementation approval: manual workflow_dispatch specifying an immutable main commit SHA plus explicit deployment authorization. If the user later authorizes ongoing automatic releases, a successful main push may trigger the same gate. Disable provider auto-deploy that bypasses validation. A merge or green PR alone never bypasses exact-release-SHA checks.

1. Confirm target host/worker/encoder feasibility, zero-cost allowance and secrets. Verify the release SHA is on main and has passed all required validation, including post-merge changes. Rebuild once in a trusted credential-free context or promote its verified trusted build artifact; record digest/revision.
2. Check schema compatibility, current migration version, encoder revision, backup/restore readiness and worker leases. Use a single deployment concurrency group with cancel-in-progress false so a newer release does not interrupt an active migration. Validate inputs against trusted SHA/target allowlists.
3. Apply reviewed additive/backward-compatible Alembic migration once using restricted deployment access and separate migration role. CREATE EXTENSION vector is part of the initial schema requirement; test pgvector availability before runtime startup. Never run migrations concurrently in every web/worker process.
4. Deploy matching backend API/worker and static frontend release; host-specific command and promotion mechanism remain unresolved. Reconcile leases and source/model revisions. Do not run tests using live users as release fixtures.
5. Probe liveness/readiness, verify worker heartbeat/dispatch lag and encoder loaded/current, then run small synthetic smoke with real delivery disabled. Readiness alone does not prove reminder execution or semantic quality. Check redacted Sentry/LangSmith/local signals within allowed export settings.
6. Record SHA/digest, schema and encoder revision, checks, release outcome and disclosed limitations. Release is unsuccessful if required worker/embedding capability is missing; a local demo does not silently waive cloud P0.

Use the existing monolith/one database; no paid artifact registry, extra permanent preview backend, Kubernetes, deployment server or dedicated staging account. Browser preview builds may be optional if a selected free host supports them without secrets, but are not required.

## Rollback and database recovery

Retain the last known-good frontend/backend build references and schema/model compatibility matrix. On failed smoke: stop/pause unsafe new dispatch/indexing, restore compatible previous application artifacts, verify readiness/worker/retrieval and resume leases safely. Maintain the single-release deployment lock. Do not replay all overdue sends or overwrite user terminal occurrence states. External Telegram sends cannot be recalled or transactionally rolled back.

Prefer additive expand/contract migrations; leave destructive column removal out of the hackathon release. App rollback is safe only while the new schema remains backward compatible. Never automatically run Alembic downgrade against production data. If incompatible migration/data corruption occurs, stop writes and make an explicit roll-forward versus restore decision. Use an encrypted authorized pg_dump/restore procedure if provider backup/PITR is unavailable; never upload production dumps as Actions artifacts or put DB secrets in logs. Verify restore with synthetic data before the first production migration. A backup that has not been restore-tested is not proven recovery. Backup storage location, available free retention, recovery point/time and provider Auth-managed schema scope remain unresolved; restore may lose later writes and must not resurrect forgotten memories without reconciliation. Keep these limits disclosed.

Encoder rollback is separate from application rollback: query encoder must match active stored model_revision/dimension; retain old revision only within consent/source eligibility and storage limits. Otherwise disable semantic retrieval temporarily and explicitly reindex to a compatible revision. Never compare old and new vector spaces to appear available.

## Free-tier limits and deadline

Use standard Linux GitHub-hosted runners within eligible free allowance. Public and private repositories have different included compute/storage/protection capabilities; actual repository visibility/account eligibility is unresolved. Jobs, artifacts, caches and model downloads consume time/storage. Do not enable paid Actions budgets, larger runners or a paid security product. If a quota/network issue prevents a required scan/test/build, record blocked validation and stop release, rather than skip it or report success.

Integrate the minimal gate in days 1–3, grow tests/scans with each feature, validate trusted deployment/rollback during days 18–20. P1 and optional Sonar/CodeQL must not displace mandatory behavior. The target remains 20 days; scope risk remains high at 20–40 hours. No second-approver requirement, complex release automation or duplicate hosted quality dashboard is necessary.

Primary references reviewed 2026-12-08: [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use), [deployment controls](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/control-deployments), [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions). Verify account-specific capabilities before configuration; this plan is not evidence that those settings are enabled.
