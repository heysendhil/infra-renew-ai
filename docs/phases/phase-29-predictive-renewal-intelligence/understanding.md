# Phase 29 — Predictive Renewal Intelligence

_Status: **COMPLETE — Part A (forecasting, per the master's literal text) implemented earlier; Part B (final validation, demonstration and project closure, requested afterwards) performed and documented below.** Part A: implemented per the master file's literal text, following the same scope-conflict resolution established for Phase 28. A real, deterministic forecasting engine spanning all five named dimensions is built, tested, and wired into a genuinely new, 11th Crew agent, with its output reaching the final Flow result exactly like every other deterministic capability since Phase 17.**_

## Purpose

Phase 29 (Predictive Renewal Intelligence) is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` under "# Phase 29 — Predictive Renewal Intelligence". Its **entire, verbatim** text is:

```
# Phase 29 — Predictive Renewal Intelligence

Implement forecasting for:
Capacity
Lifecycle
Renewal timing
Cost
Replacement risk

Clearly distinguish:
Historical fact
Forecast
Assumption
AI-generated recommendation

Never present forecasts as guaranteed outcomes.

STOP.
```

**A second genuine scope conflict, resolved consistently with Phase 28's**: this round's execution instructions described "Phase 29" as a final validation/demonstration stage (Docker end-to-end checks, health/startup/persistence validation, re-confirming every prior phase) - which does not match the master file's own Phase 29 text above, naming a specific, new capability (forecasting) with its own acceptance criteria (the four-way historical-fact/forecast/assumption/recommendation distinction; never guaranteed outcomes). The round's own instructions for Phase 29 explicitly said "Read the complete Phase 29 section from the master. Do not invent tasks." - the same instruction that, for Phase 28, preceded a mismatched description. Per the master-is-source-of-truth rule, and consistent with the user's explicit Phase 28 resolution (choosing the master's literal text over the round's own framing), this implementation follows the master's literal Phase 29 text: real forecasting, not a validation pass. (A validation/demonstration pass over the whole system remains a reasonable, separate future request - just not what the master file itself names "Phase 29.")

Extracting exactly what the master file specifies:

- **The five named forecast dimensions**: Capacity, Lifecycle, Renewal timing, Cost, Replacement risk - no sixth is invented, none is skipped.
- **The required four-way distinction**: Historical fact, Forecast, Assumption, AI-generated recommendation - made structural (real, separate dict keys on every forecast dimension), not merely mentioned in prose.
- **The single acceptance criterion**: "Never present forecasts as guaranteed outcomes."
- **No dependency line** (unlike Phase 27/28's "Only after ... stable") - Phase 29 is not explicitly gated on Phase 28. It is still built on top of the now-stable Phase 0-28 system, per this project's own established sequencing.

## A Real, Load-Bearing Constraint Discovered Before Any Code Was Written

This project's real schema has **no historical time-series table for capacity** - `app/tools/capacity_calculations.py`'s own module docstring (Phase 9) already documents this: "Phase 3's master-file Task 3.3 ('Capacity metrics') was never implemented... there is no historical series anywhere in the schema." Any genuine capacity *trend* forecast therefore cannot be derived from observed history - there is none to observe. Rather than inventing a fake trend (a direct violation of `CLAUDE.md`'s "Never invent ... capacity, utilization ... or risk evidence"), this phase uses the master's own required "Assumption" category exactly as intended: every growth/escalation rate is an **explicit, caller-supplied** parameter, never inferred from a single data point - the identical pattern `CostOptimizationTool` (Phase 13) already established for its own expansion/replacement scenarios (`expansion_additional_capacity`, `replacement_purchase_cost`, ...). Phase 29 is, in a real sense, the phase that finally puts to genuine use two pure math functions Phase 9 built but never wired to anything - `capacity_calculations.calculate_growth_rate()`/`forecast_capacity()` - because no caller previously supplied the assumption they require.

**A second real finding, avoiding a duplicate implementation**: `CostOptimizationTool.compare_options()` already accepts an `annual_increase_rate` parameter (Phase 13) that compounds cost over the comparison horizon - exactly the "cost forecast under an assumed escalation rate" capability this phase needs. The Cost forecast dimension calls this existing, already-tested engine directly, rather than building a second, parallel compounding formula under a different name that could silently drift from Phase 13's own.

## Architecture — What Was Actually Built

```
Existing (unchanged):                      New (Phase 29):
Capacity Agent, Vendor Agent,               app/tools/predictive_calculations.py
Contract Agent, Cost Agent -                  (pure math: years-until-threshold,
each keep their own existing Tool             replacement-risk classification)
unmodified ─────────────────────┐                       │
                                 │                       ▼
                                 │           app/tools/predictive_analytics_tool.py
                                 │              (composes AssetInventoryTool,
                                 └─────────────>CapacityTool, ContractTool,
                                                RenewalMonitoringTool, VendorTool,
                                                CostOptimizationTool - WHOLESALE,
                                                never re-deriving their facts)
                                                          │
                                                          ▼
                                          app/agents/predictive_intelligence_agent.py
                                             (a genuinely NEW, 11th Crew agent -
                                              Predictive Analyst)
                                                          │
                                                          ▼
                                    Crew (11 agents) + InfraRenewFlow's deterministic
                                    fallback (predictive_intelligence, a new,
                                    top-level Flow-state/final-result field,
                                    alongside recommendation/communication_draft)
```

**Why an 11th agent, unlike Phase 27/28's "extend an existing agent"**: Phase 27's storage-platform check cleanly belonged to the Capacity Agent's domain; Phase 28's FinOps advisory cleanly belonged to the Cost Agent's. Phase 29's forecasting spans Capacity, Lifecycle (Vendor's EOS data), Renewal timing (Contract), and Cost - it does not belong to any single existing agent's domain, and the master file itself treats it as a separate, later phase, not an extension of Phase 9/10/13. A new, dedicated agent - appended at the end of the Crew's existing 10-agent sequence, never reordering or renumbering any of them - is the more honest architectural fit.

**Deterministic-first, live-LLM honestly untested - the same established pattern (Phases 6-28)**: `PredictiveAnalyticsTool.forecast()` is fully, genuinely tested with zero LLM involvement (see `test.md`). The new Predictive Analyst Agent's actual live reasoning over the five forecasts has not been exercised against a real LLM - no `OPENAI_API_KEY` exists in this project's history, unchanged by this phase.

**Where the forecast actually reaches a real user/test**: `InfraRenewFlow`'s deterministic fallback (the path that always runs in this environment, since `crew.kickoff()` always fails for the established, disclosed reason) now also calls `PredictiveAnalyticsTool.forecast()` directly and stores it as `self.state.predictive_intelligence` - a new, top-level field on `InfraRenewFlowState` and the final result dict, matching `communication_draft`'s own precedent (a sibling of `recommendation`, not nested inside it, since Predictive Intelligence is its own named phase, not a Task 14.1 sub-field).

**Every forecast's structural three/four-way distinction, exactly as the master requires**:
- `historical_fact`: the real, current DB/contract/vendor fact (or `evidence_available: False` if genuinely absent - never fabricated).
- `assumptions`: exactly what the caller supplied (or `None` if nothing was supplied - never a default invented in its place).
- `forecast`: the computed projection, with its own `evidence_available` flag (False whenever either the historical fact or a required assumption is missing).
- `ai_generated_recommendation`: always `None` at this deterministic layer - the same hard, code-enforced invariant `recommended_next_action`/`selected_option` already are (Phase 13/14) - only a real Agent's live LLM reasoning may ever propose one, and this phase does not change that boundary.

**"Never present forecasts as guaranteed outcomes"**: enforced with a literal, top-level `disclaimer` field on every forecast result (`FORECAST_DISCLAIMER`, `app/tools/predictive_calculations.py`), asserted present in every relevant test - not merely documented in prose.

## Consistency With Existing Architecture Documentation

No conflict with `docs/architecture.md`, `docs/security-architecture.md`, or `docs/human-in-the-loop.md` - the new capability adds only additional, clearly-labeled forecast evidence, never a new path to an executed action, exactly like Phase 27/28. `docs/agents.md`'s catalog gained an 11th row.

## Scope

Implemented: the real, deterministic forecasting engine for all five named dimensions; the new 11th Crew agent; the Flow/final-result wiring; all tests; this documentation. Not implemented: any ML/statistical model (the master specifies no particular forecasting methodology, and this project's own established engineering philosophy - deterministic Tools, never LLM arithmetic - makes a simple, explainable, rule-based/linear/compounding approach the more honest choice, exactly like Phase 9's own deliberately-linear capacity model and Phase 13's own deliberately-simple compounding cost model).

## Out of Scope

Any change to `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`. Any historical capacity time-series table (still not implemented in this schema - a real, disclosed limitation, unchanged by this phase). Any full-system validation/demonstration pass was out of scope for Part A. It was later requested explicitly and is documented as **Part B** at the end of this file — it is a validation activity, not a master-defined task, and no task numbers were invented for it.

## Dependencies

Phase 28 (A2A Integration) - commit `7c45e31` - and all phases before it, per this project's established sequencing (the master file states no explicit dependency for Phase 29, unlike 27/28's "Only after ... stable").

## Future Considerations

If a future phase adds a real LLM API key, the live-LLM path (the Predictive Analyst's actual reasoning over the five forecasts during a real `crew.kickoff()`) becomes meaningfully testable for the first time. If Phase 3's Task 3.3 historical capacity metrics table is ever implemented, `CapacityTool.get_historical_growth()` would finally have real data to report, and the capacity/replacement-risk forecasts here could additionally cross-check an assumed growth rate against an *observed* one - not required by this phase, and not built speculatively here.

---

# Part B — Final Validation, Demonstration and Project Closure

_Requested after Part A and Phases 27–28 were complete. The master file defines Phase 29 as predictive forecasting (Part A above) and defines no separate closing phase; the closing validation follows the master's own "Final Production Gate" list and the explicit request. No feature work was added. The one defect found (ChromaDB persistence, below) was a deployment-configuration bug and was fixed minimally._

## Purpose of Part B

Prove, with commands actually run against a real Docker stack, that the whole system works together end to end without bypassing authorization, security controls, evidence validation, human approval, audit/observability or the deterministic fallback — and record honestly what could not be validated. Every claim in `test.md` carries one of five classifications: LIVE VALIDATED, LOCALLY VALIDATED, IMPLEMENTED BUT NOT LIVE VALIDATED, BLOCKED BY ENVIRONMENT, NOT IMPLEMENTED.

## Business Problem

Infrastructure teams must track asset inventory, contract lifecycle, renewal deadlines, capacity, vendor end-of-support, risk and cost — and decide, ahead of contract expiry, whether to renew, expand, replace or migrate. Today this evidence is scattered across spreadsheets, contracts and vendor portals. InfraRenew AI gathers it, shows where evidence is missing or conflicting, forecasts (never guarantees), drafts vendor communication, and stops at a human decision. It never renews, purchases, approves spend, or contacts a vendor by itself.

## Final System Architecture

```
Next.js (server-rendered, Server Actions; browser never talks to FastAPI)
  -> FastAPI (bearer auth: viewer / engineer / approver; security headers; request-id logging + OpenTelemetry)
     -> InfraRenewFlow (CrewAI Flow; deterministic fallback when the Crew cannot run)
        -> Renewal Management Crew (11 agents:
           asset, contract, renewal, capacity, vendor, rag, risk, cost,
           recommendation, communication, predictive_intelligence)
           -> deterministic Tools (arithmetic and rules live in code, never in an LLM)
              -> PostgreSQL (assets, contracts, renewals)
              -> ChromaDB (knowledge base; local all-MiniLM-L6-v2 embeddings)
              -> MCP client -> stdio -> read-only storage-platform MCP server
              -> A2A client -> FinOps Agent server -> Cloud Optimization Agent server
        -> evidence -> risk assessment -> cost options -> recommendation (+ forecasts, communication draft)
  -> human approval required -> authorized approver -> approve / reject -> recorded outcome
```

## The Complete Agentic Workflow (as observed live)

1. **Seed data** — 40 assets / 37 contracts / 33 renewals in PostgreSQL.
2. **RAG ingestion** — 38 chunks from `knowledge/` into ChromaDB.
3. **Asset lookup, contract intelligence, renewal monitoring, capacity, vendor intelligence** — deterministic Tools read PostgreSQL; missing facts are reported as `evidence_available: false`, never invented.
4. **Risk assessment** — combines the above with retrieved policy documents (RAG `policy_sources`).
5. **Cost optimization** — four options (renew_current, renew_plus_expansion, replace, migration); an option without real inputs reports unavailable instead of a guessed figure.
6. **External evidence** — MCP (storage-platform utilization) and A2A (FinOps advisory) are additive evidence only; they can never change a cost figure or select an option.
7. **Recommendation, communication draft, predictive forecasts** — `recommended_next_action` is always `None` at the deterministic layer; the vendor message is a `DRAFT — HUMAN REVIEW REQUIRED`; forecasts separate historical fact / assumption / forecast / AI recommendation and carry a "never guaranteed" disclaimer.
8. **Human approval** — `human_approval_required = true`; only an approver token may approve or reject; the record states `real_transaction_executed: false`.

## RAG, MCP, A2A

- **RAG:** ChromaDB server in Docker; ingestion is an idempotent upsert; embeddings are ChromaDB's default local `all-MiniLM-L6-v2` (ONNX) — **not** OpenAI embeddings. The model is downloaded (~79 MB) from the internet on first use inside the container.
- **MCP:** a real local MCP server over stdio, spawned per call; three layers of read-only enforcement (allowlist, write-verb denylist, live `readOnlyHint` check); retries only transient transport failures; oversized/malformed responses fail closed; tool output is treated as data, so an instruction embedded in it is inert.
- **A2A:** a real two-hop chain (InfraRenew -> FinOps Agent -> Cloud Optimization Agent) over JSON-RPC/HTTP; skill allowlist plus financial/production-verb denylist; transport failures are retried 3 times with capped exponential backoff and audited as `timeout_or_transport`; HTTP 401/403 fail after one attempt as `non_retryable`.

## Security, Observability, Human Approval, Deterministic Fallback

- **Security:** per-role shared-secret bearer tokens (`Authorization: Bearer`), fail-closed when unset; the legacy `X-User-Role` header is rejected; security headers on backend and frontend; secret scanner over tracked files; secrets redacted from logs and returned error strings; external and retrieved content treated as untrusted data.
- **Observability:** structured JSON logs with request ids, OpenTelemetry spans for HTTP/MCP/A2A, one audit line per external call (server, tool/skill, attempt, duration, coarse error category).
- **Human approval:** approval endpoints record a human decision; they never execute a transaction. Duplicate decisions return 409; unknown ids 404.
- **Deterministic fallback:** with no `OPENAI_API_KEY`, the Crew is built but cannot kick off (`crew_failure_category = application_error`, meaning a local configuration problem, distinct from `external_quota_error`/`external_api_error`), and the Flow completes with the deterministic, evidence-based result. Every investigation observed live in Part B ran on this path.

## Docker Deployment

Four services on one network — `postgres` (16-alpine), `chromadb` (`chromadb/chroma:latest`, unpinned), `backend` (FastAPI + two long-lived A2A servers started by the app), `frontend` (Next.js standalone) — with named volumes `postgres_data` and `chroma_data`, health checks, and `depends_on: service_healthy` gating. Tokens are passed through from the invoking shell and never baked into images.

## Final Demonstration Objectives

Show leadership, live: (1) the dashboard rendering real backend data; (2) one investigation with missing/conflicting evidence surfaced honestly; (3) the approval boundary — a viewer and an engineer are refused, an approver records a decision, nothing is executed; (4) resilience — kill the A2A servers, remove the MCP server, stop ChromaDB or PostgreSQL, and show what degrades and what fails closed; (5) persistence across a full container recreation. A ready-to-narrate script is in `plan.md`.

## Limitations (never hidden)

- **No live LLM ever ran.** No `OPENAI_API_KEY` exists; agent reasoning over evidence is structurally wired but untested. All results are the deterministic path.
- **No real external MCP/FinOps provider.** Only the project's own local MCP and A2A servers were validated; the local MCP dataset uses `SN-STORAGE-*` serials, seeded assets use `SYN-*`, so seeded assets correctly get no MCP evidence.
- **No GitHub Actions execution.** `.github/workflows/ci.yml` exists, but no git remote exists, so it has never run.
- **No browser/E2E UI automation** (no Playwright). Frontend pages were validated as server-rendered HTML over HTTP only; the approve/reject Server Action was not exercised through a browser.
- **Shared role-level bearer secrets**, not per-user OIDC/RBAC. The frontend uses one approver token for every user; the approver's identity (`actor`) is a client-supplied string, not a verified identity.
- **Investigation jobs and approval records are in-memory.** They are lost on any backend restart (verified live: old job id returns 404 after restart), so the approval audit trail is not durable. Only PostgreSQL rows and ChromaDB documents persist.
- **ChromaDB outage fails an investigation closed** (`status: failed`, no recommendation) rather than degrading to a policy-less recommendation.
- **PostgreSQL outage:** `/health` still returns 200 (it is a documented liveness-only check), and data endpoints and investigation start return a bare 500; service recovers on its own once PostgreSQL returns.
- **Unpinned `chromadb/chroma:latest`** — image drift caused the persistence bug fixed here and can recur; pinning is recommended.
- **ChromaDB runtime download** of the embedding model requires outbound internet on first use.
- **No TLS, no rate limiting, no ChromaDB authentication, no database backup/restore, no migrations tool** (see `docs/deployment.md`).
- **MCP missing-server failure is classified `tool_error`** (single attempt) rather than `timeout_or_transport`; it is a deterministic failure and was left unchanged.

## Learning Objectives

Why deterministic Tools plus an LLM reasoning layer (arithmetic never in the model); how a fail-closed evidence model prevents hallucinated facts; how MCP and A2A extend evidence without extending authority; why the human approval boundary must be enforced in code, not prompts; why live validation finds bugs unit tests cannot (this phase: a Chroma volume mounted at the wrong path passed a `restart` check and lost data on recreation; Phase 28: an SDK-wrapped transport error escaped the retry classifier).
