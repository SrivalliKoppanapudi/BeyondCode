# Deployment

## Hosted architecture (intended)

| Service | Provider | Name / ID |
| --- | --- | --- |
| API | Render Blueprint `beyondcode` | Web service `beyondcode-api` — https://beyondcode-api.onrender.com |
| SPA | Vercel | Project TBD (`beyondcode-hackathon` suggested) |
| Database + Auth | Supabase | Project `ujkobbraqzohycykaulh` |

Deploy branch: `feature/cloud-deployment` (`render.yaml` until merged to `main`).

## Backend (Render)

From repo root, `render.yaml` defines:

- **rootDir:** `backend`
- **build:** `uv sync --locked --no-dev && .venv/bin/python -m scripts.model`
- **start:** `uvicorn app.main:create_app --factory --host 0.0.0.0 --port $PORT --workers 1 --no-access-log`
- **healthCheckPath:** `/api/v1/health/ready`

### Required environment variables (names only)

| Variable | Purpose |
| --- | --- |
| `BEYONDCODE_ENVIRONMENT` | `production` |
| `BEYONDCODE_SUPABASE_URL` | `https://<project>.supabase.co` |
| `BEYONDCODE_DATABASE_URL` | `postgresql+psycopg://beyondcode_api:…` with `sslmode=verify-full` and `sslrootcert=certs/prod-ca-2021.crt` (relative to `backend/`) |
| `BEYONDCODE_ALLOWED_ORIGINS` | JSON array of exact HTTPS SPA origins |
| `BEYONDCODE_GROQ_API_KEY` | Groq API key (server only) |
| `BEYONDCODE_GROQ_MODEL` | Model id from Groq account listing |

Telegram variables are **optional** for MVP; leave unset if not using the bot.

Local helper (does not print secrets): `python scripts/write_render_env.py <output.json> <https://your-vercel-app>` from `backend/` (operator machine only).

### Migrations

Use privileged `BEYONDCODE_MIGRATION_URL` **only** on operator workstation:

```bash
cd backend && uv run --locked alembic upgrade head
```

Never set migration URL on Render.

## Frontend (Vercel)

- **Root directory:** `frontend`
- **Build:** `npm ci && npm run build` (see `frontend/vercel.json`)
- **Env (build time):** `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`, `VITE_API_URL` (Render API origin, no trailing slash)

After Vercel URL is known, update Render `BEYONDCODE_ALLOWED_ORIGINS` and redeploy API.

### Supabase Auth URLs

In Supabase dashboard → Authentication → URL configuration:

- **Site URL:** production Vercel URL
- **Redirect URLs:** same origin (and local dev if needed)

## GitHub release workflow (optional)

`.github/workflows/release.yml` deploys an exact green `main` SHA to Render/Vercel using repository secrets/variables (`RENDER_SERVICE_ID`, `VERCEL_*`, tokens).

## Merge to `main`

Open PR: `feature/cloud-deployment` → `main` (requires `ci-required`). Remote `main` was **not** updated directly (branch protection).