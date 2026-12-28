# Features and demo walkthrough

## Implemented features (with evidence type)

| Feature | Status | Evidence |
| --- | --- | --- |
| Adaptive planner preview/approve, reminder linkage | Working locally + tests | `test_adaptive`, `sandbox.mjs`, [proposal.png](../proposal.png) |
| Today dashboard, habits/water log/undo | Working locally | `test_core_postgres`, [today.png](../today.png) |
| Journal CRUD + semantic search | Working locally (CPU embeddings) | `test_search`, [semantic.png](../semantic.png) |
| Explicit memory save/forget/recall | Working locally | `test_decisions`, sandbox script |
| Free resource catalog search | Working locally | `test_search` |
| Supabase email/password sign-in (connected build) | Implemented; **hosted login not verified** | `Auth.test.tsx`, `Connected.tsx` |
| Groq assistant scheduling | Partial; graph + validation tested with mocks/fakes | `test_assistant`, `test_chat` |
| Telegram reminders | Code present; **no live worker/webhook** | `test_telegram_delivery` |
| Career growth / weekly review | UI prototype only | `Growth.tsx`, `Review.tsx` |

## Step-by-step demo (judges)

### Option A — Native Windows sandbox (recommended if web not up)

Follow [README — Native Windows x64](../../../README.md#native-windows-x64) then [demo.md](../demo.md) (90 seconds). Uses synthetic signed identity, real Postgres + MiniLM, no Groq/Telegram.

### Option B — Hosted (when Vercel + Render are configured)

1. Open production Vercel URL (see [README.md](README.md)).
2. Sign up / sign in with email (Supabase Auth); confirm Supabase **Site URL** and redirect URLs include the Vercel origin.
3. Complete onboarding (interests, consents).
4. Planner: add an evening activity, link a reminder, set **Busy until**, preview and approve shift.
5. Journal: save a note, run semantic search.
6. Assistant: request a schedule change; expect clarification if date/recurrence missing (see `test_assistant.py`).

### Screenshots (synthetic data)

[proposal.png](../proposal.png) · [today.png](../today.png) · [personal.png](../personal.png) · [semantic.png](../semantic.png)