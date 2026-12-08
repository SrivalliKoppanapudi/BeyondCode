# BeyondCode — User Flows
Version 1.1 | Companion to PRD.md | Mandatory retrieval flows added 2026-12-07

## Navigation
Today (default) | Assistant | Routines | Journal | Growth (P1) | Settings. Work/personal mode toggle in header. Mobile bottom navigation may combine secondary pages under More.

## F01 — Onboarding
Entry: new user. Sign in → timezone (detected, editable) → working hours/days and bedtime → optional interests/habits → notification consent and Telegram linking (skippable) → preview daily plan → Today. Empty preferences use no invented health targets. Returning users bypass onboarding. Failed authentication shows retry; denied notifications leave in-app reminders available.

## F02 — Natural-language reminder
Assistant → “Remind me to soak almonds at 10 PM and eat them after waking” → parse two linked reminder candidates → clarify daily versus one-off if recurrence is not explicit → resolve wake time from profile or ask → show preview → confirm → persist definitions and occurrences → show upcoming reminders. Invalid/ambiguous time asks clarification. Failed save shows error, not success. Edit/cancel from Routines. The daily example remains supported after confirmation; linking semantics remain the proposed simple group described in ARCHITECTURE.md.

## F03 — Reminder delivery
Worker claims due occurrence → checks active state, completion and quiet hours → sends Telegram message → records attempt → user opens app or uses supported action → complete/snooze/dismiss → persist result → update dashboard. Quiet hours defer optional reminders; expired reminders may be skipped. Retry transient failures with backoff; deduplicate occurrence claims; disclose that delivery can still duplicate after provider/network failures.

## F04 — Hydration and habit logging
Today or Assistant → “I drank a glass” → use configured serving size or ask → log amount → recalculate progress → suppress future hydration prompts once goal reached. Undo/edit updates progress. Do not compress intervals to force missed intake. User can pause or adjust goal. Generic habit: mark done → suppress remaining reminders for that occurrence.

## F05 — Work journal and summary
Journal or Assistant → enter factual work note → persist → edit if needed → choose daily/weekly range → generate summary from that range → review → copy. No inferred hours or invented tasks. Empty range prompts user to add notes. Provider failure leaves notes intact and allows retry.

## F06 — Adaptive planning (flagship)
Today or Assistant → “I have urgent work until 9 PM” → load remaining plan, timezone, preferences and fixed commitments → identify conflicts → propose revised plan → deterministic validation → display before/after and reasons → approve/reject. Approval checks plan version, updates plan and future reminder occurrences in one transaction; rejection leaves plan unchanged. If no feasible plan, show unresolved conflicts and ask what may move. Completed/past items remain unchanged. Example: defer gym and study, keep dinner and bedtime where feasible.

## F07 — Clock out
Today → Clock out → optionally generate journal summary → switch to personal mode → suppress optional work notifications → show one preference-based leisure suggestion → accept/dismiss. Resume work manually; urgent reminders explicitly marked by user are not silently discarded.

## F08 — Career growth (P1)
Growth or Assistant → enter target role and available time → propose small milestone plan → confirm → persist goal → recommend verified curated free resource → mark progress → update existing plan only with approval. If no resource matches, say so. No invented URLs.

## F09 — Weekly review (P1)
Insights on Today → select week → aggregate logged habits and journal entries → optional factual AI reflection → user chooses adjustments. Missing logs are unknown, not failures.

## F10 — Settings and privacy
Settings → edit timezone, hours, interests, notification channel, quiet hours → preview changes to future occurrences → save. Disconnect Telegram, disable reminders, delete individual logs or account data. Authorization checked on every operation.

## Screen inventory
| Screen | Main elements |
|--- | ---|
| Sign in/onboarding | Auth, essential preferences, skip optional steps |
| Today | Timeline, next reminder, quick habit log, mode toggle, plan proposal |
| Assistant | Chat, action previews, confirmations, error states |
| Routines | Habits, recurring/one-off reminders, edit/snooze/cancel |
| Journal | Notes, date filter, summary preview/copy |
| Journal search (P0) | Semantic query, date filter, source-linked matches, indexing/unavailable states |
| Settings / AI memory (P0) | Consent, enable/disable, confirmed memory list, edit/forget/purge |
| Assistant / Resources (P0) | Curated semantic resource lookup, verified links, no-match state |
| Growth (P1) | Goal, milestones, curated resource |
| Settings | Profile, timezone, quiet hours, notification consent, privacy |

## Demo scenario
Use isolated demo data: onboard → create linked almond reminders → log water → log work → report overtime → compare plan revisions and approve → generate factual work summary (timesheet-style hours only if explicitly logged) → clock out → personal suggestion. Simulated time must not alter real schedules or send actual notifications.

## Cross-cutting acceptance checks
Mobile/desktop usability; no cross-user data access; no duplicate database occurrence; restart persistence; invalid input handled; AI failures recoverable; confirmation before bulk plan changes; no invented journal facts; timezone and quiet-hour correctness.

## F11 — Semantic journal search (P0, R12)
Journal -> enter query and optional date filter -> generate query embedding -> owner-scoped pgvector search -> show ranked excerpts with note date/source -> open/edit source. Saved notes show indexing pending/ready/failed. Edit immediately invalidates old chunks; delete removes source and vectors. If indexing/model unavailable, explain and allow ordinary date browsing; never claim date browsing satisfies semantic search acceptance. No-match returns an empty state, not fabricated notes. Generation over retrieved notes requires existing external-AI disclosure/consent.

## F12 — Persistent AI memory (P0, R13)
Assistant “remember that I prefer short evening study sessions” -> display explicit memory preview -> confirm -> persist versioned memory and embedding job -> available after restart. Settings -> AI memory -> inspect/edit/forget, disable retrieval or purge. Do not auto-save journal content or inferred health facts. Forgotten/disabled/stale memory cannot appear in retrieval or pending actions. A memory can influence a recommendation but never override current preferences, fixed events or action approval. Revalidate source versions/consent at proposal approval.

## F13 — Curated resource retrieval (P0, R14)
Assistant Resources panel -> request a topic -> embed query -> rank active verified free catalog entries -> show a bounded list of title, short description and stored URL -> open link. No match says no match; no invented links. Catalog retrieval is available without a career goal. F08 goals/milestones remain P1 and will reuse this service.

## Additional acceptance checks
Every feature has test-first behavioral/error/isolation coverage; backend/frontend meaningful coverage at least 80% per TESTING_STRATEGY.md. Retrieval cannot leak another user's notes, memories, excerpts, counts or IDs. Delete/edit/consent revocation excludes stale embeddings and proposal context. Free telemetry redaction and quota failure must not block user flows. Privacy settings distinguish external generation consent, local indexing, memory retrieval and optional telemetry export; no consent is inferred from sign-in.
