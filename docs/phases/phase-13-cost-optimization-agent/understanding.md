# Phase 13 — Cost Optimization Agent

_Status: **COMPLETE (structural + genuinely live-tested cost engine and comparison; the Agent's narrative reasoning has the same LLM-execution limitation as Phases 6-12)**_

## Purpose

Phase 13 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 13.1 — Cost engine.** Implement deterministic: `annual_cost`, `multi_year_cost`, `capacity_expansion_cost`, `migration_cost`, `support_cost`.
- **Task 13.2 — Cost Optimization Agent.** Compare: Renew current, Renew + expansion, Replace, Migration assessment. Output assumptions and calculations. Do not automatically approve an option.
- **Task 13.3 — Cost evaluation.** Test arithmetic, missing cost, different currencies, multi-year contracts, expansion and migration cost.

All three implemented.

## Design Decision — Deterministic Cost Engine + Tool Composition, Same Pattern as Phase 12

`cost_calculations.py` implements Task 13.1's five functions as pure, dependency-free math (same style as Phase 9's `capacity_calculations.py`). `CostOptimizationTool` (Task 13.2) composes `AssetInventoryTool` and `ContractTool` (Phases 5/7) for real data, plus the cost engine for arithmetic — the same composition pattern `RiskAssessmentTool` established in Phase 12. The Agent never performs arithmetic itself; it only cites numbers the Tool already computed.

## A Real Dependency Gap, Handled Exactly as Instructed — No Expansion/Replacement/Migration Pricing Data

**This is the most important fact about this phase**, structurally identical to Phase 10's Vendor gap and Phase 12's `business_criticality` gap. Nothing in the schema prices capacity expansion (no `cost_per_unit`), a replacement asset (no vendor price list), or a migration (no migration-cost table). Each of the four compared options was evaluated individually:

| Option | What's real | Implementation |
|---|---|---|
| `renew_current` | `Contract.recurring_cost`/`currency` — real, stored fields | **Fully implemented** from real data alone |
| `renew_plus_expansion` | `renew_current`'s real cost; no per-unit expansion price anywhere | **Computable only when the caller supplies** `expansion_additional_capacity`/`expansion_cost_per_unit`; otherwise honestly reports `evidence_available=False` |
| `replace` | Nothing — no replacement-asset pricing exists | **Computable only when the caller supplies** `replacement_purchase_cost` (support cost estimated via a documented default 18% industry-typical percentage if `replacement_support_cost_percent` is not also supplied — always stated as an assumption, never silently applied) |
| `migration` | Nothing — no migration-cost data exists | **Computable only when the caller supplies** `migration_one_time_cost` and `migration_new_annual_cost` |

This is not a limitation the master file asks this phase to work around — Task 13.2 explicitly says "**output assumptions and calculations**," which is exactly what happens: every option's result includes an `assumptions` list stating precisely what was supplied or defaulted, and never a fabricated number when nothing was supplied.

## Architecture (as built)

```
crewai.Task (build_cost_optimization_task)
        ↓ agent=
crewai.Agent "Cost Analyst" (build_cost_optimization_agent) — tools=[CostOptimizationTool]
        ↓ CostOptimizationTool.compare_options(asset_id, years, ...)
        ├─ AssetInventoryTool.get_asset_details()  → currency fallback
        ├─ ContractTool.search_contracts()          → real recurring_cost/currency
        └─ cost_calculations.py                     → annual_cost/multi_year_cost/
                                                        capacity_expansion_cost/migration_cost/support_cost
        ↓
{options: {renew_current, renew_plus_expansion, replace, migration}, selected_option: null}
```

## Consistency With Existing Architecture Documentation

- `docs/agents.md`'s pre-existing Phase 13 catalog row already named this agent's role **"Cost Analyst"** and its goal (compare the four named options using a deterministic cost engine, state assumptions and calculations, never auto-select) — the implementation here uses that exact role and goal.
- `docs/data-architecture.md` already noted "Cost ... remain[s] later tasks (Phase 2.4+)" — no dedicated Cost ORM entity was ever promised for this phase, and none was added here, consistent with Phase 12's same treatment of Risk.

## Actual Files Created

- `backend/app/tools/cost_calculations.py`
- `backend/app/tools/cost_optimization_tool.py`
- `backend/app/agents/cost_optimization_agent.py`
- `backend/tests/test_cost_calculations.py`
- `backend/tests/test_cost_optimization_tool.py`
- `backend/tests/test_cost_optimization_agent.py`
- `backend/tests/test_cost_evaluation_scenarios.py`

No existing file was modified. No new database table or column was added; no Cost ORM entity was created; no expansion/replacement/migration pricing dataset was invented.

## Known Limitation — Live LLM Agent Reasoning Was Not Tested

Same as Phases 6-12: no LLM API key is configured, `crew.kickoff()` was not run. Unlike a typical Agent-bearing phase, **every number `CostOptimizationTool` produces is fully deterministic and was genuinely, live tested** — hand-calculated totals were verified against the tool's output in Task 13.3's evaluation. Only the Agent's narrative synthesis of the four options remains structurally-verified-only.

## Evaluation — What Was Actually Tested

`test_cost_evaluation_scenarios.py` implements Task 13.3's five named scenarios:

1. **Arithmetic** — `renew_current` and `replace` totals verified against hand-calculated expected values (e.g. $12,000/yr × 5 years = $60,000; $100,000 purchase + 20%/yr × 2 years support = $140,000).
2. **Missing cost** — an asset with no contract at all, and a contract whose `recurring_cost` is explicitly `None`, both correctly report `renew_current` (and everything depending on it) as `evidence_available=False`, never a fabricated number.
3. **Different currencies** — a contract's own currency (e.g. EUR) is reported as-is, never silently converted or assumed to match the asset's currency (no exchange-rate data exists anywhere in this schema); an asset with no contract falls back to its own stored currency.
4. **Multi-year contracts** — a 1-year vs. 5-year horizon on the same contract produces correctly scaled totals; a compounding `annual_increase_rate` produces a correctly compounded total (hand-verified: $10,000 → $11,000 → $12,100 = $33,100).
5. **Expansion and migration cost** — both options correctly report `evidence_available=False` until the caller supplies the required assumptions, then correctly compute and combine the real renewal cost with the caller-supplied expansion/migration figures.

`test_cost_calculations.py` (15 tests) and `test_cost_optimization_tool.py` (14 tests) additionally cover: negative-input rejection for every function, zero-rate/flat-cost edge cases, missing asset, all four options present with `selected_option` always `null`, explicit vs. defaulted support-cost percentage, `_run()` dispatch and controlled errors (invalid UUID, missing asset), determinism.

## Security — Reviewed for This Phase's Actual Scope

`git status` confirmed clean before commit. New source/test files scanned for API-key/password/secret/private-key patterns — none found (only the string `OPENAI_API_KEY` as an environment-variable name in a test). `cost_calculations.py` is pure arithmetic with no I/O at all; `CostOptimizationTool` performs no HTTP calls, no raw SQL, no `eval`/`exec`; all database access is ORM-only, delegated to already-security-reviewed Tools (Phases 5, 7).

## Scope

Exactly Tasks 13.1, 13.2, and 13.3, as implemented.

## Out of Scope (confirmed not implemented in this phase)

Renewal Recommendation Agent (Phase 14) through Agent Visualization (Phase 20). No FastAPI route for cost comparison was added. No Cost ORM entity or expansion/replacement/migration pricing dataset was added.

## Dependencies

Phases 1-12 (all complete and approved). Directly composes `AssetInventoryTool` (Phase 5) and `ContractTool` (Phase 7).

## Future Considerations

If a future phase adds a real LLM API key, `crew.kickoff()` for the Cost Analyst Agent should be run for the first time and its narrative output validated against `CostComparison`. If a future phase is explicitly authorized to add per-unit expansion pricing, a vendor price list, or migration-cost data, `renew_plus_expansion`/`replace`/`migration` should be revisited to query that real data instead of requiring caller-supplied assumptions.
