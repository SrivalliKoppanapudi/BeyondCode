# BeyondCode — Codex hackathon submission

**Build your career. Live your life.** BeyondCode is a proactive companion for software professionals (GeeksforGeeks × OpenAI **Build with Codex**). Its differentiator is **Adaptive Life Orchestration**: when urgent work collides with personal time, it proposes a revised daily plan, protects fixed commitments, and applies calendar and linked reminder changes only after explicit approval.

## Live demo URLs

| Surface | URL | Verification (2026-12-28 IST) |
| --- | --- | --- |
| **API (Render)** | https://beyondcode-api.onrender.com | Blueprint deploy completed on Render (`beyondcode-api`); internal health probes logged `http_request_finished` every 5s. Automated `curl` from the release machine timed out after 180s with 0 bytes (cold start / routing not confirmed externally). |
| **Web (Vercel)** | _Not deployed yet_ | Vercel import blocked on **GitHub SMS 2FA** during `vercel.com/new`. Target production hostname planned: `https://beyondcode-hackathon.vercel.app` (CORS already configured on API for this origin). |

Repository: [SrivalliKoppanapudi/BeyondCode](https://github.com/SrivalliKoppanapudi/BeyondCode)  
Release branch with deployment config: `feature/cloud-deployment` (commit `46981581527bdf3b02ccf6a6d90da6f353fa0cf5` and successors). `main` is branch-protected (PR + `ci-required`).

## Technology stack

| Layer | Choice |
| --- | --- |
| Frontend | React 19, TypeScript, Vite, Tailwind, Vitest, Playwright |
| Backend | FastAPI, Python 3.14, SQLAlchemy, Alembic, LangGraph |
| Data | Supabase PostgreSQL + pgvector (`ujkobbraqzohycykaulh.supabase.co`) |
| Auth | Supabase Auth (browser publishable key + API JWT verification) |
| AI | Groq chat model (consented generation); local MiniLM ONNX embeddings |
| Hosting | Vercel (static SPA), Render (API web service), Supabase (DB/Auth) |

## Architecture (one paragraph)

The browser loads a Vite SPA that signs in with Supabase and calls a FastAPI API with bearer tokens. The API uses owner-scoped services against PostgreSQL (restricted `beyondcode_api` role, pgvector for semantic search). LangGraph assists with scheduling clarification and confirmations; embeddings run locally on the API instance. A separate worker process (not deployed on free Render) handles durable Telegram reminders.

## Key features (honest)

- Adaptive planner with preview/approve and linked reminder moves (verified locally and in integration tests).
- Work journal CRUD, semantic search, explicit memory save/forget (local MiniLM + pgvector).
- Habits/hydration logging, Today dashboard, personal mode clock-out.
- Connected UI (`Auth` + `Connected`) when Supabase env vars are present; isolated prototype/demo otherwise.

See [FEATURES_AND_DEMO.md](FEATURES_AND_DEMO.md), [LIMITATIONS.md](LIMITATIONS.md), and the parent [evidence pack](../README.md).

## Submission checklist for judges

1. Read this file and [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md).
2. Open the repository and optional [sanitized source ZIP](../../../BeyondCode-submission-source.zip) at repo root (if present).
3. Follow [DEPLOYMENT.md](DEPLOYMENT.md) for local or hosted setup (no secrets in repo).
4. Try the [90-second walkthrough](../demo.md) via native Windows sandbox ([README](../../../README.md#native-windows-x64)) if hosted web is unavailable.
5. Review [CODEX_USAGE.md](CODEX_USAGE.md) and [CODEX_LOG.md](../../../CODEX_LOG.md).