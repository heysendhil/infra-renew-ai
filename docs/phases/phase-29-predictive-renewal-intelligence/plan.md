# Phase 29 — Predictive Renewal Intelligence

_Status: **COMPLETE.** Part A (forecasting) implemented per the master file's literal text (see `understanding.md`). Part B (final validation, demonstration and project closure) executed and recorded below; results and classifications are in `test.md`._

## Phase Objective

Per the master file's entire, literal text (see `understanding.md`): implement forecasting for Capacity, Lifecycle, Renewal timing, Cost, and Replacement risk, clearly distinguishing Historical fact/Forecast/Assumption/AI-generated recommendation, never presenting a forecast as guaranteed. **IMPLEMENTED** - a real, deterministic forecasting engine, tested, wired into a new, 11th Crew agent.

## Prerequisites

Phase 28 (A2A Integration) - commit `7c45e31` - and all phases before it. No explicit master-file dependency line for Phase 29 (unlike 27/28's "Only after ... stable").

## Tasks (as defined in the master file)

**The master file defines no numbered sub-tasks for this phase** - a single, unnumbered prose block, same as Phase 27/28. No task breakdown is invented; this implementation is organized around the master's own five named dimensions and its four-way required distinction.

## Design Decisions — Required Now / Deferred / Out of Scope, as Built

| Decision | Status | As built |
|---|---|---|
| Capacity forecast needs a growth rate; none exists in history | **Resolved** | `assumed_annual_growth_percent` - an explicit, caller-supplied parameter (never invented); reuses Phase 9's own `forecast_capacity()`-style linear model, solved for time instead of value (`years_until_utilization_threshold()`) |
| Cost forecast needs an escalation rate | **Resolved** | Reuses `CostOptimizationTool.compare_options(annual_increase_rate=...)` directly (Phase 13) - never a parallel reimplementation |
| Lifecycle forecast | **Resolved** | Real fact (`VendorTool.get_eos()`'s `support_end_date`) + deterministic date arithmetic - no assumption needed, since the underlying fact is itself a known date |
| Renewal timing forecast | **Resolved** | Real facts (contract `start_date`/`end_date`/`notice_period_days`/`auto_renewal`) + an explicit assumption (`assumed_future_renewal_cycles`) projecting the SAME, real, on-file term length forward - never an invented interval |
| Replacement risk forecast | **Resolved** | A deterministic, rule-based (never ML) classification combining the Lifecycle and Capacity forecasts against named, explicit thresholds (`REPLACEMENT_RISK_HIGH_WINDOW_DAYS`, etc. - design decisions, not master-file requirements, exactly like `HIGH_UTILIZATION_THRESHOLD_PERCENT`) |
| Historical capacity time-series table (Phase 3, Task 3.3) | **OUT OF SCOPE, unchanged** | Still not implemented in this schema - a real, disclosed, pre-existing limitation (Phase 9's own documented gap), not invented or worked around here |
| A new, 11th Crew agent vs. extending an existing one | **Resolved** | New agent - Phase 29's scope cuts across four existing agents' domains, unlike Phase 27/28's clean single-agent fit (see `understanding.md`) |
| Where the forecast reaches the final Flow result | **Resolved** | A new, top-level `predictive_intelligence` field, sibling to `recommendation`/`communication_draft` - not nested inside Task 14.1's recommendation, since it is its own named phase |

## Exact First Phase 29 Step — What Was Actually Built First

**The master file defines no numbered first task** (see `understanding.md`) - none was invented. In practice, implementation proceeded: confirmed the real schema has no historical capacity time-series (re-reading Phase 9's own documented gap) -> confirmed `CostOptimizationTool` already has an escalation-rate parameter (avoiding a duplicate implementation) -> `predictive_calculations.py`'s pure math -> `PredictiveAnalyticsTool` (composing five existing Tools) -> the new Predictive Intelligence Agent -> Crew wiring (11th agent, appended, never reordering the original 10) -> Flow wiring (`predictive_intelligence` state/final-result field) -> tests throughout -> a Docker build/run validation -> documentation.

## Acceptance Criteria

Per the master file: **"Never present forecasts as guaranteed outcomes."** **Met** - every forecast result carries a literal, top-level disclaimer (`FORECAST_DISCLAIMER`), asserted present by a dedicated test, not merely documented. The four-way historical-fact/assumption/forecast/AI-recommendation distinction is structural (real, separate dict keys on every one of the five dimensions), not only prose. No additional criteria were invented.

## Definition of Done

- Master file's Phase 29 text read and quoted exactly. **Done.**
- The genuine scope conflict (master's forecasting vs. this round's initial "final validation" framing) surfaced and resolved consistently with the Phase 28 precedent (master's literal text). **Done.**
- A real, deterministic forecasting engine for all five named dimensions, reusing existing Tools wholesale, never re-deriving their facts or duplicating existing capability (Phase 13's own escalation-rate engine). **Done.**
- Every forecast's historical-fact/assumption/forecast/AI-recommendation distinction made structural, tested. **Done.**
- No fabricated history - every growth/escalation rate is an explicit, caller-supplied assumption; a missing one honestly reports `evidence_available: False`. **Done.**
- A genuinely new, 11th Crew agent, wired into the Crew (Phase 16) and the Flow's deterministic fallback (Phase 17), reaching the final result. **Done.**
- Every pre-existing test hardcoding "10 agents" corrected (not weakened) to 11, following Phase 27/28's own exact precedent for their own single-agent-count changes. **Done.**
- A real Docker build/run validation, confirming the new module and the now-11-agent Crew both import and assemble correctly inside a live container. **Done.**
- Full regression suite passing, 0 failures (exact count in `test.md`). **Done.**
- `pip check` and the repository's own secret scanner both clean. **Done.**
- All three Phase 29 documentation files updated with real evidence; `docs/agents.md` updated. **Done.**
- One commit, following this session's established convention. **Done** (see `test.md`/commit history).

## Human Approval Points

The user's explicit statement - *"I approve V1 and authorize implementation of Phases 27-29"* - together with the user's explicit Phase 28 scope-conflict resolution (applied consistently here) is the human approval this phase rests on.

## Expected Deliverables — Delivered

A real, deterministic forecasting engine (`app/tools/predictive_calculations.py`, `app/tools/predictive_analytics_tool.py`); a new, 11th Crew agent (`app/agents/predictive_intelligence_agent.py`); Crew/Flow wiring reaching the final result; corrected pre-existing "10 agents" assertions across 4 test files; new passing tests (exact count in `test.md`); 3 new Phase 29 documentation files plus `docs/agents.md`; one commit.

---

# Part B — Final Validation Plan and Demonstration Plan

The master defines no numbered tasks for Phase 29 and no separate closing phase; none were invented. Part B validates the finished system against the master's "Final Production Gate" list, with no feature work. Each step below was executed; outcomes are in `test.md`.

## Validation Plan

| # | Area | Method | Pass condition |
|---|---|---|---|
| 1 | Docker | `docker version`, `docker compose version`; fresh `docker compose up -d --build` with per-run random tokens | 4 services healthy |
| 2 | Connectivity | backend health, frontend page fetch, ChromaDB heartbeat, seed (backend -> PostgreSQL), ingest (backend -> ChromaDB) | each hop works |
| 3 | Database | seed; row counts; recovery after PostgreSQL stop/start | 40 / 37 / 33 before and after |
| 4 | ChromaDB / RAG | ingest `knowledge/`; semantic query; count; ChromaDB stop/start; full container recreation | 38 chunks survive recreation |
| 5 | Agent/tool workflow | investigate an asset with a live contract and one without; inspect every result section | evidence, risk, cost, recommendation, communication draft, forecasts, approval flag present; missing evidence reported, never invented |
| 6 | MCP | real stdio server in the container: allowed tools, unknown/mutating tools, injection record, audit events, removed server | read-only enforced; failure is safe |
| 7 | A2A | real 2-hop chain; refused port; real HTTP 401 and 403 servers; never-answering server; disallowed skill | transport -> 3 retries `timeout_or_transport`; 401/403 -> 1 attempt `non_retryable`; disallowed -> no HTTP |
| 8 | Authorization | none/malformed/invalid/viewer/engineer/approver against investigate and approve; legacy `X-User-Role` | 401 / 401 / 401 / 403 / 403 on approve / 200; legacy header rejected |
| 9 | Security | headers, secret scanner, token absence (logs, images, history, working tree), credential echo, injection | 0 findings, 0 leaks |
| 10 | Human approval | approve, reject, duplicate, unknown id, no side effects | boundary holds |
| 11 | Failure injection | kill A2A servers; remove MCP server; stop ChromaDB; stop PostgreSQL; invalid credentials | no unsafe action; approval still required; data consistent; behavior documented |
| 12 | Persistence | backend restart; full `down` (volumes kept) + `up` | PostgreSQL and ChromaDB data survive; in-memory stores documented |
| 13 | Frontend | `npm run lint`, `npx tsc --noEmit`, `npm run build`; fetch rendered pages from the container | exit 0; live data rendered |
| 14 | Backend | `pytest` (exact counts), marker groups `mcp`, `a2a`, `security`, `e2e` | 0 failed |
| 15 | Git | `git status`, `git diff --check`, master file unchanged, secret scan | clean |

## Demonstration Plan (technical leadership, ~15 minutes)

1. **Problem (2 min).** Renewals are decided late because evidence is scattered. Show the dashboard (`/`): 40 assets, upcoming renewals, estimated spend, and "High Risk: Not available" — the system says what it cannot know.
2. **One investigation (4 min).** Investigate the NetApp NAS expiring in 13 days: contract, notice window, 88 % utilization, policy sources cited from RAG, a real `renew_current` cost, options that honestly report unavailable, a vendor email that is only a *draft*, and forecasts labelled fact / assumption / forecast. Then the AWS asset with no contract: the system refuses to invent one.
3. **Approval boundary (3 min).** Try to approve as viewer and as engineer (403). Approve as approver: the response says `real_transaction_executed: false`. Try again: 409.
4. **Resilience (4 min).** Kill the A2A servers -> the investigation still completes, advisory absent, approval still required. Remove the MCP server -> same. Stop ChromaDB -> the investigation fails closed. Stop PostgreSQL -> data endpoints fail, recover on restart with data intact.
5. **Limits (2 min).** State plainly: no live LLM, no real external MCP/FinOps provider, no CI run, shared role tokens, in-memory approval records.

## Definition of Done

- Master Phase 29 text read; no task numbers invented; master file unchanged. **Done.**
- Fresh Docker stack built and run; all services healthy. **Done (live).**
- End-to-end workflow, authorization, MCP, A2A, RAG, approval, failure injection and persistence validated with recorded outputs. **Done (live), with the exceptions listed in `test.md`.**
- The one defect found (ChromaDB data lost on container recreation) fixed minimally, guarded by a test, and re-validated live. **Done.**
- Frontend lint, TypeScript and production build clean. **Done.**
- Full backend regression: 0 failed (exact counts in `test.md`). **Done.**
- Secret scan clean; no token in logs, images or the working tree. **Done.**
- Three Phase 29 MDs and `docs/PHASE_27_TO_29_FINAL_EVALUATION.md` updated with real evidence. **Done.**
- Not claimed: live-LLM validation, real external MCP/FinOps validation, GitHub Actions execution, browser automation. **Confirmed.**
