# BeyondCode

Build your career. Live your life.

BeyondCode is a proactive companion for software professionals, built for the GeeksforGeeks × OpenAI Build with Codex hackathon. Its differentiator is Adaptive Life Orchestration: propose changes to a daily plan as circumstances change, protect fixed commitments and personal time, and apply changes only with user approval.

The planned responsive web app combines professional work mode with a calm personal mode, durable reminders, habits and factual work journaling. Mandatory MVP retrieval uses PostgreSQL + pgvector for semantic journal search, explicit persistent AI memory and curated free resources. Solo-developer scope: 20 days, 1–2 hours per day, zero budget. Existing functionality is preserved; expanded P0 is high risk within 20–40h. Notification delivery is best effort; free-hosting worker and embedding feasibility remain unresolved.

## Try the database-backed demo

When urgent work takes over an evening, BeyondCode shows what can still fit before bedtime. Review the original and proposed times, then approve or reject. Approval moves linked future alerts in the same PostgreSQL transaction.

[Codex Evidence Pack](docs/evidence/README.md) · [Acceptance matrix](docs/evidence/matrix.md) · [90-second walkthrough](docs/evidence/demo.md)

![Planner preview from a local test account](docs/evidence/proposal.png)

```mermaid
flowchart LR
  Web[React and Vite] --> Auth[Supabase Auth]
  Web --> API[FastAPI with verified JWT]
  API --> Graph[LangGraph]
  Graph -->|consented messages| Groq
  API --> Services[Owner-scoped services]
  Services --> MiniLM[Local ONNX MiniLM]
  Services --> DB[(PostgreSQL and pgvector)]
  Worker[Reminder worker] --> DB
  Worker --> Telegram
```

Use an isolated loopback PostgreSQL instance with pgvector and permission to create test roles and databases. Never point the fixture at a shared database. With Docker available, the following PowerShell commands use the CI image. The local verification used native PostgreSQL instead. Use Node 24, uv 0.14.0 and Python 3.14.11.

```powershell
$pw = [guid]::NewGuid().ToString("N")
docker run --rm -d --name beyondcode-local -p 127.0.0.1:55573:5432 -e "POSTGRES_PASSWORD=$pw" pgvector/pgvector:0.8.2-pg17-bookworm@sha256:feb68f4f15446397d8cac7f4fe48fe4586de83160d1fc48b46283312d1a33966
$env:TEST_POSTGRES_URL = "postgresql+psycopg://postgres:${pw}@127.0.0.1:55573/postgres"
cd frontend
npm ci
npm run build
cd ../backend
uv sync --locked
uv run --locked python -m scripts.model
uv run --locked python -m pytest tests/local_demo.py -s -q
```

Open [the sandbox](http://127.0.0.1:8017) after startup. It migrates a new disposable database and serves the built UI with a temporary signed test identity. Use synthetic data only. Everyone on this machine can access the same demo identity. Reload and reopen after five minutes. No live bot or generation credentials are required. From another terminal in frontend, run `npx playwright install chromium` then `node scripts/sandbox.mjs` against a fresh sandbox. Stop with Ctrl+C, then `docker stop beyondcode-local` if using this container.

## Connected deployment

No verified public deployment. Follow [database setup](docs/DATABASE_SETUP.md) and [worker operations](docs/CORE_BACKEND.md). Supply the migration URL to Alembic only. From backend, run `uv run --locked alembic upgrade head`, install the model as above and start the API as documented below. Run `uv run --locked python -m app.worker` as a separate persistent process using the restricted worker role. Use verified TLS, exact HTTPS CORS origins, and the production web origin in Supabase Site URL and confirmation redirect settings. Configure frontend/.env.example values in an ignored .env.local before building. Only the publishable key belongs in the browser. Set the backend Groq key and an account-listed JSON chat model to enable consented messages. Disable third-party tracing until redaction and quotas are validated.

The sandbox uses the connected controls with a synthetic session. A configured build uses Supabase email and password. Unconfigured development mode retains the earlier isolated design prototype. Career and weekly review remain prototype previews. Delivery requires a running worker. Search indexes up to eight current records per request. See [remaining gaps](docs/evidence/matrix.md).

## Documentation

- [PRD](docs/PRD.md): authoritative requirements, priorities and scope.
- [User flows](docs/USER_FLOWS.md): authoritative journeys and acceptance checks.
- [Architecture](docs/ARCHITECTURE.md): review findings, modular monolith, tradeoffs and open decisions.
- [Diagrams](docs/DIAGRAMS.md): nine Mermaid architecture, application, AI, RAG, auth, reminder, planning, CI/CD and deployment views.
- [Database design](docs/DATABASE_DESIGN.md): entities, ownership, constraints, indexes and transaction recovery.
- [Supabase and database setup](docs/DATABASE_SETUP.md): migration and runtime roles, authentication and local integration testing.
- [ERD](docs/ERD.md): complete P0 Mermaid entity diagram, keys, cardinalities, vector storage and index/constraint inventory.
- [API design](docs/API_DESIGN.md): REST endpoints, validation and request/response contracts.
- [AI workflows](docs/AI_WORKFLOWS.md): LangGraph state, nodes, tools, routing and safety.
- [Testing strategy](docs/TESTING_STRATEGY.md): incremental TDD, all-feature tests, 80% backend/frontend coverage gates, RAG evaluation and GitHub Actions plan.
- [CI/CD](docs/CICD.md): solo branches/PRs, required validation, secure releases, secrets and rollback.
- [Code quality](docs/CODE_QUALITY.md): lint/format/type tools, testing, security scans, dependency maintenance and local hooks.
- [Observability](docs/OBSERVABILITY.md): redacted LangSmith/Sentry, logging, health, database/worker signals and free-tier controls.
- [UI design](docs/UI_DESIGN.md): Figma screen/component handoff, tokens, responsive work/personal themes and interaction states.
- [Agent instructions](AGENTS.md): scope, coding, security and testing rules.
- [Codex log](CODEX_LOG.md): collaboration history and actual verification.

## Run the original frontend prototype locally

Use Node.js 24.18.1 (the local validation version) and npm. From the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173 and select **Explore the demo**. No credentials or environment file are required. Edits are temporary and reset on refresh; use sample content only.

```powershell
npm run lint
npm run format:check
npm run typecheck
npm run coverage
npm run build
npx playwright install chromium
npm run e2e
```

The CI workflow combines frontend and backend foundation checks. Worker, embedding and production release acceptance require additional implementation and evidence.

## Set up the backend environment

Use [uv](https://docs.astral.sh/uv/getting-started/installation/) 0.14.0.

On Windows, install the signed 64-bit [CPython 3.14.11 release](https://www.python.org/downloads/release/python-31411/) for your user. From the repository root in PowerShell:

```powershell
cd backend
uv lock --check --no-managed-python
uv sync --locked --no-managed-python
uv run --locked --no-managed-python python --version
uv pip check
```

On Linux, uv can install the pinned interpreter. From the repository root:

```bash
cd backend
uv python install 3.14.11 --no-bin
uv lock --check
uv sync --locked
uv run --locked python --version
uv pip check
```

`backend/.python-version` pins CPython 3.14.11 for this project. `--no-bin` skips creating interpreter entry points in the user executable directory. The sync creates `backend/.venv` and installs the versions in `backend/uv.lock`. Use `uv run --locked` to run with that interpreter without activating the environment. If your editor asks for a Python executable, select `backend\.venv\Scripts\python.exe` on Windows or `backend/.venv/bin/python` on Linux.

When intentionally changing dependencies, regenerate with `uv lock` and review the manifest and lockfile together.

From `backend/`, copy `.env.example` to `.env` to allow both local Vite origins. Use `Copy-Item .env.example .env` on PowerShell or `cp .env.example .env` on Linux. The two settings are `BEYONDCODE_ENVIRONMENT` (`development`, `testing` or `production`) and `BEYONDCODE_ALLOWED_ORIGINS` (a JSON array of exact origins). Production accepts only HTTPS origins and disables interactive API documentation. An empty origin list permits same-origin use without cross-origin headers.

```bash
uv run --locked python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

See [core backend operations](docs/CORE_BACKEND.md) for Supabase migrations, the reminder worker and Telegram linking.

`GET /api/v1/health` returns `200 {"status":"ok"}`. `GET /api/v1/health/ready` returns 200 when the restricted connection and pgvector capability checks pass, otherwise 503. Open `http://127.0.0.1:8000/docs` in development to inspect the API. Keep `--no-access-log` when launching Uvicorn so its access logger does not record raw URLs or client addresses. The application emits its own redacted JSON request events.

From `backend/`, run the same backend checks used in CI. For the database tests, set `TEST_POSTGRES_URL` as described in [database setup](docs/DATABASE_SETUP.md#verify-locally).

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked bandit -r app scripts
uv run --locked python -m scripts.model
uv run --locked pytest --cov --cov-report=term-missing --cov-report=json:reports/coverage.json --cov-report=xml:reports/coverage.xml
uv run --locked python scripts/check_coverage.py
uv run --locked python scripts/export_audit_requirements.py
uv run --locked pip-audit --strict --no-deps --disable-pip -r reports/audit-requirements.txt
```
