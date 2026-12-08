# BeyondCode

Build your career. Live your life.

BeyondCode is a proactive companion for software professionals, built for the GeeksforGeeks × OpenAI Build with Codex hackathon. Its differentiator is Adaptive Life Orchestration: propose changes to a daily plan as circumstances change, protect fixed commitments and personal time, and apply changes only with user approval.

The planned responsive web app combines professional work mode with a calm personal mode, durable reminders, habits and factual work journaling. Mandatory MVP retrieval uses PostgreSQL + pgvector for semantic journal search, explicit persistent AI memory and curated free resources. Solo-developer scope: 20 days, 1–2 hours per day, zero budget. Existing functionality is preserved; expanded P0 is high risk within 20–40h. Notification delivery is best effort; free-hosting worker and embedding feasibility remain unresolved.

## Documentation

- [PRD](docs/PRD.md): authoritative requirements, priorities and scope.
- [User flows](docs/USER_FLOWS.md): authoritative journeys and acceptance checks.
- [Architecture](docs/ARCHITECTURE.md): review findings, modular monolith, tradeoffs and open decisions.
- [Diagrams](docs/DIAGRAMS.md): nine Mermaid architecture, application, AI, RAG, auth, reminder, planning, CI/CD and deployment views.
- [Database design](docs/DATABASE_DESIGN.md): entities, ownership, constraints, indexes and transaction recovery.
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

Status: design documentation only. No application, setup commands, dependencies, CI workflow or deployment yet; coverage has not been measured. Stack: React/TypeScript, FastAPI, PostgreSQL + pgvector/Supabase Auth, LangGraph and Telegram. Implementation awaits approval. The revised 20-day plan is in the PRD; architecture records scope changes, remaining time-policy decisions and free-tier risks.
