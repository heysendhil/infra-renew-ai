# Phase 20 — Agent Visualization

_Status: **COMPLETE (backend genuinely live-tested; frontend verified via build/type-check/lint, an ad-hoc Node smoke test of the pure status logic, and live server-rendered-HTML inspection against a real running backend)**_

## Purpose

Phase 20 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 20.1.** Visualize: Flow → Crew → Agents → Tools → Evidence. Statuses: Pending, Running, Completed, Failed.

Implemented. This is the only task in Phase 20 (no "Task 20.2" evaluation task exists in the master file, unlike most other phases) - no task number was invented to fill that gap.

## Explicit Judgment Call — Real Per-Agent/Per-Tool Status, Never Simulated

**This is the most important fact about this phase.** The master file's other instructions this session is operating under are explicit: "represent actual system state; no fake execution results; simulation/demo mode only if explicitly permitted and clearly labeled." No simulation mode was requested, so none was built. Instead, per-Agent and per-Tool status is derived entirely from real fields `InfraRenewFlow` already tracked internally (Phase 17) but had not previously surfaced in its API-facing result:

1. **`crew_built`/`crew_kicked_off`** (new, additive fields on `InfraRenewFlow.generate_final_result()`'s output dict) - these existed in `InfraRenewFlowState` since Phase 17 but were never exposed to the API/frontend. Surfacing them is the only backend change this phase makes.
2. **Per-Agent status is a real, evidence-grounded inference, not a guess dressed up as data.** In this environment (no LLM API key), `Crew.kickoff()` always fails before any Agent's task can complete - confirmed empirically in Phase 17. CrewAI's `Process.sequential` always attempts the *first* Task first, so when the Crew has failed, exactly Agent 1 (Asset Inventory Agent) is marked "Failed" and Agents 2-10 are marked "Pending" (never reached) - this is what the real, sequential execution order actually implies, not an invented classification.
3. **Per-Tool status distinguishes "the Crew's own tool call" from "the deterministic fallback."** When the live Crew fails, its own Agents' Tools never ran - but the same Tool classes were separately, genuinely invoked by `InfraRenewFlow`'s deterministic fallback (Phases 12-17) to still produce a complete recommendation. A Tool is shown "Completed" only when its corresponding real evidence-availability flag (`RiskAssessmentTool`'s per-factor `evidence_available`, already reported by Phase 12) is `true` for that specific investigation - reflecting what evidence was genuinely gathered, via whichever path gathered it, never conflating "the Crew ran this" with "this evidence exists."

Every one of these distinctions is explained in-page (a note under the Crew node when it failed) so the visualization never misrepresents a deterministic-fallback result as a successful live multi-agent run.

## Design Decision — Extends the Existing Investigation Page, No New Route

Agent Visualization is inherently tied to one investigation's execution - there is nothing to visualize independent of a specific `job_id`. Rather than invent a separate route/page, an "Execution Pipeline" section was added to Phase 19's already-built `/investigations/[jobId]` page, directly below the status/poller area and above the analysis sections.

## Architecture (as built)

```
GET /investigations/{job_id}  →  result.crew_built / crew_kicked_off / crew_execution_failed /
                                  recommendation.risk.*.evidence_available
        ↓
lib/pipeline.ts: computePipelineStages(status, result)
        → 23 stages: Flow(1) + Crew(1) + 10×Agent + 10×Tool + Evidence(1)
        ↓
app/components/pipeline-visualization.tsx  →  rendered on /investigations/[jobId]
```

The 10 Agent/Tool pairs are not invented for this page - they are `backend/app/crew/renewal_management_crew.py`'s real `CREW_AGENT_NAMES` sequence and `docs/agents.md`'s catalog, copied verbatim into `lib/pipeline.ts`'s `AGENT_TOOL_PAIRS` constant.

## No JavaScript Test Framework Was Introduced

`CLAUDE.md`'s Technology boundaries name `Pytest` for V1 and `Playwright` for V1.5 - no unit-test framework (Jest, Vitest, etc.) is named in any tier. Introducing one to unit-test `lib/pipeline.ts`'s pure function would be introducing an unauthorized technology. Instead, the pure status-computation logic was verified with an ad-hoc `node --experimental-strip-types` script (not committed - a verification step, the same category as the manual Python smoke scripts used earlier in this session before formal pytest suites existed for a given module), confirming: 23 total stages; the real crew-failure scenario correctly marks Agent 1 "Failed" and Agent 2 "Pending"; a Flow that stopped at input validation correctly marks Crew "Pending" (never built); a still-`pending` investigation correctly marks Flow and Crew both "Pending."

## Actual Files Created

- `frontend/lib/pipeline.ts`
- `frontend/app/components/pipeline-visualization.tsx`

## Files Modified

- `backend/app/flow/infra_renew_flow.py` — added `crew_built`/`crew_kicked_off` to the final result dict (additive; every existing consumer of this dict is unaffected since no key was removed or renamed).
- `backend/tests/test_infra_renew_flow.py` — strengthened the existing Crew/LLM-failure test to also assert the two new fields.
- `frontend/lib/types.ts` — added `crew_built`/`crew_kicked_off` to `InvestigationResult`.
- `frontend/app/components/badges.tsx` — added `PipelineStatusBadge` (the 4 named statuses).
- `frontend/app/investigations/[jobId]/page.tsx` — added the "Execution Pipeline" section.

No database schema change. No new backend endpoint (Phase 20 needed only two already-tracked fields exposed on an existing endpoint, unlike Phase 19's two genuinely new endpoints).

## Known Limitation — Same Bounded LLM Gap as Every Prior Phase, Now Visualized Rather Than Hidden

This phase does not add a new LLM-execution gap - it makes the *existing* one (no live LLM API key in this environment, carried since Phase 6) visible and honest in the UI for the first time, rather than leaving it implicit. If a future phase adds a real LLM API key, this same visualization would correctly show Crew/Agents "Completed" instead of "Failed"/"Pending," with no code change required - the status logic already branches on `crew_kicked_off`.

## Evaluation — What Was Actually Tested

Since no `Task 20.2` exists in the master file, evaluation here follows the same general rigor as every other phase without a dedicated eval task (e.g. Phase 10):

- **Backend**: `test_infra_renew_flow.py`'s Crew/LLM-failure test (already genuinely exercising the real failure since Phase 17) now also asserts `crew_built=True` and `crew_kicked_off=False` are present and correct in the real result.
- **Frontend pure logic**: verified via the ad-hoc Node script above, covering the three materially distinct real scenarios this environment can produce (crew failed after being built; flow stopped before the crew was ever built; investigation still pending).
- **Frontend live/integration**: a temporary FastAPI backend was seeded with real synthetic data, a real investigation was run to completion on it, and the resulting `/investigations/{job_id}` page was fetched from the repository's own already-running Next.js dev server. The rendered HTML/RSC payload was confirmed to contain: the "Execution Pipeline" heading, all 10 real Agent names and their paired real Tool names, and a real, non-uniform mix of status labels (9 "Completed", 2 "Failed", 12 "Pending" for the specific asset investigated) - confirming the visualization reflects genuinely varying, data-driven state rather than a static or fabricated display.

## Security — Reviewed for This Phase's Actual Scope

`git status` confirmed clean before commit. All new/modified files scanned for API-key/password/secret/private-key patterns — only the same pre-existing, benign `OPENAI_API_KEY` name/error-message references already present since Phase 17. This phase adds no new I/O, no new endpoint, and no new external dependency.

## Scope

Exactly Task 20.1, as implemented.

## Out of Scope (confirmed not implemented in this phase)

Phase 21 (Observability) and anything beyond it - not started, per this session's explicit instruction. No simulation/demo mode (none was requested). No JavaScript test framework was introduced.

## Dependencies

Phases 1-19 (all complete and approved). Directly reads `InfraRenewFlow`'s (Phase 17) result fields and mirrors the Renewal Management Crew's (Phase 16) real agent/tool composition.

## Future Considerations

If a future phase adds a real LLM API key, this visualization's per-Agent/per-Tool statuses should be re-verified against a genuinely successful live Crew run (currently only the failure path has ever been observed in this environment). If real-time (in-progress, not just post-hoc) Agent/Tool status is ever required, that would need CrewAI's event/callback system wired into the Flow and streamed to the frontend - not built here, since Task 20.1 does not require it and no such mechanism exists yet in this codebase.
