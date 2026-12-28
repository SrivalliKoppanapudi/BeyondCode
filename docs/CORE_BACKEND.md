# Core backend operations

This slice implements the R02, R04, R05, R06 and R08 API and local reminder worker. See [API design](API_DESIGN.md) for request and response contracts and [database setup](DATABASE_SETUP.md) for Supabase and Alembic. Supabase bearer tokens establish owner scope for records, saved previews and idempotency keys.

## Configure and run

1. Follow the Supabase database setup. In addition to the API role, provision the separate worker login from a privileged psql session before applying migrations. Set its password interactively with `\password beyondcode_worker`. Leave this login out of other roles.

```sql
CREATE ROLE beyondcode_worker LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
```

2. Set `BEYONDCODE_MIGRATION_URL` through the shell or secret manager. From `backend/`, run the locked setup and apply Alembic revision `0002_core_permissions` once.

```bash
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

3. For account linking, set the bot username without the leading at sign and a high-entropy `BEYONDCODE_TELEGRAM_WEBHOOK_SECRET` on the API. Use Telegram's [setWebhook](https://core.telegram.org/bots/api#setwebhook) method with `url` set to the public HTTPS API URL ending in `/api/v1/telegram/webhook`, `secret_token` set to the same secret, and `allowed_updates` set to `["message"]`. Submit the request using a secret-aware client without recording the bot token in shell history or logs. Obtain a link URL through the authenticated API and open it in a private bot chat.
4. Set `BEYONDCODE_WORKER_DATABASE_URL` to the restricted worker connection with verified TLS. The direct database username is `beyondcode_worker`. For the session pooler it is `beyondcode_worker.PROJECT_REF`. The worker also needs `BEYONDCODE_TELEGRAM_BOT_TOKEN` and `BEYONDCODE_TELEGRAM_APP_URL`, the HTTPS frontend origin. Start a separate process from the same backend directory.

```bash
uv run --locked python -m app.worker
```

The API needs no bot token or worker credentials when deployed independently. PostgreSQL leases last 60 seconds. A job gets at most five provider attempts, with retry delays of 30, 120, 600 and 1,800 seconds, subject to provider backoff and occurrence expiry. A lost provider response can result in a duplicate because Telegram cannot deduplicate an ambiguous send. While the process is stopped or a host sleeps, pending work stays in PostgreSQL and no new deliveries occur. Delivery is best effort. Confirm hosting and the real bot webhook separately before a deployed demo.

## Scheduling and data behavior

The implementation uses a seven-day rolling horizon, the earlier offset for repeated times, and gap-forward resolution for nonexistent local times. Daily slots expire at the next recurrence-local day boundary. One-off occurrences expire 24 hours after their original timestamp. Quiet hours defer eligible occurrences until the next boundary if the occurrence has not expired. A snooze preview returns the exact deferred time to confirm.

Recurring definitions retain their explicit IANA time zone. Profile time zone edits change local dates for future activity and quiet-hour evaluation while preserving explicit recurrence zones and recorded historical dates. Schedule-affecting preferences show affected occurrences before approval and reconcile future unsent occurrences within the update transaction.

Hydration rechecks targets against the owner's recorded logs. A configured serving can supply an omitted amount. Undo recalculates suppression without compressing intervals. A completed generic-habit reminder records a single completion for the current local day. Journal summaries use recorded note bodies and total only explicitly supplied minutes. Direct plan edits update future linked reminders atomically and keep historical occurrences.
