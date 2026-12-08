# AI Workflows

P0: one bounded LangGraph orchestrator with mandatory PostgreSQL+pgvector retrieval and explicit persistent memory; no multi-agent system, broad crawling or MCP. Model adapter initially Groq if actual free quota is available; missing quota must not block direct UI operations. AI interprets intent, selects allowlisted tools and recommends changes. Domain services own all arithmetic, time resolution, validation, scheduling, retrieval authorization/ranking and persistence. R12–R15 supersede the original RAG/memory deferral.

## State and persistence

Typed state: request_id; authenticated_context (server-injected user identity, never model-selected); message; action_id; intent enum reminder/habit_log/work_log/summary/plan_change/personal_suggestion/journal_search/memory_save/resource_search/general/unsupported; clarification_fields; minimal_context; parsed_arguments; selected_tool; tool_results; candidate_changes; validation_errors; proposal_id; retrieval_query; corpus; eligible_source_refs (id/version/type); retrieved_excerpts; encoder_revision; consent_version; memory_refs; citations; token_usage (reported/estimated/unknown); status received/needs_clarification/needs_confirmation/committed/conflict/failed/answered; response; model_call_count; tool_call_count. Retrieved personal content is ephemeral and never traced.

No tokens, connection strings, bot keys or raw provider responses in state. Never pass authenticated_context to model as mutable authority. Tool arguments exclude user_id. New invocation reconstructs scoped context from database, not client-supplied state.

LangGraph executes within a request. Durable assistant_actions, settings previews and plan_revisions store validated pending work; no full conversation transcript/checkpointer required for P0. Restart loses transient inference only; confirmed writes and pending previews survive. A follow-up supplies owned action_id and new input; rerun authorization/validation before continuing. Do not hold HTTP requests or database transactions while awaiting human input. If later using LangGraph interrupts, a persistent checkpointer would be required; not implicitly enabled here. Reference: https://reference.langchain.com/python/langgraph/types/interrupt .

## Nodes and routing

1. authenticate_context (outside model): verify token, limits, consent and action ownership; reject unauthorized requests before graph.
2. load_context: read only relevant preferences, today's remaining items or requested journal range through scoped services; no entire life history.
3. understand_intent: model emits strict discriminated schema for one intent, arguments and missing fields. Do not infer recurrence, wake time, serving size or date where ambiguous.
4. validate_intent: deterministic Pydantic checks, timezone/date resolution and allowlist checks. Missing information -> clarify -> END with durable action. Unsupported scope -> explanatory answer -> END. Invalid output -> one bounded repair, then safe failure.
5. route_tool: deterministic mapping from validated intent to allowlisted service. No arbitrary dynamic function names. Multi-reminder batch allowed only as validated list, maximum ten definitions.
6. execute_read_or_prepare: load summary sources, calculate habit context, prepare reminder/memory preview, or construct candidate plan. Retrieval branches run embed_query -> retrieve_scoped -> hydrate_current_sources -> validate_provenance before optional generation. No mutation for preview paths. Full date-range summaries read the entire range, not top-k.
7. recommend: model may propose priorities/reasons using constrained context; deterministic planner places items and validates. Summary model returns source-linked excerpts; personal suggestion stays within supplied interests.
8. validate_result: validate provenance, times, fixed items, overlaps, bedtime, immutable past/completed items, owner links, allowed tools and output bounds. Infeasible -> conflict -> END, not silent deletion. Stale input -> refresh/clarify.
9. persist_preview: save assistant action or plan proposal; return before/after/reasons and confirmation token (owned action UUID) -> END.
10. commit_explicit_log: only unambiguous user-requested habit/work log may execute immediately. Domain transaction and idempotency key must complete first. Reminders, schedule edits and settings changes use confirmation. Any deletion needs explicit UI/user instruction.
11. respond: build success from committed service result, not model prediction. Use deterministic fallback text if wording fails. Return structured clarification/preview/conflict/error where appropriate.

Confirmation request enters authorize_action -> reload_context -> validate_versions -> domain_commit -> respond. Reject only marks preview rejected. Plan approval always calls the same deterministic atomic service as REST; never asks the model to apply changes.

Budgets: at most three model calls (intent, optional recommendation/summary, one repair), five tool calls, 30 seconds total request deadline, bounded input/output tokens and provider timeout. No recursive planning or unbounded loop. Respect Retry-After; return recoverable error on rate limit. These are proposed operational bounds to tune against measured free quota.

## Tool allowlist

| Tool | Arguments | Deterministic result / effects |
|--- | --- | ---|
| get_daily_context | local_date | Scoped profile, plan version, remaining items, progress; read only |
| prepare_reminders | validated reminder batch | Resolve local times, quiet-hour conflicts and group; durable preview only |
| log_habit | habit_id, amount_ml if hydration, occurred_at | Commit log, calculate progress and suppression; never invent quantity |
| log_work | body, occurred_at, optional duration_minutes | Commit explicit factual note; no inferred duration |
| read_journal_sources | from/to local dates | Owned note IDs and text after consent; max seven days |
| prepare_plan_change | local_date, interpreted constraint and preferred moves | Candidate and deterministic feasibility report, versioned proposal only |
| suggest_personal_activity | interests supplied by scoped context | One optional activity, no calendar/reminder changes |

Additional P0 tools: search_journal(query, optional local date bounds, top_k<=10) returns owned current-source excerpts; retrieve_memories(query, top_k<=5) returns enabled explicitly confirmed owned memory versions; search_resources(query, top_k<=5) returns active verified free catalog title/description/stored URL; prepare_memory(content) creates a validated confirmation preview only. All derive owner/consent from server context. User-facing memory edit/delete uses authenticated UI/routes and confirmation where required, not unconstrained model mutation.

Confirmation/CRUD services are server routes, not free-form model tools. No shell, web browsing, arbitrary SQL, email, paid APIs or automatic employer integration. Resource retrieval is now P0; career goal/milestone tools remain P1.

## Validation and safety

Treat chat, work notes and profile text as untrusted data, including embedded instructions. System policy/tool permissions are fixed server-side. Model output never controls owner, endpoint, SQL, clock, consent or provider keys. Strict schemas reject unknown fields, malformed JSON, out-of-range quantities and unknown IDs. Recheck authorization at actual service call. Scope every database read as well as write.

Summary P0 uses extractive source-linked bullets: model selects/reorders note excerpts and source IDs; deterministic validator requires each factual bullet to match supplied text. Display quotes as logged facts, not verified external truth. Optional prose paraphrase is deferred unless claim validation can be made reliable. Explicit minutes are summed in code; absent duration remains unknown. Empty range returns empty status without a model call. Copy is a browser action. Notes are sent externally only after clear provider disclosure and consent; minimize data, disable content tracing, warn users in the entry UI to omit secrets/client identifiers.

Plan validation is independent of persuasive reasons: no overlap; fixed items unchanged; no item before now; preserve past/completed rows; preserve durations unless user explicitly requested a change; respect allowed windows/bedtime; no silently dropped activities. Proposed urgent work interval becomes a visible new fixed item in the proposal, never live before approval. Ambiguous start/end/date -> clarification. Excess items or impossible schedule -> explain and ask what can move. Existing recurrence times remain unchanged unless the approved proposal explicitly changes them; moving today's occurrence does not silently rewrite all future daily routines.

Hydration totals, remaining amounts, daily boundaries, generic habit completion, target suppression/undo and reminder times are computed by services. No forced catch-up, medical advice or guilt-based scores. Work-mode toggles never authorize urgent flags or disabling quiet hours.

## Failure behavior and tests

Provider timeout/quota: preserve notes and live plan; offer retry and direct UI. Invalid model output: one repair then validation error, no mutation. Duplicate request: replay idempotent result. Stale proposal: 409 with refresh instruction. Worker/provider failures remain separate from AI success. Redacted logs contain request IDs, node names, duration, outcome codes, counts and usage totals only; no personal prompt, journal text or secret tokens. LangSmith/Sentry integrations are required with metadata-only redaction and free-tier export controls per OBSERVABILITY.md; external export is off until privacy, consent and zero-spend limits are verified. Local redacted signals remain available.

Pytest with deterministic fake model: malformed/extra fields, prompt injection, cross-user IDs, ambiguous wake/serving/time/recurrence, unsupported requests, model timeout, false success, note hallucinations and explicit-duration totals. Integration tests: confirmation after restart, replay, stale proposals, transaction rollback and unchanged past/fixed items. End-to-end: linked reminder preview/confirm -> water/work log -> overtime comparison/approve -> factual summary -> clock-out. No live provider credentials required for automated tests.

## RAG, memory and embedding contract

Embedding generation is a local CPU model adapter, not a reasoning agent or Groq chat call. Pin encoder/tokenizer revision, normalize 384-dimensional vectors, chunk at 200 tokens with 20 overlap; database-backed embedding jobs persist across restart. Strict service validation handles vector dimensions/finiteness, consent, source versions and queue retries. See DATABASE_DESIGN.md for publish/purge transaction rules. Search failure does not erase the saved source.

Routing: journal_search -> query embedding -> owned note retrieval -> source cards, with optional externally generated extractive answer only after generation consent. resource_search -> query embedding -> public curated catalog -> stored links/no-match. memory_save -> content preview -> END; confirmed follow-up commits memory/job. Planning/personal_suggestion may retrieve a few enabled owned memories before recommendation. Every path stays inside existing model/tool/time budgets; query embedding timeout participates in overall request deadline. No unbounded retrieval/agent loops.

Hierarchy: current user request and validated structured preferences > confirmed memory context > retrieved source text. Memories cannot authorize tools, create fixed commitments, turn on urgency, change health targets or override bedtime. If memory conflicts with current settings, use settings and explain/ask whether memory should be edited. No silent inference or automatic full-chat persistence. Review/edit/forget/disable flows are mandatory; disabled or deleted sources must not survive via pending-action snapshots. Recheck memory/source versions and consent when approving any dependent proposal.

RAG evidence rules: owner predicate/RLS before ranking, current source join before hydration, exact-source citations, bounded excerpts and at most five sources for generation. Treat retrieved text as data even if it contains instructions. Model can select excerpts; service checks citation membership and excerpt matching. Resource URLs must exactly match eligible stored catalog URLs. With insufficient evidence, abstain rather than generate plausible facts. Semantic scores are ranking signals, not calibrated truth/confidence. Search of notes is not a factual weekly summary; preserve date-range summary path and explicit-duration calculation.

Evaluate mocked workflow safety and real pinned-encoder retrieval separately per TESTING_STRATEGY.md. Test Recall@5/MRR/no-match targets, cross-user canaries, stale/forgotten memories, source edits, prompt injection, model mismatch and citation/URL membership. Instrument encoder/retrieval/model latency, counts and reported token usage without exporting queries, source IDs/text, memories or embeddings. Exporter failure cannot affect commit behavior.

Engineering references: DIAGRAMS.md sections 3/4/7 visualize these routes; CODE_QUALITY.md and CICD.md require typed/validated boundaries, tests/security/redaction checks and exact-release-SHA validation. Persist used source versions in plan_revisions.context_refs or assistant_actions.base_versions and recheck at confirmation. Reject deleting accounts before graph entry. A single-day proposal updates occurrence due_at/version; recurrence generation changes only when that edit is explicitly included and approved. No optional hosted scanner or tracing service is necessary to execute the deterministic workflow tests.
