# Test results

Distinguishes **local** verification (December 28, 2026) from **production** checks.

## Local (developer machine, Windows)

| Check | Command / artifact | Result | Date |
| --- | --- | --- | --- |
| Backend unit/integration | `pytest` with PostgreSQL/pgvector (native fixture) | **84 passed** (per [evidence README](../README.md)) | 2026-12-28 |
| Backend coverage | `scripts/check_coverage.py` | **94.58%** lines, **81.20%** branches | 2026-12-28 |
| Frontend unit | `npm run test` / `npm run coverage` | **28 passed**; ~86% lines/branches (V8) | 2026-12-28 (rerun this session: exit 0) |
| Frontend build | `npm run build` | **Success** | 2026-12-28 this session |
| Connected sandbox | `frontend/scripts/sandbox.mjs` | Passed (per evidence README) | 2026-12-28 |
| API liveness + DB readiness (loopback) | `GET /api/v1/health`, `/health/ready` on `127.0.0.1:8799` | **ok** / **ready** against Supabase | 2026-12-28 this session |
| Lint/type (spot) | `npm run build` includes `tsc` | Clean | 2026-12-28 |

Full counters: [coverage.json](../coverage.json).

## CI (GitHub Actions)

Workflow: [.github/workflows/ci.yml](../../../.github/workflows/ci.yml).  
**Hosted green run for `feature/cloud-deployment` was not confirmed in this session** (branch not merged to `main`; protected branch blocked direct push).

## Production smoke (Render API)

| Check | URL | Result | Date |
| --- | --- | --- | --- |
| Health | `https://beyondcode-api.onrender.com/api/v1/health` | **Timeout** (180s, 0 bytes) from release environment | 2026-12-28 |
| Readiness | `https://beyondcode-api.onrender.com/api/v1/health/ready` | Browser showed Render “Application loading” interstitial; not confirmed JSON | 2026-12-28 |
| Render internal probes | Render dashboard logs | Repeated `http_request_finished` ~5s interval after deploy | 2026-12-28 |

Re-test after cold start: first request on free tier may take 30–90s.

## Production (Vercel frontend)

**Not run** — deployment pending GitHub 2FA completion and Supabase publishable key in Vercel env.