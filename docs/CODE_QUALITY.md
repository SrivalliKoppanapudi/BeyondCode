# Code Quality and Secure Engineering

Frontend prototype update (2026-12-10): frontend tooling is now configured under explicit user authorization, with exact dependencies and a lockfile. See [FRONTEND_PROTOTYPE.md](FRONTEND_PROTOTYPE.md) for implemented checks, scope and the compatible ESLint 9/accessibility-plugin maintenance limitation. Backend/security/release obligations below remain required and are not waived by UI coverage.

Planned standards reviewed 2026-12-08. All required tools run locally or in eligible free GitHub Actions; no paid service or installation is authorized by this document. Add configuration only after implementation approval. Use one pinned compatible Python/Node toolchain and committed lockfiles; exact versions are an implementation checkpoint, not guessed here. Preserve P0 scope, mandatory pgvector and 20-day deadline.

## Required tool ownership

| Area | Required tools | Baseline / gate |
|---|---|---|
| Python lint/format | Ruff | Lint correctness, imports, common bugs and async misuse; Ruff formatter is sole Python formatter, no duplicate Black/isort pipeline |
| Python type safety | mypy | Strict application-code checking, typed service/repository boundaries; narrow documented adapter exceptions only |
| Python tests | Pytest, HTTPX, pytest-cov/coverage.py | Unit, API, real PostgreSQL+pgvector integration, mocked workflows and RAG evaluations per TESTING_STRATEGY.md |
| Frontend lint | ESLint | TypeScript-aware rules, React hooks and accessibility-oriented JSX rules with compatible plugins; do not duplicate formatter rules |
| Frontend format | Prettier | TS/TSX/CSS/JSON/Markdown/YAML consistency; one formatting authority per file type |
| Frontend types | TypeScript | strict, noEmit validation, no unchecked any escape at application boundaries |
| Frontend tests | Vitest/V8 coverage, React Testing Library/user-event | Behavior, validation, async/error/keyboard states; test accessible interfaces |
| Browser | Playwright | Chromium desktop/mobile P0 journey and keyboard/focus checks; no full cross-browser matrix in MVP |
| Python security | Bandit | AST-based common insecure-pattern scan; triage by severity/confidence; test-specific exceptions must be narrow |
| Secrets | Gitleaks CLI | Redacted working-change/relevant-history scans and full-history baseline; no hosted paid scanner required |
| Dependency security | pip-audit; npm audit | Locked runtime and development dependency graphs, not only top-level packages |
| Dependency maintenance | Dependabot | Small weekly grouped update PRs for Python, npm and GitHub Actions; security fixes prioritized; no automatic merge |
| Local quick checks | pre-commit | Changed-file formatting/lint, whitespace/merge-marker checks and Gitleaks; CI repeats authoritative checks |

Each tool has a distinct job. Do not add extra linters, hosted dashboards or duplicate test runners without a demonstrated need. All tests/scans operate on synthetic data; external advisory services see dependency metadata, not user content.

## Coding conventions and type safety

Keep routers thin, services deterministic, transactions explicit and repositories owner-scoped. Use descriptive names and small cohesive functions; avoid inheritance/framework layers without concrete reuse. Python public/application functions have explicit parameter/return types; Pydantic models reject unknown fields and validate external inputs. No global mutable request/session/owner context. Inject clock, generation, embedding, notification and telemetry adapters for tests.

TypeScript strict checks include null handling and typed async/API states. Prefer discriminated unions for loading/error/ready and proposal statuses; model external JSON as unknown then validate. No blanket any, non-null assertions or type casts to suppress contract errors. Any necessary typing escape in third-party adapter has an explanation, narrow scope and a behavior test; never disable mypy/ESLint globally. Database model and request/response contracts must agree, with one deliberate mapping layer where needed. Generated types do not replace runtime validation.

React components expose accessible semantic controls and keep business policy in services. Avoid effects that create duplicate writes on mount or silently reschedule a user's plan. Use stable action/idempotency identities for retries. Do not optimistically show an approved schedule, saved memory or sent notification before committed response. Work/personal theme tokens and states follow UI_DESIGN.md.

## Tests alongside every feature

Incremental TDD: failing acceptance/regression test -> minimal implementation -> refactor -> focused checks -> full required CI before merge/release. Each feature includes normal, invalid, permission and meaningful failure behavior; tests for authorization, atomic plan updates and retrieval leakage are mandatory. Tests assert outcomes and invariants, not copied algorithm internals, snapshots of personal prompts or arbitrary line execution. Documentation-only edits require consistency checks, not fabricated app tests.

Minimum >=80% meaningful line AND branch coverage separately for backend and frontend application code. Include unimported files; do not average languages. coverage.py combined statement/branch percentage alone is insufficient: export its JSON metrics and enforce 100*covered_lines/num_statements and 100*covered_branches/num_branches independently in the future gate. Do not use the combined percent_covered as the line-only metric. A suite with no branch opportunities reports branch gate N/A rather than inventing coverage; application suites must not omit decision-heavy services. An empty application suite is not a passing coverage gate. Vitest thresholds enforce lines and branches separately. See TESTING_STRATEGY.md for allowed narrow exclusions, metrics and evaluation targets. Critical failed cases block regardless of percentage.

Real PostgreSQL+pgvector verifies RLS, owner FKs, vector(384)/model revision, exact filtered cosine retrieval, deletion/invalidation, leases and locks. SQLite/fake embeddings alone do not prove these. Fakes are appropriate for generation/provider/error tests, while real pinned encoder fixtures verify semantic quality offline. Do not use live notifications, external AI calls or provider secrets in required CI.

## Secure coding and scanning policy

Verify JWT signature/issuer/audience/expiry and derive owner server-side. Use parameterized ORM/SQL, composite ownership FKs, non-bypass RLS API role and transaction-local owner context. Never allow model/client to select another owner or execute raw SQL, shell, arbitrary URL fetches or unsafe deserialization. Treat retrieved notes/memories as untrusted data; validate allowlisted tool schemas/citations. No secrets or confidential payloads in browser, code, logs, trace metadata or exception artifacts. Redact by allowlist per OBSERVABILITY.md; log typed outcome/error codes and durations, not raw inputs.

Bandit scans backend application code. Blocking baseline: medium/high severity with medium/high confidence, plus all credible high-risk findings after triage. Ruff correctness errors, type errors, actual secrets and unreviewed critical/high dependency vulnerabilities block. Review all lower-severity findings rather than hide them; prioritize exploitable auth/isolation/remote execution risks regardless of numeric severity. pip-audit does not guarantee a severity field for every advisory: missing severity requires human triage and cannot mean safe. Audit production and dev dependencies because build tools execute in CI.

Gitleaks scans changes and establishes a full-history baseline once; future full scan on main/manual security review plus relevant history on PRs. Pin free CLI release and checksum; do not depend on an action's account/license entitlement. A detected real secret requires revocation/rotation before release, not only deleting the file or adding an ignore. Never echo secret matches or upload unredacted reports. Narrow allowlisting of deliberate synthetic fixtures needs exact location/fingerprint and rationale; no blanket path exclusions for application code.

Use pip-audit and npm audit without automatic fix/force options in CI. Resolve alerts through reviewed dependency/lock updates and rerun tests. If advisories cannot be fetched, scanner exits ambiguously or coverage tool fails, validation is incomplete. No continue-on-error for mandatory gates. A genuine false positive/temporarily unavoidable issue needs a documented advisory/finding ID, reachability evidence, mitigation, review/expiry date and explicit risk decision; do not accept a real high-risk finding merely to meet deadline. Never lower coverage/security gates silently.

Dependabot proposes a small weekly set (suggest max three open update PRs) for chosen Python manifest/lock layout, npm and Actions. Review lockfile diffs, package provenance, action SHAs, model checksum changes and transitive upgrades. No auto-merge or privileged secrets on bot PRs; security updates use the same CI. Its platform eligibility and repository settings must be verified; use no paid dependency/security subscription.

## Local hooks and CI responsibilities

The configured local pre-commit hooks use lockfile-pinned frontend tools and require Gitleaks 8.30.1. They check frontend formatting and lint, staged whitespace/conflict markers and staged secrets. Backend Python and lock/manifest changes also run locked Ruff lint and formatting. CI repeats the required checks and runs strict mypy, Bandit, Pytest and the separate backend coverage gates. The backend advisory check generates exact requirements from all PyPI entries in `uv.lock`, including platform-specific entries, and audits them without installing packages or resolving a new dependency graph. See the [local backend commands](../README.md#set-up-the-backend-environment).

Suggested command contracts after tooling setup, not commands executed here: Ruff check/format --check; mypy backend/app with strict project configuration; Pytest with branch coverage and JSON/XML reports; ESLint; Prettier --check; TypeScript --noEmit; Vitest run --coverage; Playwright test; Bandit; redacted Gitleaks CLI scan; pip-audit on locked graph; npm audit. Exact paths/scripts/options must match pinned versions and be shared by local/CI configuration. Do not paste current-version commands into workflows without verification.

## Optional analysis

SonarQube Cloud may supplement maintainability/duplication reporting only if actual account, visibility, source privacy and required branch/PR analysis fit an eligible free plan. Do not enable paid trials or upload private source without consent. It is not the source of coverage truth and must not duplicate a blocking dashboard setup during the hackathon. No self-hosted SonarQube server.

CodeQL may supplement Python/JavaScript/TypeScript scanning if the repository is eligible at zero cost. Public GitHub repositories and private security-product entitlements differ; do not assume all private repositories have free CodeQL. Keep optional initially; required Bandit/Gitleaks/audits remain active without it. If enabled, pin actions, scope security-events permissions to upload job and review fork restrictions. No paid GitHub Code Security subscription.

## Review and consistency checklist

Before merge: requirement preserved; tests included; both coverage gates pass; no cross-user source or vector retrieval; atomic approval/retry behavior intact; no source/secret telemetry; typed/validated boundaries; no paid dependency/service or unnecessary infrastructure; API/schema/ERD/diagrams/testing/observability/UI/docs consistent; actual check results recorded. PR self-review suffices for a solo developer; no fictitious second reviewer or approval-count gate. CICD.md defines required checks and authorized release/rollback.

Primary references reviewed 2026-12-08: [Ruff](https://docs.astral.sh/ruff/), [mypy](https://mypy.readthedocs.io/en/stable/existing_code.html), [Bandit](https://bandit.readthedocs.io/en/latest/), [pip-audit](https://github.com/pypa/pip-audit), [Gitleaks CLI](https://github.com/gitleaks/gitleaks), [pre-commit](https://pre-commit.com/), [Dependabot security updates](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-security-updates), [SonarQube Cloud plans](https://docs.sonarsource.com/sonarqube-cloud/administering-sonarcloud/managing-subscription/subscription-plans), [CodeQL setup availability](https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/configure-code-scanning/configuring-advanced-setup-for-code-scanning). Verify pinned tool APIs/account allowances during implementation; no scanner is claimed run here.
