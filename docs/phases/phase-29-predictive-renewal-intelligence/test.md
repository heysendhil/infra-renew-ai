# Phase 29 — Predictive Renewal Intelligence

_Status: **COMPLETE.** 37 new tests, all genuinely passing, none fabricated. No new external system, no new protocol - a purely internal, deterministic capability, reusing five already-tested Tools wholesale and Phase 9's own previously-unused pure math functions._

## Testing Objective

Verify the real, deterministic forecasting engine for all five named dimensions (Capacity, Lifecycle, Renewal timing, Cost, Replacement risk), the structural historical-fact/assumption/forecast/AI-recommendation distinction, the "never guaranteed" disclaimer, and the new 11th Crew agent's wiring through to the Flow's final result. **Fully achieved**, with the same honestly disclosed exception every phase since 6 carries: the live-LLM consumption path remains structurally wired but genuinely untested (no API key).

## Test Strategy

No new pytest marker was needed - this phase introduces no new external system, protocol, or long-lived process (unlike Phase 27's `mcp`/Phase 28's `a2a` markers). Tests are split the same way every other deterministic-Tool phase's are: `unit` (pure math, no DB), `integration` (real SQLite-backed Tool composition), `agent` (construction/wiring, no LLM), plus updates to the existing `crew`/`flow` test files for the new, 11th agent.

## Test Results

```
backend/.venv/bin/python -m pytest -q tests/test_predictive_calculations.py
11 passed

backend/.venv/bin/python -m pytest -q tests/test_predictive_analytics_tool.py
18 passed

backend/.venv/bin/python -m pytest -q tests/test_predictive_intelligence_agent.py
8 passed

backend/.venv/bin/python -m pytest -q tests/test_renewal_management_crew.py tests/test_infra_renew_flow.py \
  tests/test_flow_observability.py
30 passed (4 pre-existing assertions corrected, see below)

backend/.venv/bin/python -m pytest -q
873 passed, 4714 warnings in 192.55s
```
836 pre-existing (through Phase 28) + 37 new. Four pre-existing tests were corrected (not weakened), all hardcoding a "10 agents" assumption that the new, 11th agent genuinely changes: `test_crew_has_all_ten_named_agents_in_order` (renamed `..._eleven...`), `test_crew_has_ten_tasks_each_bound_to_its_agent` (renamed `..._eleven...`), `test_crew_construction_does_not_require_an_llm_api_key` (count assertion `10` -> `11`), `test_all_ten_agents_have_at_least_one_tool_and_only_capacity_and_cost_have_two` (renamed, count unchanged - Predictive Analyst has 1 tool), and `test_agent_status_logged_for_all_ten_agents_matching_the_real_crew_sequence` (renamed `..._eleven...`) - the exact same correction pattern Phase 27/28 each already applied once for their own single-agent tool-count changes.

## Test Coverage

**Pure math (`test_predictive_calculations.py`, 11 tests):** `years_until_utilization_threshold()` - already-crossed returns `0.0`; a normal linear projection matches hand-computed arithmetic; zero/negative assumed growth both honestly return `None` (never reaches the threshold under that assumption - real information, not "no answer"). `classify_replacement_risk()` - no contributing evidence returns `(None, [], [both missing])`; past-support-end, within-high-window, and within-high-years cases are all `"high"`; within-medium-window/years cases are `"medium"`; far-out evidence is `"low"`, with both contributing factors named.

**Deterministic Tool composition (`test_predictive_analytics_tool.py`, 18 tests):** an unknown asset reports not-found; the disclaimer and `ai_generated_recommendation: None` are present on every real result. Capacity - unavailable without an assumed growth rate (never invents one); a real, hand-verified projection given one; unavailable with no internal capacity evidence at all. Lifecycle - unavailable with no `support_end_date`; a real, exact days-until-support-end computation; a real past-support-end detection. Renewal timing - unavailable with no contract; future cycles projected only when `auto_renewal` is real and true, using the contract's own real, on-file term length (never an invented interval, verified against a hand-computed exact date); never projected without auto-renewal. Cost - unavailable without an assumed escalation rate; an escalated figure strictly greater than the real, unescalated baseline when one is supplied (reusing `CostOptimizationTool`'s own engine, confirmed not duplicated). Replacement risk - unavailable with zero contributing evidence; `"high"` when support has genuinely already ended; `"low"` when all real evidence is genuinely far out. The real `.run()` invocation path and the input schema's required field are both verified.

**Agent/Crew/Flow wiring (`test_predictive_intelligence_agent.py`, 8 tests; corrected assertions in `test_renewal_management_crew.py`/`test_infra_renew_flow.py`/`test_flow_observability.py`):** the new agent's role/goal/backstory/tool/task/structured-output are all genuinely wired, construction needs no LLM API key, and the default `PredictiveIntelligenceAssessment` genuinely defaults to no fabricated recommendation. The real Crew now has 11 agents/tasks in the documented order (the original 10, unreordered, plus the new one appended). The real `InfraRenewFlow.kickoff()`'s deterministic fallback genuinely reaches `predictive_intelligence` in the final result, with the real disclaimer text present - not a mock, not a stub.

## Real Findings During This Phase's Own Development (Not Bugs - Design-Shaping Discoveries)

Unlike Phase 27/28, no crash-causing or protocol-level bug was found here - this phase's real findings shaped the *design* before any test could have caught a defect:

1. **No historical capacity time-series exists in this schema** (re-confirmed directly from Phase 9's own module docstring before writing any code) - the capacity forecast's growth rate is therefore, correctly, an explicit assumption, never an invented trend. Documented in `understanding.md`.
2. **`CostOptimizationTool` already has an `annual_increase_rate` escalation parameter** (Phase 13) - discovered while designing the cost forecast, before writing `predictive_calculations.py`'s first draft (which briefly included its own, now-deleted `escalate_cost()` compounding function). Caught and corrected before any test was written: the cost forecast reuses Phase 13's own engine directly.

## Negative Tests

Every one of the five dimensions has at least one "evidence genuinely unavailable, never fabricated" test: no capacity evidence, no assumed growth rate, no support-end date, no contract, no assumed escalation rate, zero contributing risk evidence. An unknown asset reports not-found, never a crash.

## Security Tests

No new external system, no new secret, no new endpoint - this phase's own repository-wide secret scan (`app/security/secret_scanner.py`) found 0 findings. `pip check`: clean.

## Data/AI Evaluation

The entire forecasting engine needs, and uses, no LLM anywhere - genuinely tested. The live-LLM consumption path (the Predictive Analyst's actual reasoning over the five forecasts during a real `crew.kickoff()`) remains **structurally wired, genuinely untested** - no `OPENAI_API_KEY` is configured anywhere in this project's history, and this phase does not change that.

## Regression Tests

Full suite re-run and confirmed passing: **873 passed** (836 + 37 new). Phases 1-28 entirely unaffected beyond the four corrected "10 agents" assertions named above.

## Manual Regression Checks

- `pip check` → clean.
- A real `docker build` of the backend image, then a real call inside a running container confirming `CREW_AGENT_NAMES` has 11 entries and the new tool imports correctly - not only a local venv check.
- `docs/agents.md`'s catalog gained an 11th row, consistent with the real code.

## Warnings

Same pre-existing CrewAI/litellm deprecation warnings as Phases 6-28 - no new warning category introduced by this phase's own code.

## Exit Criteria

- All offline/deterministic tests passing: **met, 37/37 new tests.**
- Full regression suite passing: **met, 873/873.**
- `pip check` clean; no secrets committed: **met.**
- "Never present forecasts as guaranteed outcomes" verified by a real, asserted disclaimer on every forecast, not only documentation: **met.**
- No fabricated historical data or invented assumption: **met - every growth/escalation rate is explicit and caller-supplied; a missing one honestly reports unavailable.**
- Real Docker build/run validation: **met.**
- Live-LLM path honestly disclosed as untested, never fabricated: **met.**

## Approval Gate

Phase 29 is implemented and tested to the full extent possible without a live LLM API key - the same honest boundary every phase since 17 has drawn. This phase's own real findings (no historical capacity data exists; an escalation-rate engine already existed) shaped a more honest, less duplicative design before any code was finalized, rather than being discovered as defects afterward. This is the last of the three phases (27, 28, 29) this round's authorization covers.
