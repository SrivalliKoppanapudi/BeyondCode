# Frontend prototype

User authorization: frontend scaffolding and interactive UI only, received 2026-12-09. This implementation does not change PRD requirements or authorize backend, real Auth, database, embeddings, models, notification delivery, telemetry exporters or deployment. All sample content is fictional. Growth and weekly review are explicitly requested UI previews; production P1 priority is unchanged.

## Run and explore

Use Node.js 24.18.1 and npm, then `cd frontend`, `npm ci`, and `npm run dev`. Open http://127.0.0.1:5173. Explore the demo, review onboarding, and start the sample day. The seeded date is December 9, 2026 in Asia/Kolkata, not a live clock. No environment file or credentials are needed. Navigation uses hash routes so a static host needs no server routing configuration. No hosting has been provisioned.

| Screen | Interactive preview |
|---|---|
| Login and onboarding, R01 | Name entry, loading/error preview, timezone/work/bedtime/interests and independent optional consent controls; no authentication |
| Today, R02 | Timeline, shared water totals and journal notes, planner entry and manual clock-out |
| Assistant, R03/R13/R14 | Scripted replies, failure/retry with preserved input, explicit memory preview/confirm/reject, public sample resources and no-match state |
| Habits and hydration, R04/R05 | Explicit serving log/undo, target progress, daily-habit toggles and reminder snooze/dismiss simulation |
| Journal, R06/R12 | Note create/edit/delete confirmation, explicit optional minutes, date filter, search/no-match/unavailable preview, source excerpt compilation and copy feedback |
| Adaptive planner, R07 | Before/after timelines, per-item reasons, fixed/completed markers, retained durations, stale/conflict/failure states, reject and confirm-before-apply |
| Career growth, R09 | Editable local goal, phased roadmap, selectable milestones, progress and public learning resource |
| Personal mode, R08 | Warm teal theme, optional interest-based suggestion with accept/dismiss, manual work resumption; fixed commitments remain visible |
| Weekly review, R10 | Sample habit/water totals, labeled chart, week selection, absent logs shown as unknown, temporary reflection draft |
| Settings, R01/R13 | Preference change preview/confirm, shared hydration settings, notification preferences, separate privacy toggles, memory inspect/forget/purge and sign-out/reset |

Flagship walkthrough: Today → Rebalance my day → inspect the original and proposed evenings → preview stale/conflict states → refresh → Approve revision → Cancel to retain the plan, or Confirm revision → return to Today. The fixture extends work to 19:00, preserves dinner at 19:30, moves the full walk to 20:00–20:45 and study to 20:45–21:45, and preserves wind-down at 22:30. Arbitrary request text is not interpreted.

## Structure and boundaries

`frontend/src/lib/mock-data.ts` holds typed source fixtures. `model.ts` owns pure mock search/progress/approval behavior. Feature modules render accessible controls; shared UI lives in `components/`, including owned shadcn/ui Button conventions and a Radix dialog wrapper. `styles.css` maps work/personal semantic tokens to Tailwind and layout styles. No generated imagery, remote fonts, analytics or runtime provider requests are used. Public resource links open only when selected and clearly identify their domains.

Hydration, journal notes, approved plan, confirmed memories and theme share in-memory app state. Screen-specific draft fields, habit toggles, goal/milestone edits and notification previews can reset when leaving their screen. Everything resets on refresh or sign-out. Onboarding and schedule preferences are form previews; the seeded timeline/timezone does not regenerate from them. Hydration preferences do update the shared controls. Reminder cards and weekly aggregates are illustrative fixtures, not authoritative projections from logs. Semantic search is explicitly simulated by lexical matching; it does not meet R12. Memory has no embeddings or restart persistence and does not meet R13. No indexing, backend ownership checks or scheduler is implemented. No production acceptance is claimed for these mock interactions.

The local diagnostics buffer retains at most 100 allowlisted UI events: random per-event correlation, operation, outcome and duration. It has no exporter, identifiers, input text, URLs, DOM data or durable storage. The generic error fallback never renders raw error content. LangSmith/Sentry operational integration remains outside this authorization; exporter failure tests are not applicable until an exporter is approved.

## Validation and release limits

Run `npm run lint`, `npm run format:check`, `npm run typecheck`, `npm run coverage`, `npm run build`, and `npm audit`. For browser tests, install Chromium with `npx playwright install chromium`, then `npm run e2e`. Vitest includes all application TS/TSX files, including unimported files, except tests/setup and static entry wiring. Independent line and branch thresholds remain 80%. Browser tests use only local sample data and cover desktop/mobile plan approval, hydration, themes, keyboard and 320px overflow; screenshots remain ignored under `frontend/test-results/`.

The credential-free frontend GitHub Actions workflow installs the locked graph, checks formatting/lint/types, audits dependencies, scans secrets, checks coverage/build and runs Chromium journeys. Its stable `ci-required` status covers frontend jobs only. It is configured but has not run remotely. Account-specific free Actions allowance and branch protections remain unverified. Backend checks, PostgreSQL/pgvector/RAG evaluations, a confirmed Gitleaks history baseline and deployment recovery remain outstanding. Local hooks are configured but must be installed by each developer; see [FRONTEND_CI_GUIDE.md](FRONTEND_CI_GUIDE.md).

Dependencies are pinned in package.json/package-lock.json. ESLint 9 was selected because the installed JSX accessibility plugin does not declare ESLint 10 compatibility; npm reports ESLint 9 as unsupported. The audited graph currently has no reported vulnerabilities, but the lint toolchain needs review when that plugin supports ESLint 10. No peer-dependency override or audit force-fix was used. Exact local results and remaining verification limits are recorded in [CODEX_LOG.md](../CODEX_LOG.md).

The API, database, ERD, AI and nine system diagrams describe the future production system and remain unchanged by this prototype. UI implementation is not evidence for server transactions, private retrieval or durable delivery. Next task: review the frontend and refine prototype behavior within this authorization; request separate approval before any backend or integration work.
