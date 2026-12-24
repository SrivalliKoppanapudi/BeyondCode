# Frontend CI learning guide

The workflow in [.github/workflows/ci.yml](../.github/workflows/ci.yml) validates the prototype on pull requests and pushes to `main`. It is not the production release gate for the future backend, database or retrieval system. GitHub-hosted execution, repository visibility, free allowances and branch rules must be checked in the actual repository.

## Reading the workflow

- `name` labels runs; `on` chooses pull requests and main pushes. A push to another branch alone does not run it until a pull request exists.
- `permissions: contents: read` limits the token to reading the repository. Checkout does not persist credentials. No production secrets or privileged PR trigger are needed.
- `concurrency` cancels an older run for the same workflow and ref when a newer one starts. Cancelled runs do not establish a passing gate.
- Each job uses Ubuntu 24.04 with a time limit. Pinned full action SHAs limit unexpected action changes. Node 24.18.1 and the lockfile make the toolchain reproducible; setup-node caches npm's download cache keyed by the lockfile, and `npm ci` still installs a clean dependency tree.
- `frontend` checks Prettier, document consistency, ESLint, TypeScript, Vitest and the build. The coverage command also runs the unit tests. Vitest includes unimported source and separately fails below 80% lines or 80% branches; its existing narrow exclusions cover tests and entry wiring. Coverage is uploaded for seven days even after failure if generated.
- `security` audits the complete npm graph at low severity or higher, fetches a pinned Gitleaks release, verifies its SHA-256, and scans the full checked-out Git history and current files. Findings are redacted and no secret report is uploaded. An audit, download, checksum or scan failure fails the job. Full-history findings need review and real credentials need rotation.
- `e2e` installs locked dependencies and Playwright's Chromium with Linux libraries, starts the local mock app via Playwright, and runs desktop and mobile projects. Its HTML report and test-results directory are uploaded for seven days even on failure. Screenshots and traces are retained on failure; tests must use synthetic data.
- `ci-required` runs after frontend, security, browser and backend foundation checks, including when a job fails. Every result must be `success`. Configure this exact status as the required check when GitHub supports it. Future database, RAG and production checks remain release requirements.

## Debugging a failure

Open the pull request, select **Checks**, choose the failed job and expand its failed step. Formatting can be repaired with `npm run format` in `frontend`; run `npm run lint`, `npm run typecheck`, `npm run coverage`, or `npm run build` to reproduce other frontend failures. Inspect the coverage artifact for missing behavior; do not lower thresholds or exclude business code to make the gate pass. For Playwright, install Chromium with `npx playwright install chromium`, run `npm run e2e`, and download `playwright-results` for the HTML report, screenshots and trace. Inspect artifacts only as synthetic test data.

The 320px route and planner-journey checks print a `Horizontal overflow diagnostics` JSON report when their existing width assertion fails. The same JSON is attached to the failed Playwright result. Compare `innerWidth`, `clientWidth` and `scrollWidth`, then inspect the reported element rectangles, computed layout properties and parent containers. Rectangles are relative to the viewport; elements outside its horizontal bounds are candidates, not proof that they caused document scrolling, because an ancestor may clip them. The synthetic diagnostic test deliberately prints an overflow report while verifying the helper and is expected to pass. CI artifacts use mock data; do not use this diagnostic on real user content.

Run `npm audit --audit-level=low` for dependency findings. Review advisory reachability and update the lockfile deliberately; do not use force fixes or silently suppress findings. If an advisory service, GitHub download or scanner is unavailable, the check is incomplete, not a pass. For a Gitleaks finding, review the redacted location securely, rotate a real secret and follow the security policy; do not paste secrets into logs or issues. SHA checksum mismatches require investigation, not bypassing verification.

## Local hooks

Install the free `pre-commit` CLI and Gitleaks 8.30.1 from their official sources, verify their distributions, install Node 24.18.1, and run `npm ci` inside `frontend`. From the repository root run `pre-commit install`, then `pre-commit run --all-files` to check the configuration. The local hooks check staged whitespace/conflict markers and staged secrets, plus the whole frontend formatting and lint. Their npm tools are locked by the existing lockfile; the scanner checks its exact version. Hooks can be bypassed, so CI remains authoritative. Tests, types and browser runs are deliberately not performed on every commit.

## Branch, pull request and required status

1. From an up-to-date `main`, create a branch: `git switch -c feat/frontend-ci`.
2. Review changes with `git status` and `git diff`, run local checks, then stage and commit only when you decide: `git add <paths>` and `git commit -m "Configure frontend CI"`.
3. Push with `git push -u origin feat/frontend-ci` and open a pull request targeting `main` in GitHub. The agent has not committed or pushed these changes.
4. Open the PR **Checks** tab or repository **Actions** tab to inspect jobs and artifacts. Confirm the successful run corresponds to the current commit; wait for `ci-required`.
5. If supported by the repository's plan and permissions, use **Settings → Rules → Rulesets** or **Settings → Branches** to protect `main`, require status checks, and select `ci-required` after it has appeared from a run. A solo developer can self-review; no second-person approval is required. Check actual plan eligibility and test the rule. If unavailable, apply the same exact-commit check manually and do not claim protection is enforced.

Dependabot proposes weekly npm and Actions updates; review the changes and let them run the same checks. Enable the relevant GitHub settings if necessary. GitHub Actions minutes, artifact storage and branch protection availability depend on repository visibility and account allowance; do not enable paid features to resolve a limit.
