# Limitations and unverified items

Honest scope for hackathon judging.

## Not deployed or blocked

- **Vercel frontend:** GitHub SMS 2FA interrupted import (`vercel.com/new`). No production SPA URL yet.
- **`main` branch:** Deployment config lives on `feature/cloud-deployment`; merge PR pending CI.
- **Public API smoke:** External HTTP to `https://beyondcode-api.onrender.com` timed out from the release environment despite Render deploy success and internal probe logs. Treat live API as **provisioned but externally unverified** until you confirm in a browser.

## Product / ops gaps

- **Reminder worker + Telegram:** Not running on Render free tier; durable delivery unverified in production.
- **Groq in production:** Key configured on Render; end-to-end consented generation not smoke-tested on public API.
- **Hosted Supabase login:** Publishable key must be set in Vercel; email confirmation and Site URL must match production origin.
- **Cold starts:** Render free services spin down after inactivity; first request may be slow.
- **Career (R09) and weekly review (R10):** Prototype UI only.
- **Full natural-language multi-tool assistant (R03):** Partial; tests cover validation and mocked flows.

## Security hygiene

- **Rotate credentials** if local `backend/.env` was ever exposed in logs or chat (database password, Groq key, migration URL). Repo history was previously scanned with Gitleaks per evidence README; re-scan after release commits.

## Known configuration footguns

- Production requires HTTPS CORS origins only.
- `BEYONDCODE_MIGRATION_URL` in local `.env` must not break API startup (ignored via `extra="ignore"` as of `0d038b6`).
- Empty Telegram env vars should remain unset on Render to avoid validation errors.