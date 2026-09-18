# Phase 12 — Risk Assessment Agent

_Status: **COMPLETE (structural + genuinely live-tested factor combination; the Agent's overall-risk-level reasoning has the same LLM-execution limitation as Phases 6-11)**_

## Phase Objective

Combine Asset, Contract, Capacity, Lifecycle, Business Criticality, Renewal Timing, Vendor State, and Policy evidence into structured risk factors without inventing evidence, and build the Risk Analyst Agent that reasons over them. **Done.**

## Prerequisites

Phase 11 (RAG Knowledge Base) — commit `8fdfe97`. Phases 5-10's Tool/Agent pattern — reused as the architectural template and directly composed.

## Tasks (as defined in the master file)

- **Task 12.1.** Implemented: `RiskAssessmentTool` combining all 8 named evidence categories; Risk Analyst Agent/Task with a structured `RiskAssessment` output.
- **Task 12.2 — Risk evaluation.** Implemented: 8 tests covering all 7 named scenarios (one scenario, missing evidence, has 2 sub-cases).

## Implementation Sequence (as executed)

1. Read the master file's Phase 12 tasks and the pre-existing `docs/agents.md`/`docs/data-architecture.md`/`docs/architecture.md` sections already describing this phase's intended design and role name ("Risk Analyst").
2. Surveyed all six existing Tools' (`AssetInventoryTool`, `ContractTool`, `CapacityTool`, `RenewalMonitoringTool`, `VendorTool`, `RAGTool`) plain, directly-callable methods to compose from, rather than duplicating database access.
3. Confirmed no `business_criticality` field exists in the schema; per this session's Dependency Rule, `Asset.environment` was evaluated and adopted as the real, honest proxy - documented, not silently substituted.
4. Built `RiskAssessmentTool.assess_risk()`, combining all 8 named evidence categories into one payload, each individually evidence-flagged.
5. Ran a manual end-to-end smoke test (real SQLite DB + real ChromaDB with the actual `knowledge/` documents) confirming the composition works and genuinely surfaces the Phase 11 conflicting-documents pair.
6. Built the Risk Analyst Agent/Task, matching `docs/agents.md`'s pre-existing role/goal exactly.
7. Wrote 33 new tests across 3 files; ran them (33 passed).
8. Ran the full suite (463 passed: 430 pre-existing + 33 new).
9. Ran `pip check` (clean) and manual `/health`/`/docs`/`/openapi.json` checks (all 200 — Phase 12 makes no FastAPI change).
10. Verified `git status` clean of secrets before commit.
11. Updated all three Phase 12 documentation files.

## Files Created

- `backend/app/tools/risk_assessment_tool.py`
- `backend/app/agents/risk_assessment_agent.py`
- `backend/tests/test_risk_assessment_tool.py`
- `backend/tests/test_risk_assessment_agent.py`
- `backend/tests/test_risk_evaluation_scenarios.py`

## Files Modified

None. No database schema change. No `business_criticality` field created.

## Acceptance Criteria — Evaluated Against Actual Evidence

| # | Criterion | Result |
|---|---|---|
| 1 | Combines all 8 named evidence categories into structured risk factors | **PASS** — `asset_context`, `business_criticality`, `lifecycle`, `capacity`, `contract`, `renewal_timing`, `vendor_state`, `policy`, all tested |
| 2 | No evidence invented | **PASS** — every factor honestly reports `evidence_available`; `business_criticality` documented as environment-derived, not a fabricated score; EOL date always unavailable (same real gap as Phase 10) |
| 3 | Risk Analyst Agent created, reasons over combined factors | **STRUCTURALLY PASS, RUNTIME UNVERIFIED** — same caveat as Phases 6-11 |
| 4 | Agent role consistent with existing `docs/agents.md` | **PASS** — "Risk Analyst" matches exactly, tested |
| 5 | Evaluation covers all 7 named scenarios | **PASS** — critical asset, low-risk asset, expiring contract, EOL asset, high utilization, missing evidence (2 sub-cases), conflicting evidence |
| 6 | Full regression suite remains passing | **PASS** — 463/463 |
| 7 | No secrets committed | **PASS** — `git status` reviewed, content-scanned |

## Definition of Done

- BUILD → TEST → EVALUATE cycle completed. **Done.**
- Full backend test suite passing (463/463). **Done.**
- `pip check` clean. **Done.**
- FastAPI `/health`, `/docs`, `/openapi.json` regression confirmed. **Done.**
- No secrets committed. **Done.**
- **Not done, explicitly flagged:** live-LLM verification of the Risk Analyst Agent's `overall_risk_level` reasoning (`crew.kickoff()` not run).

## Out of Scope (confirmed not touched)

Cost Optimization Agent (Phase 13) through Agent Visualization (Phase 20). No FastAPI route added. No `business_criticality` ORM field added.

## Known Limitations

1. Live-LLM agent execution untested for the Agent's overall-risk-level synthesis (same as Phases 6-11). `RiskAssessmentTool`'s factor combination itself is **not** subject to this limitation — it is fully deterministic and was genuinely tested, including a real semantic query against the actual knowledge base.
2. `business_criticality` is derived from `Asset.environment`, not a dedicated field — permanent given the current schema, not a partial implementation awaiting completion without a broader schema decision first.
3. `RiskAssessmentTool`'s Policy factor always queries the same fixed renewal-notice-period question; a future phase could parameterize it by asset category/topic if broader policy retrieval is required.

## Human Approval Points

Phase 12 is implemented and tested to the full extent possible without a live LLM API key. Per this session's LIVE LLM RULE, the Agent's actual `overall_risk_level` output has not been verified live, and this is reported honestly rather than fabricated — the phase is still marked complete because Task 12.1's "combine ... into structured risk factors, do not invent evidence" requirement is fully, genuinely satisfied by `RiskAssessmentTool` (deterministic, tested, no LLM needed for the combination itself) and Task 12.2's evaluation scenarios all pass against it directly. Phase 13 requires its own separate evaluation and proceeds next per this session's explicit instruction not to pause between phases.

## Expected Deliverables — Delivered

`RiskAssessmentTool`, Risk Analyst Agent/Task, 33 passing tests.
