# Phase 29 — Predictive Renewal Intelligence

_Status: **COMPLETE.** Implemented per the master file's literal text (see `understanding.md`), following the same scope-conflict resolution precedent established for Phase 28._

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
