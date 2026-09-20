# Phase 29 — Predictive Renewal Intelligence

_Status: **COMPLETE — implemented per the master file's literal text, following the same scope-conflict resolution established for Phase 28. A real, deterministic forecasting engine spanning all five named dimensions is built, tested, and wired into a genuinely new, 11th Crew agent, with its output reaching the final Flow result exactly like every other deterministic capability since Phase 17.**_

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

Any change to `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`. Any historical capacity time-series table (still not implemented in this schema - a real, disclosed limitation, unchanged by this phase). Any full-system validation/demonstration pass (a separate, reasonable future request, not what the master names "Phase 29" - see "A second genuine scope conflict" above).

## Dependencies

Phase 28 (A2A Integration) - commit `7c45e31` - and all phases before it, per this project's established sequencing (the master file states no explicit dependency for Phase 29, unlike 27/28's "Only after ... stable").

## Future Considerations

If a future phase adds a real LLM API key, the live-LLM path (the Predictive Analyst's actual reasoning over the five forecasts during a real `crew.kickoff()`) becomes meaningfully testable for the first time. If Phase 3's Task 3.3 historical capacity metrics table is ever implemented, `CapacityTool.get_historical_growth()` would finally have real data to report, and the capacity/replacement-risk forecasts here could additionally cross-check an assumed growth rate against an *observed* one - not required by this phase, and not built speculatively here.
