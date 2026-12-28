# Architecture

Concise view for judges. Authoritative detail: [docs/ARCHITECTURE.md](../../ARCHITECTURE.md), [docs/DIAGRAMS.md](../../DIAGRAMS.md), [docs/DATABASE_DESIGN.md](../../DATABASE_DESIGN.md).

## Components

```mermaid
flowchart LR
  Web[React SPA Vercel] --> Auth[Supabase Auth]
  Web --> API[FastAPI Render]
  API --> Graph[LangGraph assistant]
  Graph -->|consented| Groq[Groq API]
  API --> MiniLM[Local MiniLM ONNX]
  API --> DB[(Supabase Postgres pgvector)]
  Worker[Reminder worker optional] --> DB
  Worker --> Telegram[Telegram bot optional]
```

## Request path

1. User signs in via Supabase client (`frontend/src/main.tsx` → `Auth`).
2. SPA calls `VITE_API_URL` with `Authorization: Bearer <access_token>`.
3. FastAPI verifies JWT (issuer, audience, asymmetric keys), derives `user_id`, scopes all queries.
4. Domain modules (`backend/app/modules/*`) enforce versions, idempotency, and consent flags.
5. Semantic flows embed queries locally, rank with pgvector; Groq is used only where consent and model config allow.

## Deployment split

| Process | Runtime | Notes |
| --- | --- | --- |
| `uvicorn app.main:create_app` | Render web service | Health: `GET /api/v1/health`, readiness: `GET /api/v1/health/ready` |
| `python -m app.worker` | Not on Render free tier | Telegram reminders need separate always-on worker |
| Static `dist/` | Vercel | Env: `VITE_*` at build time |

## Security boundaries

- Runtime DB role: `beyondcode_api` with `verify-full` TLS and pinned CA (`backend/certs/prod-ca-2021.crt`).
- Migrations: privileged URL **only** for Alembic (`docs/DATABASE_SETUP.md`), never browser or Render runtime.
- CORS: explicit HTTPS origins in `BEYONDCODE_ALLOWED_ORIGINS` (JSON array).