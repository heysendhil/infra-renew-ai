# Phase 16 — Renewal Management Crew

_Status: **COMPLETE (structural Crew/Task assembly + genuinely live-tested deterministic investigation backbone; live multi-agent LLM orchestration has the same execution limitation as every Agent-bearing phase since Phase 6)**_

## Testing Objective

Verify the Renewal Management Crew is correctly assembled (10 agents, sequential process, explicit Task/context wiring) and that a complete renewal investigation's output, evidence, errors, and missing-data handling are all correct across the full 10-step chain. **Achieved, with the live-LLM-orchestration caveat below (see understanding.md for the explicit judgment call).**

## Test Strategy

Automated pytest. `test_renewal_management_crew.py` inspects the real `Crew`/`Task`/`Agent` objects `build_renewal_management_crew()` returns - no LLM needed to construct or inspect a Crew. `test_crew_evaluation.py` directly composes the same 10 Tools the Crew's Agents wrap, against the shared `db_session` fixture and a real, populated `chromadb.EphemeralClient()` - genuine, deterministic end-to-end data flow, no mocking, no LLM.

## Test Results

```
backend/.venv/bin/python -m pytest tests/test_renewal_management_crew.py tests/test_crew_evaluation.py -q
16 passed in 9.28s
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
598 passed, 565 warnings in 84.61s
```
582 pre-existing (Phases 1-15) + 16 new — nothing broken.

## Test Coverage

**Task 16.1 — Crew structure (11 tests):** the built object is a genuine `crewai.Crew`, uses `Process.sequential`, has exactly the 10 documented agents in the documented order, has 10 Tasks each bound to its own Agent, the first 6 (base evidence-gathering) tasks have no upstream context, the Risk task's context is exactly agents 1-6, the Cost task's context is Contract+Capacity, the Recommendation task's context is exactly agents 1-8, the Communication task's context is agent 9 alone, construction requires no LLM API key, every agent has exactly one tool.

**Task 16.2 — Crew evaluation (5 tests, a complete renewal investigation):**
1. Strong evidence — a fully-populated asset flows through all 10 steps (Asset → Contract → Renewal → Capacity → Vendor → Policy/RAG → Risk → Cost → Recommendation → Communication), every step producing real output; vendor/asset facts stay consistent across every step; `human_approval_required`/`DRAFT` markers hold.
2. Missing data — no contract, no capacity data: every dependent step (renewal window, risk's contract factor, cost's renew_current, recommendation's contract_state, communication's evidence) correctly and honestly reports unavailable, without a crash and without fabrication.
3. Errors — a nonexistent asset ID is consistently reported not-found by all 5 asset-ID-taking Tools (Asset, Risk, Cost, Recommendation, Communication).
4. Conflicting evidence — the real Phase 11 conflicting renewal-notice documents surface through Risk and into the final Recommendation's evidence field, unbroken across the chain.
5. Determinism — repeated investigations against identical seeded data produce identical results for both the Recommendation and Communication steps.

## Negative Tests

Nonexistent asset ID (across 5 Tools), missing contract, missing capacity data - all correctly propagate as honest `evidence_available=False`/`None` results rather than exceptions or fabricated data.

## Security Tests

`git status` reviewed clean before commit. New source/test files scanned for API-key/password/secret/private-key patterns — none found. This phase performs no new I/O - it exclusively assembles already-security-reviewed Agents/Tools from Phases 5-15.

## Data/AI Evaluation — Judgment Call, Documented

Per this session's LIVE LLM RULE, an explicit determination was made (documented in `understanding.md`) that Phase 16 does not need to STOP despite no LLM API key being configured: Task 16.1's Crew/Task structure needs no LLM to build or verify, and Task 16.2's "output, evidence, errors, missing data" are independently, genuinely satisfied by the same deterministic Tool-composition backbone a live Crew run would rely on regardless. Only the live, LLM-mediated part of "agent handoffs" - an upstream Agent's generated text actually shaping a downstream Agent's live reasoning during `kickoff()` - remains untested, consistent with every Agent-bearing phase since Phase 6.

## Regression Tests

Full suite re-run and confirmed passing: **598 passed**. Phases 1-15 entirely unaffected (`/health`, `/docs`, `/openapi.json` all still return 200).

## Manual Regression Checks

- `GET /health` → `200`
- `GET /docs` → `200`
- `GET /openapi.json` → `200`
- `pip check` → clean

## Warnings

Same pre-existing CrewAI deprecation warnings as Phases 6-15, now also emitted once per Agent during Crew construction (565 total across the full suite, all from the `crewai` library's own code, none from this project's code).

## Exit Criteria

- Phase 16 tests passing: **16/16 — met.**
- Full regression suite passing: **598/598 — met.**
- `pip check` clean: **met.**
- `/health`, `/docs`, `/openapi.json` confirmed working: **met.**
- No secrets committed: **met.**
- Crew/Task structure and handoff/context wiring genuinely verified: **met.**
- Complete renewal investigation's output/evidence/errors/missing-data genuinely verified (deterministic backbone): **met.**
- **Explicitly not met:** live `crew.kickoff()` / live LLM-mediated agent handoffs.

## Approval Gate

Phase 16 is implemented and tested to the full extent possible without a live LLM API key. The Crew's structure, its documented handoff/context wiring, and the deterministic investigation backbone underlying "output, evidence, errors, missing data" are all genuinely, live verified. Only the live multi-agent LLM conversation remains untested, honestly reported per this session's LIVE LLM RULE rather than fabricated. Proceeding to Phase 17 next, per this session's explicit instruction not to pause between phases.
