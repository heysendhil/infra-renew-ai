# Phase 20 — Agent Visualization

_Status: **COMPLETE (backend genuinely live-tested; frontend verified via build/type-check/lint, an ad-hoc Node smoke test, and live server-rendered-HTML inspection)**_

## Phase Objective

Visualize Flow → Crew → Agents → Tools → Evidence with 4 named statuses (Pending, Running, Completed, Failed), representing actual system state only. **Done.**

## Prerequisites

Phase 19 (Next.js Dashboard) — commit `042b3c9`. `InfraRenewFlow` (Phase 17) and the Renewal Management Crew's real 10-agent composition (Phase 16) — the sole data sources.

## Tasks (as defined in the master file)

- **Task 20.1.** Implemented: an "Execution Pipeline" visualization on the existing Investigation page, showing Flow/Crew/10 Agents/10 Tools/Evidence, each with one of the 4 named statuses, computed entirely from real data.

No `Task 20.2` exists in the master file for this phase - none was invented.

## Implementation Sequence (as executed)

1. Read the master file's single Task 20.1 and confirmed no pre-existing architecture documentation named a design for it (unlike every prior phase) - proceeded conservatively, reusing only already-real data sources.
2. Identified that `InfraRenewFlowState` already tracked `crew_built`/`crew_kicked_off` internally (Phase 17) but never exposed them in the API-facing result - added them additively to `generate_final_result()`'s output dict (the only backend change this phase makes).
3. Determined, from Phase 17's own empirical finding (a live Crew always fails immediately in this environment) and CrewAI's documented sequential execution order, the one real, evidence-grounded inference this phase can honestly make about per-Agent status: exactly Agent 1 failed, Agents 2-10 never reached.
4. Designed per-Tool status to reflect real evidence-availability flags Phase 12's `RiskAssessmentTool` already reports, explicitly distinguishing "the Crew's own tool call" from "the deterministic fallback that actually gathered this evidence" - documented in-page, never conflated.
5. Built `lib/pipeline.ts` (pure status-computation logic) and `app/components/pipeline-visualization.tsx`, wired into the existing `/investigations/[jobId]` page (Phase 19) - no new route.
6. Confirmed no JavaScript unit-test framework is authorized by `CLAUDE.md`'s Technology boundaries (Pytest is V1, Playwright is V1.5, nothing else named) - verified the pure logic via an uncommitted, ad-hoc `node --experimental-strip-types` script instead of introducing Jest/Vitest.
7. Ran `npx tsc --noEmit`, `npm run lint`, `npm run build` (all clean).
8. Seeded a fresh SQLite database, ran a real investigation to completion on a temporary backend, and confirmed via the repository's own already-running Next.js dev server that the rendered page shows all 10 real Agent/Tool names with a genuinely varying (not static) mix of statuses (9 Completed, 2 Failed, 12 Pending, for that specific investigation).
9. Ran the backend's full regression suite (661 passed, unchanged count - this phase adds no new backend test file, only strengthens one existing test).
10. Verified `git status` clean of secrets before commit (backend and frontend).
11. Updated all three Phase 20 documentation files.

## Files Created

- `frontend/lib/pipeline.ts`
- `frontend/app/components/pipeline-visualization.tsx`

## Files Modified

- `backend/app/flow/infra_renew_flow.py` — exposed `crew_built`/`crew_kicked_off`.
- `backend/tests/test_infra_renew_flow.py` — asserted the two new fields.
- `frontend/lib/types.ts` — added the two new fields to `InvestigationResult`.
- `frontend/app/components/badges.tsx` — added `PipelineStatusBadge`.
- `frontend/app/investigations/[jobId]/page.tsx` — added the "Execution Pipeline" section.

No database schema change. No new backend endpoint.

## Acceptance Criteria — Evaluated Against Actual Evidence

| # | Criterion | Result |
|---|---|---|
| 1 | Visualizes Flow → Crew → Agents → Tools → Evidence | **PASS** — all 5 layers present, 23 total stages, confirmed via live rendering |
| 2 | Uses the 4 named statuses | **PASS** — Pending/Running/Completed/Failed, confirmed via ad-hoc smoke test and live rendering |
| 3 | Represents actual system state, no fake execution results | **PASS** — every status derived from real `InfraRenewFlow`/`RiskAssessmentTool` fields, explicitly documented distinctions where the live Crew vs. the deterministic fallback differ |
| 4 | No simulation/demo mode (none requested) | **PASS** — none built |
| 5 | TypeScript/build/lint clean | **PASS** |
| 6 | Backend regression suite remains passing | **PASS** — 661/661 |
| 7 | No secrets committed | **PASS** — `git status` reviewed, content-scanned |

## Definition of Done

- BUILD → TEST → EVALUATE cycle completed. **Done.**
- Backend full test suite passing (661/661). **Done.**
- `pip check` clean. **Done.**
- Frontend `tsc`/`lint`/`build` clean. **Done.**
- Pure logic verified via ad-hoc Node script; live server-rendered-HTML verification against a real completed investigation. **Done.**
- No secrets committed. **Done.**

## Out of Scope (confirmed not touched)

Phase 21 (Observability) and beyond - not started, per this session's explicit instruction. Real-time/in-progress Agent status streaming (would require CrewAI event/callback wiring not built in any prior phase). Any JavaScript test framework.

## Known Limitations

1. Only the real Crew-failure path has ever been observed in this environment (no valid LLM API key) - the "Completed" per-Agent/per-Tool visual states have never been exercised against a genuinely successful live Crew run.
2. Agent Visualization is post-hoc (computed from a completed/failed investigation's stored result), not a live, streaming view of an in-progress Crew execution.

## Human Approval Points

Phase 20 is implemented and tested to the full extent possible. Every status shown is a real, evidence-grounded fact or inference from `InfraRenewFlow`'s actual tracked state - never a fabricated execution result, and the one place this phase makes an inference (which Agent failed) is explicitly justified from CrewAI's documented sequential-execution behavior, not guessed. This is the final phase of this session's authorized Phase 11-20 execution - the required final evaluation (`docs/PHASE_11_TO_20_FINAL_EVALUATION.md`) follows next, per this session's explicit instructions. Phase 21 is explicitly not started and requires its own separate approval.

## Expected Deliverables — Delivered

`lib/pipeline.ts`, `PipelineVisualization` component, 2 backend field exposures.
