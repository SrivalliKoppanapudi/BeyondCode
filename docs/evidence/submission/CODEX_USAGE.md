# Codex usage during BeyondCode development

This document summarizes **documented** Codex collaboration. It does not invent prompts or chat transcripts. Primary sources: [CODEX_LOG.md](../../../CODEX_LOG.md), Git history on `main` and `feature/cloud-deployment`, and the parent [evidence README](../README.md).

## How Codex was used

| Phase | What Codex did | Evidence |
| --- | --- | --- |
| Requirements & design | Read PRD/flows; produced architecture, API, database, AI workflow, testing, CI, and diagram docs | Commits from 2026-12-07–08; `docs/*.md` |
| Frontend prototype | Scaffolded Vite app, ten screens, Vitest/Playwright, fixtures | `CODEX_LOG.md` 2026-12-09–10; `frontend/` |
| Backend foundation | FastAPI app shell, settings, health, CI hooks | `f79eb92`, `feature/backend-foundation` |
| Database & auth | Alembic through `0005_index`, Supabase JWT verification, profiles API | `f3ef90b` |
| Core domain | Planner, journal, search, habits, assistant graph, worker code | `532b63f`, `feat/core-business-apis` |
| Integration & local demo | Connected UI, native Windows launcher, sandbox journey, regression fixes | `CODEX_LOG.md` Dec 25–28; `backend/scripts/native.ps1`, `frontend/scripts/sandbox.mjs` |
| Release (this session) | Inspected deploy config; Render Blueprint deploy; branch `feature/cloud-deployment`; evidence pack | Commits `24ca361`–`4698158`; Grok Build agent 2026-12-28 |

## Planning and iteration

- Scope stayed aligned to solo MVP: mock UI first, then incremental backend slices with tests (TDD described in `docs/TESTING_STRATEGY.md`).
- Codex iterated on failing schedule/assistant tests (`test_assistant.py`), PostgreSQL readiness on Windows, and Playwright sandbox stability (see `docs/evidence/README.md` “Final regression checks”).
- Deployment was planned in `render.yaml`, `frontend/vercel.json`, and `.github/workflows/release.yml` before cloud verification.

## Debugging examples (from logs, not fabricated)

- **Settings vs `.env`:** `BEYONDCODE_MIGRATION_URL` in local `.env` blocked API startup until `extra="ignore"` was added (`0d038b6`).
- **Windows PostgreSQL cold start:** connection timeouts until readiness retries (`docs/evidence/README.md`).
- **Mermaid diagram parse errors:** semicolons removed from sequence labels (`CODEX_LOG.md` 2026-12-08).

## Model and effort discipline

- Application LLM: operator-configured **Groq** model from account listing (`BEYONDCODE_GROQ_MODEL`); generation requires explicit consent in the product.
- Embeddings: pinned **all-MiniLM-L6-v2** CPU ONNX (`backend/scripts/model.py`).
- Codex model labels in older log entries are marked “unknown” where not recorded; this release session used the Cursor agent named in commit trailers where present.

## What Codex did **not** do

- No fabricated screenshots, fake test counts, or claimed hosted CI green without runs.
- No commits of `.env`, migration passwords, or Groq keys to Git (local operator scripts are gitignored outputs only).