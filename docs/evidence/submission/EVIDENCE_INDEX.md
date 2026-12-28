# Evidence index

## Submission folder (this directory)

| File | Description |
| --- | --- |
| [README.md](README.md) | Overview, URLs, stack, judge steps |
| [CODEX_USAGE.md](CODEX_USAGE.md) | How Codex was used (sourced from logs/Git) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Short architecture |
| [FEATURES_AND_DEMO.md](FEATURES_AND_DEMO.md) | Features + walkthrough |
| [TEST_RESULTS.md](TEST_RESULTS.md) | Local vs production tests |
| [DEPLOYMENT.md](DEPLOYMENT.md) | Hosting instructions (no secrets) |
| [LIMITATIONS.md](LIMITATIONS.md) | Gaps and honesty list |

## Parent evidence pack

| Asset | Path |
| --- | --- |
| Evidence README | [../README.md](../README.md) |
| 90s demo script | [../demo.md](../demo.md) |
| Acceptance matrix | [../matrix.md](../matrix.md) |
| Submission prompt | [../submission-request.txt](../submission-request.txt) |
| Coverage summary JSON | [../coverage.json](../coverage.json) |
| Screenshots | [../proposal.png](../proposal.png), [../today.png](../today.png), [../personal.png](../personal.png), [../semantic.png](../semantic.png) |

## Repository docs

| Topic | Path |
| --- | --- |
| Codex session log | [../../../CODEX_LOG.md](../../../CODEX_LOG.md) |
| Runnable setup | [../../../README.md](../../../README.md) |
| Database setup | [../../DATABASE_SETUP.md](../../DATABASE_SETUP.md) |
| CI | [../../../.github/workflows/ci.yml](../../../.github/workflows/ci.yml) |
| Deploy spec | [../../../render.yaml](../../../render.yaml), [../../../frontend/vercel.json](../../../frontend/vercel.json) |

## Source archive

Sanitized ZIP (if generated): `BeyondCode-submission-source.zip` at repository root — excludes `.env`, `.venv`, `node_modules`, caches, weights, and `frontend/test-results.zip`.

## Live dashboards (operator)

- Render: Blueprint `beyondcode`, service `beyondcode-api`
- Supabase: project `ujkobbraqzohycykaulh`
- Vercel: pending project creation