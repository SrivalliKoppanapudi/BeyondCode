# BeyondCode Diagrams

Design baseline reviewed 2026-12-08. These describe planned behavior, not implemented infrastructure. PRD.md and USER_FLOWS.md define scope; DATABASE_DESIGN.md and ERD.md define storage; CICD.md defines release gates. Mandatory P0: R01–R08/R12–R15. P1 remains preserved backlog. No dependencies or diagram renderer installed in this task.

## 1. High-level system architecture

```mermaid
flowchart LR
    UI["React / TypeScript browser"] -->|Sign in and refresh| AUTH["Supabase Auth"]
    UI -->|HTTPS and JWT| API["FastAPI: verified owner context"]
    subgraph MONO["One modular monolith codebase"]
        API --> SVC["Deterministic domain services"]
        API --> GRAPH["One LangGraph orchestrator"]
        GRAPH -->|Validated allowlisted tools| SVC
        GRAPH --> MODEL["Generation adapter: Groq subject to free quota"]
        SVC --> RET["Scoped retrieval and CPU embeddings"]
        WORKER["Worker entry point: reminder and embedding loops"] --> SVC
    end
    SVC --> DB[("PostgreSQL + pgvector: RLS and owner FKs")]
    RET --> DB
    WORKER --> TG["Telegram adapter / Bot API"]
    API -.-> OBS["Redacted logs; quota-controlled LangSmith / Sentry"]
    WORKER -.-> OBS
```

API and worker are process roles sharing services, not microservices. No browser application-table access, Redis, broker or external vector database. Supabase Auth alone manages credentials. Structured preferences and deterministic services remain authoritative over model output.

## 2. Complete application workflow

```mermaid
flowchart TD
    START["Open BeyondCode"] --> SIGN["Sign in / refresh session"]
    SIGN --> VALID{Valid session?}
    VALID -->|No| RETRY["Auth error / retry"]
    RETRY --> SIGN
    VALID -->|Yes| NEW{Onboarding complete?}
    NEW -->|No| ONBOARD["Timezone, hours, bedtime; optional habits/interests; separate consent; optional Telegram"]
    ONBOARD --> PREVIEW["Preview plan; no invented targets/events"]
    PREVIEW --> TODAY["Today: persisted timeline, progress, notes, next reminder"]
    NEW -->|Yes| TODAY
    TODAY --> CHAT["Assistant: validated intent and clarification"]
    TODAY --> ROUTINE["Routines: habit/reminder CRUD and linked previews"]
    CHAT --> ACTION{Requested behavior}
    ACTION -->|Reminder| RP["Preview / confirm grouped reminders"]
    ROUTINE --> RP
    RP --> SAVE["Atomic source/occurrence commit"]
    SAVE --> DELIVER["Durable worker: quiet hours, leases, attempts"]
    DELIVER --> REMACT["App complete / snooze / dismiss / cancel"]
    REMACT --> TODAY
    ACTION -->|Explicit habit log| HABIT["Commit amount/daily completion; calculate progress; undo supported"]
    ROUTINE --> HABIT
    HABIT --> TODAY
    TODAY --> JOURNAL["Journal: CRUD and explicit minutes"]
    ACTION -->|Work log| JOURNAL
    JOURNAL --> EMB["Consent-enabled durable embedding jobs"]
    EMB --> SEARCH["Owner-scoped semantic journal search / source links"]
    ACTION -->|Search notes| SEARCH
    JOURNAL --> SUMMARY["Full date-range factual daily/weekly summary; review/copy"]
    ACTION -->|Summary| SUMMARY
    ACTION -->|Remember| MEMORY["Explicit memory preview / confirm; inspect/edit/forget"]
    MEMORY --> EMB
    ACTION -->|Resources| RESOURCE["Curated free catalog retrieval / stored links / no match"]
    ACTION -->|Plan change| PLAN["Load remaining plan and enabled memories; propose; validate"]
    PLAN --> DECIDE["Before/after and conflicts; approve or reject"]
    DECIDE -->|Approve feasible current version| COMMIT["Atomic plan and future occurrence update"]
    DECIDE -->|Reject / stale / infeasible| KEEP["Keep live plan; explain or clarify"]
    COMMIT --> TODAY
    KEEP --> TODAY
    TODAY --> CLOCK["Clock out / resume work"]
    CLOCK --> PERSONAL["Calm theme; suppress optional work alerts; one optional activity"]
    PERSONAL --> TODAY
    TODAY --> SETTINGS["Settings: preferences, consent, Telegram, memory and privacy"]
    SETTINGS --> EDIT["Preview future schedule changes; save / disable / purge / delete"]
    EDIT --> TODAY
    TODAY -.-> P1["P1 after P0: career goal/milestones, weekly review, isolated simulated demo"]
```

Every operation verifies identity, ownership, input and consent as applicable; failure preserves committed data and offers retry/direct UI. Search can run without generation; summaries require external-generation disclosure/consent. Indexing failure is separate from source-save success. P1 resource recommendations reuse the mandatory P0 retrieval service. Simulated demo time must never dispatch real notifications.

## 3. LangGraph agent workflow

```mermaid
flowchart TD
    REQUEST["Authenticated message or owned action follow-up"] --> FOLLOW{Confirmation request?}
    FOLLOW -->|Yes| RELOAD["Reload pending action; verify owner, expiry, source and plan versions"]
    RELOAD --> CONFIRM{Valid and explicitly approved?}
    CONFIRM -->|Yes| COMMIT["Domain transaction with idempotency"]
    CONFIRM -->|Rejected / stale| STOP["Reject or conflict; no live mutation"]
    FOLLOW -->|No| CONTEXT["Load minimal authorized context"]
    CONTEXT --> INTENT["Understand intent: strict schema"]
    INTENT --> VALIDATE{Arguments and intent valid?}
    VALIDATE -->|Missing fields| CLARIFY["Persist clarification action; ask user; end request"]
    VALIDATE -->|Invalid model output| REPAIR["At most one repair within total budget"]
    REPAIR --> CHECK{Valid after repair?}
    CHECK -->|No| SAFEFAIL["Safe error; no mutation"]
    CHECK -->|Yes| ROUTE["Allowlisted deterministic routing"]
    VALIDATE -->|Yes| ROUTE
    VALIDATE -->|Unsupported| ANSWER["Explain scope; end"]
    ROUTE --> READ["Read / retrieve / prepare recommendation"]
    READ --> RESULT["Validate provenance, schedule, ownership and bounds"]
    RESULT --> KIND{Result type}
    KIND -->|Reminder / memory / plan proposal| PREVIEW["Persist preview and versions; return confirmation; end"]
    KIND -->|Unambiguous explicit log| COMMIT
    KIND -->|Search / summary / suggestion| RESPOND["Return validated source-linked answer or abstention"]
    KIND -->|Conflict / unavailable| SAFEFAIL
    COMMIT --> SUCCESS["Respond from committed service result"]
```

At most three model calls, five tool calls and 30 seconds per request as proposed bounds. No DB transaction while awaiting model/user. Human follow-up is a new authorized request; durable action/proposal records provide restart survival without an implicit LangGraph checkpointer. Commit success uses deterministic fallback wording if generation fails.

## 4. RAG and vector retrieval workflow

```mermaid
flowchart TD
    WRITE["Owned note / confirmed memory / curated public resource write"] --> CONSENT{Source eligible for indexing?}
    CONSENT -->|No| NOINDEX["Save source only; private indexing disabled"]
    CONSENT -->|Yes| JOB["Transaction: source version plus unique embedding job"]
    JOB --> LEASE["Worker leases job; load current authorized source"]
    LEASE --> ENCODE["Outside transaction: deterministic chunks and pinned CPU encoder"]
    ENCODE --> CURRENT{Source version / consent still current?}
    CURRENT -->|No| CANCEL["Cancel stale job; publish no vectors"]
    CURRENT -->|Yes| PUBLISH["Atomic vector(384) chunks plus successful job"]
    QUERY["Authenticated search query"] --> QV["Same pinned encoder / normalization"]
    QV --> CORPUS{Corpus}
    CORPUS -->|Journal / memory| PRIVATE["RLS + owner + consent + active current source version"]
    CORPUS -->|Resources| PUBLIC["Separate active verified free public catalog"]
    PRIVATE --> RANK["Exact pgvector cosine ranking; threshold; bounded top-k"]
    PUBLIC --> RANK
    PUBLISH --> RANK
    RANK --> HYDRATE["Reload/recheck eligible source; deduplicate; bound excerpts"]
    HYDRATE --> FOUND{Sufficient sources?}
    FOUND -->|No| ABSTAIN["No match; no invented facts or links"]
    FOUND -->|Yes| SOURCES["Search cards / optional consented extractive generation"]
    SOURCES --> CITE["Validate source IDs, excerpts and stored URLs"]
    EDIT["Edit / forget / delete / revoke consent"] --> INVALIDATE["Immediately exclude stale chunks; cancel jobs; invalidate dependent actions"]
    INVALIDATE --> PRIVATE
```

Owner filtering happens before top-k, never by filtering global private results afterward. Public resources are the sole non-personal shared retrieval corpus. No query history, vector API exposure or arbitrary web ingestion. Source-version failure at final approval returns conflict. Date-range work summaries use all eligible notes in that range, not semantic top-k.

## 5. Authentication flow

```mermaid
sequenceDiagram
    actor User
    participant UI as Browser
    participant Auth as Supabase Auth
    participant API as FastAPI
    participant DB as PostgreSQL
    User->>UI: Sign in
    UI->>Auth: Selected supported auth flow
    Auth-->>UI: Session / access token
    UI->>API: HTTPS request + Bearer token
    API->>API: Verify signature, issuer, audience, expiry, subject
    alt Invalid or expired token
        API-->>UI: 401 - no data access
        UI->>Auth: Refresh if session permits
        Auth-->>UI: New token or sign-in required
    else Verified identity
        API->>DB: Begin transaction and set local verified owner context
        API->>DB: Owner-scoped service query under non-bypass role and RLS
        DB-->>API: Owned result or no matching row
        API->>DB: Commit or rollback and discard local context
        API-->>UI: Result or 404 for absent/foreign object
    end
    User->>UI: Sign out / change account
    UI->>Auth: End session
    UI->>UI: Clear private caches, drafts and pending action state
```

Client/model user_id never establishes identity. JWT keys may be cached safely with bounded rotation refresh; failure to verify fails closed. API cannot return private rows through a privileged database credential. Browser application-table access is disabled. Auth-before-onboarding cardinality is one Auth identity to zero or one profile.

## 6. Reminder scheduling and notification flow

```mermaid
flowchart TD
    CONFIRM["User confirms reminder preview"] --> TX["Transaction: definitions, initial occurrences, idempotent result"]
    TX --> EXPAND["Refill rolling horizon on startup/daily; unique slots"]
    EXPAND --> QUEUE[("Persisted occurrences and attempts")]
    QUEUE --> CLAIM["Bounded claim with SKIP LOCKED; lease commit"]
    CLAIM --> CHECK{Still active, current and uncompleted?}
    CHECK -->|No| TERMINAL["Cancel / skip; persist reason"]
    CHECK -->|Yes| SUPPRESS{Target reached or optional work in personal mode?}
    SUPPRESS -->|Yes| TERMINAL
    SUPPRESS -->|No| QUIET{Quiet hours?}
    QUIET -->|Yes| DEFER["Defer due_at; skip if expiry reached"]
    DEFER --> QUEUE
    QUIET -->|No| EXPIRE{Expired?}
    EXPIRE -->|Yes| TERMINAL
    EXPIRE -->|No| ATTEMPT["Final recheck; persist started attempt; no open network transaction"]
    ATTEMPT --> SEND["Telegram send outside transaction"]
    SEND --> OUTCOME{Provider outcome}
    OUTCOME -->|Accepted| DELIVERED["Record acceptance; do not overwrite user terminal state"]
    OUTCOME -->|Transient / ambiguous| BACKOFF["Bounded backoff before expiry; record unknown when needed"]
    BACKOFF --> QUEUE
    OUTCOME -->|Permanent / exhausted| FAILED["Persist failed; redacted failure signal"]
    RESTART["Worker restart / expired lease"] --> RECOVER["Recover due work; unfinished send may be unknown"]
    RECOVER --> QUEUE
    DELIVERED --> USER["Open authenticated app: complete / snooze / dismiss"]
    USER --> QUEUE
```

Cancellation disables future unsent work; urgency does not bypass quiet hours under the proposed policy. Generic completion writes a daily log; hydration completion never invents consumption. Snooze preserves slot identity. Telegram acceptance is not read receipt; post-send crashes can cause duplicate delivery. Paused/sleeping compute retains rows but cannot execute dispatch.

## 7. Adaptive daily planning sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as Today / Assistant
    participant API as FastAPI
    participant Graph as LangGraph
    participant Domain as Planner service
    participant DB as PostgreSQL
    User->>UI: Report schedule change
    UI->>API: Change request + expected plan version
    API->>DB: Load owned remaining plan/preferences/enabled memories
    API->>Graph: Minimal context and interpreted constraints
    Graph->>Domain: Candidate moves and reasons
    Domain->>Domain: Deterministic placement and feasibility validation
    alt Missing information or infeasible
        Domain-->>API: Clarification / explicit conflicts
        API-->>UI: Explain - live plan unchanged
    else Feasible proposal
        API->>DB: Persist immutable before/after and base/source versions
        API-->>UI: Proposal comparison and reasons
        User->>UI: Approve or reject
        UI->>API: Owned proposal decision + idempotency key
        alt Reject
            API->>DB: Mark rejected only
            API-->>UI: Live plan unchanged
        else Approve
            API->>DB: Begin transaction and lock plan and affected reminder rows
            API->>Domain: Recheck owner, expiry, versions, current state and consent
            alt Stale or no longer feasible
                API->>DB: Rollback
                API-->>UI: 409/422 - request fresh review
            else Current and feasible
                API->>DB: Update plan + future unsent occurrences + versions + decision + idempotent result
                API->>DB: Commit all changes atomically
                API-->>UI: Committed plan and affected occurrence count
            end
        end
    end
```

No model call inside the approval transaction. Past/completed/fixed items remain unchanged. Moving today's occurrence does not change the daily recurrence definition; only an explicitly approved recurrence edit increments definition generation and regenerates its future slots.

## 8. CI/CD pipeline

This is the target release pipeline. The current `ci-required` workflow aggregates the frontend, browser, repository security and backend foundation jobs. Database integration, retrieval evaluation and deployment stages apply when those capabilities are implemented. See [CI/CD standards](CICD.md).

```mermaid
flowchart TD
    BRANCH["Small feature branch: tests + code + docs"] --> PR["Pull request and solo self-review"]
    PR --> STATIC["Ruff / mypy / ESLint / Prettier / TypeScript / docs"]
    PR --> SECURITY["Bandit / Gitleaks / pip-audit / npm audit"]
    STATIC --> TEST["Pytest + HTTPX; Vitest + RTL; real PostgreSQL + pgvector"]
    SECURITY --> TEST
    TEST --> EVAL["Offline pinned-encoder RAG evaluations"]
    TEST --> BUILD["Backend package and frontend production builds"]
    EVAL --> E2E["Playwright desktop/mobile with fake external adapters"]
    BUILD --> E2E
    E2E --> GATE{All required checks and separate 80 percent line/branch gates pass?}
    GATE -->|No| FIX["Fix on branch; rerun"]
    FIX --> PR
    GATE -->|Yes| MERGE["Merge to main; validate exact release SHA"]
    MERGE --> RELEASE["Trusted release artifact + explicit deployment authorization"]
    RELEASE --> MIGRATE["Compatibility / backup check; serialized migration"]
    MIGRATE --> DEPLOY["Deploy matching API/worker/frontend release"]
    DEPLOY --> SMOKE{Readiness, worker, embedding and synthetic smoke healthy?}
    SMOKE -->|Yes| RECORD["Record release and sanitized evidence"]
    SMOKE -->|No| ROLLBACK["Pause unsafe dispatch; rollback compatible app or roll forward schema"]
```

No deployment on untrusted PRs or prior to implementation/deployment authorization. Optional eligible SonarQube Cloud/CodeQL are supplemental and not prerequisites. No production credentials or real notifications in validation. See CICD.md for fork trust, artifact provenance and rollback boundaries.

## 9. Deployment architecture

```mermaid
flowchart LR
    USER["User browser"] --> STATIC["Free static frontend host: unselected"]
    USER -->|Auth session| AUTH["Supabase Auth: free eligibility to verify"]
    STATIC -->|Browser HTTPS / JWT requests| API["Free Python API runtime: unselected"]
    subgraph APP["Same release / monolith backend codebase"]
        API
        WORKER["Worker role or sanctioned scheduled batch: unselected"]
        CPU["Pinned local CPU encoder; no separate service"]
        API --> CPU
        WORKER --> CPU
    end
    API -->|Restricted API DB role| DB[("Supabase PostgreSQL + mandatory pgvector")]
    WORKER -->|Restricted worker DB role| DB
    API --> GEN["Groq generation: free quota to verify"]
    WORKER --> TELEGRAM["Telegram Bot API"]
    API -.-> LOGS["Sanitized host logs"]
    WORKER -.-> LOGS
    API -.-> EXPORT["LangSmith / Sentry if zero-spend and redaction verified"]
    MONITOR["One eligible free uptime monitor"] -.->|Permitted health probes only| API
    RELEASE["Authorized GitHub Actions release of validated SHA"] --> STATIC
    RELEASE --> API
    RELEASE --> WORKER
```

Host topology is provisional: API and worker may share one free compute allocation if reliable, or use allowed free process roles; no free worker capability is assumed. CPU work is bounded and cannot starve dispatch. Public Auth/publishable configuration is distinct from server DB/admin/bot/model secrets. No paid host, registry, always-on guarantee, custom domain or extra staging environment is required. If worker/encoder execution cannot fit zero-cost hosting, cloud P0 remains incomplete and must be disclosed; local demonstration is evidence only, not an acceptance waiver.
