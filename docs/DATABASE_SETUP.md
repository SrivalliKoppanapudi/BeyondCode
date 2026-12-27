# Supabase database and authentication setup

One Supabase project provides hosted PostgreSQL, pgvector and Auth. The API connects through a restricted PostgreSQL login and verifies access tokens from the project's public signing keys. The configured browser signs in with the Supabase client. Apply through 0005_index and see the [release notes](evidence/README.md) for local model setup.

## Configure the project

1. Create or select a free Supabase project. In **Authentication → JWT Signing Keys**, make an asymmetric ES256 or RS256 key current. An existing legacy HS256 project must issue fresh user tokens after the switch. The API accepts an authenticated user access token from the selected project.
2. In the dashboard's **Connect** dialog copy the direct connection details, or the shared **Session pooler** details for IPv4. Download the database CA certificate. Use `sslmode=verify-full` and `sslrootcert` with the actual CA path. URL-encode passwords and parameter values when composing connection URLs.
3. From a privileged `psql` connection, run the statement below once. Use `\password beyondcode_api` in `psql` to enter a unique password interactively. Set the worker password separately with `\password beyondcode_worker`. Keep both roles out of all other role memberships, especially migration and Supabase administrative roles.

```sql
CREATE ROLE beyondcode_api LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
CREATE ROLE beyondcode_worker LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
```

4. From `backend/`, set `BEYONDCODE_MIGRATION_URL` in the shell or secret manager to the privileged connection, with scheme `postgresql+psycopg://`. Use the dashboard's privileged username (for the session pooler it normally has a project suffix). Run:

```bash
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked alembic current
```

The migration expects Supabase's existing `auth.users` table. It installs the vector extension under `extensions` and places application tables under the private `beyondcode` schema. If an existing vector installation is in another schema, reconcile it with the database administrator before running this migration. Keep `beyondcode` out of the Data API's exposed schemas. Supabase browser roles receive no application-table privileges. Avoid running downgrade on a deployed database. The local suite exercises downgrade only against a disposable database.

5. Copy `backend/.env.example` to `backend/.env`. Set `BEYONDCODE_SUPABASE_URL` to the project HTTPS origin and `BEYONDCODE_DATABASE_URL` to the restricted connection. For a direct connection, the username is `beyondcode_api`. For the shared session pooler, use `beyondcode_api.PROJECT_REF`. Use the TLS settings from step 2. Set an explicit HTTPS frontend origin in production. Keep the privileged migration connection separate from the runtime and browser environments. No Auth admin key or JWT signing secret is needed by this API.
6. Start the API using [the README command](../README.md#set-up-the-backend-environment). Readiness returns 200 only after the restricted connection, schema capability and pgvector probe succeed. Sign in to Supabase with an isolated test account, then send its access token in an `Authorization: Bearer` header. Use a new UUID `Idempotency-Key` for each logical onboarding or settings-preview request.

Official references: [Postgres connections](https://supabase.com/docs/guides/database/connecting-to-postgres), [database TLS and CA certificates](https://supabase.com/docs/guides/database/psql), [JWT signing keys](https://supabase.com/docs/guides/auth/signing-keys).

## Verify locally

Start a disposable PostgreSQL server with pgvector installed. CI uses `pgvector/pgvector:0.8.2-pg17-bookworm` pinned by digest. Set `TEST_POSTGRES_URL` to its loopback admin connection, using `postgresql+psycopg://`. The suite creates a randomly named database, a minimal `auth.users` fixture, and narrow test roles if absent. It tests migrations with real PostgreSQL, runs API and RLS checks under the restricted login, downgrades and drops that test database. Do not point it at a development database containing user data. The fixture rejects non-loopback hosts.

```bash
uv run --locked pytest --cov --cov-report=json:reports/coverage.json --cov-report=xml:reports/coverage.xml
uv run --locked python scripts/check_coverage.py
```

On Windows, if system policy rejects Psycopg's bundled native wrapper, Psycopg also supports `PSYCOPG_IMPL=python` with the `bin` directory of a trusted PostgreSQL installation on `PATH`. This still uses native libpq and the same PostgreSQL server. The CI job uses the locked binary package on Linux.

## Implemented API

- `GET /api/v1/me` returns the authenticated user's profile, or 404 before onboarding.
- `POST /api/v1/onboarding` creates the profile, explicitly selected habits and an empty plan in one transaction. It requires an idempotency key.
- `POST /api/v1/settings/previews` stores a versioned, expiring confirmation preview and requires an idempotency key.
- `PATCH /api/v1/me` updates preferences with an expected version. Schedule-affecting fields also require a matching owned preview. The API reconciles eligible future reminder occurrences in the same transaction. See [core backend operations](CORE_BACKEND.md) for worker and Telegram setup.
- `GET /api/v1/health` and `GET /api/v1/health/ready` provide liveness and PostgreSQL/pgvector readiness.
