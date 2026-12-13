# UI Design and Figma Specification

Implementation note (2026-12-10): the user separately authorized all ten frontend prototype screens, including Growth and Weekly Review previews. [FRONTEND_PROTOTYPE.md](FRONTEND_PROTOTYPE.md) records the implementation and limits. This exception permits P1 mock UI routes, without changing production priority or claiming P0 acceptance. The prototype uses the documented theme values, owned shadcn/ui patterns and Radix dialog behavior; no Figma file was created.

Design baseline for P0 R01–R08/R12–R15, preserving P1 backlog. This is a handoff specification, not a Figma file or implemented UI. Product source: PRD.md and USER_FLOWS.md; interaction payloads: API_DESIGN.md. Display source-linked retrieval without exposing implementation terms such as vector dimensions, graph nodes or database job IDs to users.

## Design principles and information architecture

Make the next useful action clear. Show persisted facts and tentative recommendations differently. Never imply a proposal has already changed the schedule. Personal mode reduces work emphasis and optional work alerts while keeping navigation/data accessible. No guilt-based streaks, medical targets or gamified scores. Use familiar labels and neutral error copy.

Primary navigation: Today, Assistant, Routines, Journal, Settings. Growth appears only when P1 is implemented; no broken or teaser destination in P0. Resources is a P0 panel inside Assistant; AI memory is inside Settings and accessible from assistant memory previews. Desktop left rail, persistent header with date/timezone and Work/Personal toggle. Mobile bottom navigation: Today, Assistant, Routines, Journal, More; More opens Settings and future Growth. Highlight selected route with icon + text + active indicator, never color alone. URLs/routes are client-side proposals: /today, /assistant, /routines, /journal, /settings; /growth reserved P1.

## Responsive grid

| Frame | Layout |
|--- | ---|
| Mobile 360/390 px | 4 columns, 16 px gutters/margins, single stack, 56 px header, bottom nav >=64 px plus safe area; no horizontal page scroll |
| Tablet 768 px | 8 columns, 24 px margins/gutters; compact rail or same mobile navigation; timeline above secondary cards |
| Desktop 1440 px | 12 columns, 24 px gutters, 224 px rail; content max-width 1200 px with 32 px padding; Today timeline 8 columns, reminders/habits 4 |

Breakpoints: <768 mobile, 768–1023 tablet, >=1024 desktop. Verify 320 px minimum, 200% text zoom and long localized/user text. Cards collapse in priority order, not hidden data. Comparison uses side-by-side desktop; stacked Before then Proposed on mobile. Dialogs become full-width bottom sheet or full-screen on mobile with accessible close and no obscured keyboard fields. Text lists replace cramped data tables. Respect reduced motion; no animation required to understand a change.

## Design tokens

Use semantic tokens in Figma variables and later Tailwind/CSS variables; themes share component structure and spacing. No dark theme required for P0. Values are proposed defaults, contrast must be measured in design/implementation before acceptance.

| Semantic token | Work | Personal |
|--- | --- | ---|
| bg.canvas | #F8FAFC | #FAF8F5 |
| bg.surface | #FFFFFF | #FFFFFF |
| bg.muted | #F1F5F9 | #F1F5F2 |
| text.primary | #0F172A | #16332F |
| text.secondary | #475569 | #49625D |
| action.primary / on-primary | #1D4ED8 / #FFFFFF | #0F766E / #FFFFFF |
| action.hover | #1E40AF | #115E59 |
| border.default | #CBD5E1 | #C4D3CD |
| border.control | #64748B | #60766D |
| focus.ring | #1D4ED8 | #0F766E |
| status.success | #166534 | #166534 |
| status.warning | #92400E | #92400E |
| status.danger | #B91C1C | #B91C1C |

Color never conveys status alone; use icon and label. Body text >=4.5:1 contrast; large text >=3:1; meaningful control boundaries/focus >=3:1. Disabled states need readable labels and an explanation when appropriate. Decorative border.default is not sufficient as the only interactive control boundary; use border.control/focus tokens.

Typography: system sans stack (no paid font/download dependency); body 16/24 regular, small 14/20, caption 12/16 only for secondary metadata, H1 28/36 semibold desktop/24/32 mobile, H2 20/28 semibold, H3 18/24 medium. Numeric time uses tabular numerals. Spacing scale 4, 8, 12, 16, 24, 32, 48; card padding 16 mobile/24 desktop; radius 8 controls/12 cards/16 dialogs; shadow subtle for overlays only. Controls >=44 px touch height, 8 px gap; visible 2 px focus ring + 2 px offset. Motion 120–180ms for focus/theme transitions, reduced-motion disables nonessential transitions. All icons paired with labels or accessible names; existing lightweight icon system chosen during implementation, no generated imagery required.

## Screen specifications

| Screen / requirements | Content hierarchy and actions | States and constraints |
|--- | --- | ---|
| Sign in R01 | Brand/vision, one selected Supabase sign-in method, privacy/disclosure link, sign-in CTA | Loading, failed/expired sign-in, retry. No frontend password storage or assumed email deliverability. Auth method finalized at implementation feasibility check. |
| Onboarding F01 | Timezone detected/editable -> work days/hours, bedtime and optional wake -> interests/optional habits -> separate AI/indexing/memory choices -> optional Telegram link -> plan preview -> Today | Progress indicator, back/continue, skip only optional steps, inline validation. No invented hydration target/commitments. Timezone local preview; quiet-hour default requires explicit review. |
| Today R02/R07 | Date/timezone and mode -> timeline -> next reminder -> habit progress and quick log -> recent work note -> replan entry | Empty timeline has Add commitment; form title/start/end/fixed-or-flexible/category. Clearly mark fixed/completed items. Display delivery limitation banner when worker offline/sleeping, not a false sent state. |
| Plan comparison F06 | Reported change, base date; Before/Proposed timeline; per-item reason; fixed/past markers; conflicts; Approve/Reject | Approve disabled on unresolved conflict/stale/expired; explain why and allow refresh. After commit update timeline/reminder projection. Failure retains preview; no optimistic bulk reschedule. Mobile sticky actions never cover last change. |
| Assistant R03 | Scrollable messages, bounded composer/send, suggestion chips, action/clarification cards, Resources panel | Thinking/saving distinguished; cancel local pending generation where possible; no false cancel of already committed writes. Confirmation card shows exact reminders/timezone or memory content; separate confirm/reject buttons. Error with retry preserves typed message/action. |
| Routines R04/R05 | Habits and reminders sections; create/edit; recurrence/timezone/quiet-hour preview; linked group label | One-off/daily labels; complete/snooze/dismiss per occurrence, cancel definition separately; generic habit done; water amount explicit/configured serving with visible amount and undo. Show paused/completed/failed delivery accurately. |
| Journal R06/R12 | Add/edit note + optional explicit minutes; date filter; semantic search with optional date bounds; note list; daily/weekly summary preview/copy | Local date/time visible; indexing Pending/Ready/Unavailable badge per source when relevant. Search results show note date, matching excerpt and Open note. No match differs from indexing failure. Copy feedback only after browser copy succeeds. Delete invalidates search immediately. |
| Memory Settings R13 | Enable retrieval/disclosure; confirmed memory list; add/edit/forget; disable versus purge explained | Preview/confirm before save/edit; no auto-save from chat. Saved + indexing pending are distinct. Disable prevents retrieval immediately, purge confirms irreversible deletion. Show retry if indexing failed, no model confidence score presented as fact. |
| Resources R14 | Assistant panel: topic query, result cards (title, description, verified free link) | No goal needed. No match says so. Stored URLs only; open external link with visible domain, accessible new-tab notice if used. Catalog stale/unavailable state distinct from no match. |
| Settings F10 | Profile/work/bedtime/quiet hours; reminder toggle; Telegram status/link/disconnect; AI processing/indexing/memory choices; privacy/delete account | Schedule-affecting edit previews affected future reminders before save. Version conflict asks refresh. Account deletion explains scope and pending cleanup; sign out locally after acceptance. Never expose bot/chat identifiers or provider secrets. |
| Personal mode R08 | Shared app shell in warm/teal tokens; optional work cards less prominent; one interest-based activity with Accept/Dismiss; Resume work | Do not hide journal or fixed commitments; announce mode change. Urgent user-marked alerts remain subject to quiet hours. No modal pressure to accept leisure suggestion; suggestion acceptance does not alter plan without approval. |

Factual summaries show source note links and explicit duration total only if logged. Retrieved RAG answers show sources as navigable chips/cards. Personal memories are labeled as saved preferences, with inspect/forget access; they do not masquerade as current instructions. Assistant retrieved content is rendered as safe text/limited sanitized Markdown, never raw HTML or executable link schemes.

## Reusable component inventory

- AppShell, DesktopRail, MobileNav/MoreSheet, Header, ModeToggle, TimezoneLabel, PageHeading.
- Button variants primary/secondary/tertiary/danger; IconButton accessible label; TextField/TextArea/Select/Checkbox/Switch; TimeField/DateRange; FormField with help/error text; fieldset for grouped controls.
- SurfaceCard, SectionHeader, EmptyState, InlineAlert, StatusBadge, Skeleton, Toast/LiveRegion, ErrorBoundary fallback, Dialog/Sheet, ConfirmDialog.
- TimelineItem with fixed/flexible/completed variants; PlanComparison; ChangeReason; ConflictList; ApprovalActions.
- ReminderCard, RecurrencePreview, GroupLabel, DeliveryStatus; HabitProgress with labeled numeric total, QuantityInput and UndoAction; WorkNoteCard/Editor and SummaryPreview/CopyAction.
- AssistantMessage, Composer, ClarificationCard, ActionPreviewCard, SourceChip, SearchBox, SearchResultCard, IndexingStatus, MemoryCard and ResourceCard.

Figma variants for controls: default, hover, focus-visible, pressed, disabled, loading, invalid; inputs additionally empty/filled/read-only. Domain cards: empty/content/pending/failed/stale/completed where applicable. Use auto-layout, semantic token bindings and content-sized text; avoid detached one-off button styles.

## Interaction states and copy

| State | Required behavior |
|--- | ---|
| Initial loading | Bounded skeleton and accessible busy status; never placeholder personal facts |
| Empty | Explain absence and offer one next action: “No notes for this date. Add a note.” |
| Pending write | Disable duplicate submit, preserve input, show Saving; use same idempotency key on retry |
| Success | Update from committed response; concise status; undo where supported; avoid success toast before commit |
| Validation | Inline field message + error summary linked to first invalid input; preserve values |
| Service failure/offline | Persistent inline explanation with retry and direct UI/date browsing fallback; no offline write queue promised |
| Partial indexing | “Saved. Search indexing is pending.” Source remains editable; saved source is not lost |
| No semantic match | “No matching notes found.” Suggest query/date change, never invent results |
| Stale proposal | “Your plan changed. Review a fresh proposal.” Keep old comparison read-only and approval disabled |
| Infeasible plan | List specific conflicts, ask what can move; no silent omission of gym/study |
| Destructive action | Name object/scope, explicit cancel/confirm; focus defaults to safe action; account purge clearly distinct from disabling retrieval |
| Permission/session expiry | Clear session prompt, prevent stale data flash, clear user-specific state on sign-out/account change |
| Provider quota/host sleep | Explain unavailable capability and remaining usable actions; no guaranteed delivery claim |

Keyboard and accessibility: landmark regions, skip link, one H1, real buttons/links, associated labels, aria-describedby for help/errors, polite live announcements for saves/search, assertive only for blocking errors. Modal traps focus/restores opener; Escape closes safe overlays without losing confirmed writes; lists and timelines retain logical reading order. Enter submits single-line queries; multiline composer uses explicit Send and documented shortcut, no accidental note submission. Do not rely on drag/drop for scheduling; editable time fields provide keyboard path. Display user's timezone beside scheduling inputs and resolved times in previews.

## Figma handoff and acceptance

Suggested Figma pages: 00 Foundations (tokens/type/grid), 01 Components (variants), 02 P0 Work desktop, 03 P0 Personal desktop, 04 Mobile, 05 Flows and States, 06 P1 Backlog. Frames use requirement/flow IDs, e.g. F06_PlanProposal_Conflict_Mobile. Build prototypes for onboarding -> Today; linked-reminder preview/confirm; water log/undo; note -> search; memory confirm/forget; resource no match; overtime comparison/approve/stale; clock-out/resume. Include error/empty/loading frames, not just ideal screens.

P1 Growth retains goal/milestone/resource screens (reusing P0 retrieval); weekly review retains unknown-log handling; simulated demo retains isolated clock/no real notifications. Do not add these routes before their implementation gate. No Figma API/plugin action requested or performed.

Acceptance: 360/390/768/1440 frames, 320px overflow and 200% zoom checks; measured contrast; keyboard walkthrough/focus restoration; explicit source/consent/deletion states; no false save/send/approval success. Vitest/RTL verifies components and states; Playwright covers critical desktop/mobile interactions per TESTING_STRATEGY.md. Design diagrams are guides, not evidence that an accessible UI has been implemented.

## Appearance requirements (approved 2026-12-10)

The prototype offers Light, Dark and System appearance in Settings, plus a header toggle between the resolved light and dark appearances. System follows changes in the device preference. The selected preference persists locally and is independent of work/personal mode; all four combinations retain the existing mode accents. Dark surfaces use near-black semantic tokens with legible text, controls and focus indicators. Appearance is a browser preference, not an account setting or a production integration. Today provides a local assistant draft, shared career-goal progress, hydration actions and a visible upcoming reminder; the planner retains its explicit approval workflow.
