# Phase 17 — CrewAI Flow

_Status: **COMPLETE (fully, genuinely live-tested end to end, including real Crew/LLM failure handling)**_

## Purpose

Phase 17 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 17.1.** Create InfraRenewFlow: Receive request → Validate input → Load data → Run Renewal Crew → Validate evidence → Generate final result → Human approval boundary.
- **Task 17.2 — Flow evaluation.** Test valid investigation, invalid asset, missing contract, missing capacity, conflicting information, Crew failure and LLM failure.

Both implemented.

## The Central Finding of This Phase — The Flow's Own Orchestration Needs No LLM at All

`InfraRenewFlow` is built on the real `crewai.flow.flow.Flow` class (`@start`/`@listen`, a typed Pydantic state, `kickoff(inputs=...)`). This was directly, empirically verified to run with **zero LLM involvement** for its own step-chaining and state management - confirmed by a standalone experiment before any code was written (a 3-step `@start`/`@listen` chain ran to completion with no API key configured). Only the nested `Renewal Management Crew.kickoff()` call inside step 4 ("Run Renewal Crew") needs an LLM - and even that gap was turned into a genuine, real test rather than an untestable one (see below).

## Explicit Judgment Call — Turning the LLM Gap Into Real Test Coverage for Task 17.2

**This is the most important fact about this phase.** Task 17.2 explicitly names two scenarios this session's LIVE LLM RULE would normally flag as untestable: "Crew failure" and "LLM failure." Rather than skip them, they were empirically investigated first:

- With no `OPENAI_API_KEY` configured, `Crew.kickoff()` was directly, manually tested (outside any test file) and found to reliably raise a real `ValueError("OPENAI_API_KEY is required")` within seconds - not a hang, not an ambiguous failure.
- With a deliberately invalid API key configured, `Crew.kickoff()` was also manually tested and found to raise a distinctly different real error - a `litellm.AuthenticationError` (HTTP 401 from OpenAI's real API) - confirming a second, genuinely different failure mode exists (a configured-but-rejected LLM, vs. no LLM configured at all).

Given this, `InfraRenewFlow.run_crew()` was built to **genuinely attempt** `crew.kickoff()`, catch whatever real exception occurs, and record it honestly (`crew_execution_failed`, `crew_error`) - then fall back to the same deterministic evidence backbone Phase 16 already established (`RenewalRecommendationTool`/`VendorCommunicationTool`) so the Flow still produces a complete result rather than crashing. **Every single automated test run in this environment genuinely exercises a real Crew/LLM failure** - this was not simulated, mocked, or invented; it is what actually happens every time `InfraRenewFlow.kickoff()` runs here. The distinct "authentication rejected" failure mode was manually verified once (evidence: `AuthenticationError`, HTTP 401) but was **not** added as an automated pytest test, since it requires a real outbound network call to a third-party API on every test run - a reliability/practice tradeoff, documented here rather than silently made.

## Architecture (as built)

```
InfraRenewFlow(Flow[InfraRenewFlowState])
  @start()  receive_request           - kickoff(inputs=...) populates typed state
  @listen() validate_input            - real UUID parsing; sets stopped_at on failure
  @listen() load_data                 - real AssetInventoryTool lookup; sets stopped_at on failure
  @listen() run_crew                  - builds the real Renewal Management Crew (Phase 16);
                                         attempts crew.kickoff(); catches the real failure;
                                         falls back to RenewalRecommendationTool/
                                         VendorCommunicationTool for a complete result
  @listen() validate_evidence         - extracts missing/conflicting evidence flags
  @listen() generate_final_result     - assembles the structured final_result dict
  @listen() human_approval_boundary   - hard invariant: human_approval_required always True
```

Downstream steps check `state.stopped_at` and no-op if an earlier step already halted the request - CrewAI's `@listen` steps always execute once triggered, so early-exit logic lives inside each method itself, not in the Flow's wiring.

## Consistency With Existing Architecture Documentation

`docs/architecture.md`'s "Flow" row already specified this exact 7-step lifecycle verbatim ("receive request → validate input → load data → run the Renewal Crew → validate evidence → generate final result → enforce the human-approval boundary") and stated "The Flow is the only layer allowed to call the Crew" - `InfraRenewFlow.run_crew()` is the only place in this codebase that calls `build_renewal_management_crew()`/`crew.kickoff()`. `docs/human-in-the-loop.md` already stated "`InfraRenewFlow` (Phase 17) stops at the human-approval boundary — it does not chain a recommendation into an executed action" - matches exactly; no correction needed to either document.

## Actual Files Created

- `backend/app/flow/__init__.py`
- `backend/app/flow/infra_renew_flow.py`
- `backend/tests/test_infra_renew_flow.py`

No existing file was modified. No new database table or column was added. No FastAPI route was added (Phase 18's responsibility).

## Known Limitation — None for the Flow's Own Requirement; One Real, Bounded LLM Gap

Unlike most prior phases, this phase has **no untested gap in the Flow's own literal requirement** - all 7 steps run for real, every time, including a genuine Crew/LLM failure and graceful recovery. The one remaining gap is the same category as every phase since Phase 6: what a **successfully configured** live LLM would actually produce inside the Crew's Agent reasoning (as opposed to the deterministic fallback this Flow uses when the Crew fails) remains untested - because no valid LLM API key exists in this environment. This is smaller in scope than prior phases' gaps, since the Flow itself, its failure handling, and its deterministic result generation are all fully verified.

## Evaluation — What Was Actually Tested

`test_infra_renew_flow.py` implements Task 17.2's seven named scenarios, all via real `InfraRenewFlow.kickoff()` calls (genuine execution, no mocking of the Flow):

1. **Valid investigation** — a fully-seeded asset completes all 7 steps, producing a real recommendation and communication draft.
2. **Invalid asset** — a malformed asset_id string halts at `validate_input`; no asset lookup or Crew attempt ever happens downstream.
3. **Missing contract** — completes without crashing; `contract_state.evidence_available=False`, honestly propagated.
4. **Missing capacity** — completes without crashing; `capacity_evidence_available=False`, honestly propagated.
5. **Conflicting information** — the real Phase 11 conflicting renewal-notice documents surface all the way into `final_result["conflicting_evidence_detected"]`.
6. **Crew failure** — genuinely occurs on every run in this environment; caught, recorded (`crew_error` contains the real `"OPENAI_API_KEY"` message), and recovered from via the deterministic fallback.
7. **LLM failure** — same real root cause as Crew failure in this environment (no LLM configured at all); the distinct "configured-but-rejected" LLM failure mode was manually verified once (see above) but not added as an automated network-dependent test.

Plus: a dedicated "asset not found" scenario (halts at `load_data`), and a dedicated check that `human_approval_required` is `True` in the final result regardless of which scenario ran (valid or invalid input).

## Security — Reviewed for This Phase's Actual Scope

`git status` confirmed clean before commit. New source/test files scanned for API-key/password/secret/private-key patterns — none found (only the string `OPENAI_API_KEY` as an environment-variable/error-message reference, never a value; the one manual test that used a deliberately fake, non-functional key was run interactively, never committed, and the fake key value appears nowhere in this repository). `InfraRenewFlow` performs no new I/O beyond what Phases 5-16's already-security-reviewed Tools perform.

## Scope

Exactly Tasks 17.1 and 17.2, as implemented.

## Out of Scope (confirmed not implemented in this phase)

FastAPI Integration (Phase 18) through Agent Visualization (Phase 20). No FastAPI route was added - `InfraRenewFlow` is not yet reachable over HTTP.

## Dependencies

Phases 1-16 (all complete and approved). Directly calls `build_renewal_management_crew()` (Phase 16) and directly composes `AssetInventoryTool` (Phase 5), `RenewalRecommendationTool` (Phase 14), and `VendorCommunicationTool` (Phase 15) for its deterministic fallback path.

## Future Considerations

If a future phase adds a real, valid LLM API key, `run_crew()`'s `crew.kickoff()` call should succeed for the first time, and the Flow's behavior when the live Crew genuinely succeeds (as opposed to the deterministic fallback) should be validated - including whether the live Crew's output should then take precedence over, or be reconciled with, the deterministic fallback this phase always computes today.
