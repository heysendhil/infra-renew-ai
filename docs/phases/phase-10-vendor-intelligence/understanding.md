# Phase 10 — Vendor Intelligence

_Status: **COMPLETE (with the same documented LLM-execution limitation as Phases 6-9, plus documented data-availability gaps)**_

## Purpose

Phase 10 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 10.1 — Vendor Tool.** Implement: `get_vendor()`, `get_vendor_lifecycle()`, `get_eol()`, `get_eos()`, `get_upgrade_options()`.
- **Task 10.2 — Vendor Intelligence Agent.** Analyze lifecycle and support implications.

Both implemented.

## A Real Dependency Gap, Handled Exactly as Instructed — No Vendor Model, No Lifecycle Dataset

**This is the most important fact about this phase.** Vendor is **not** a separate ORM entity in this repository — it is a plain string (`Asset.vendor` / `Contract.vendor_name`). Master Task 2.3 ("Vendor model") and Task 3.4 ("Vendor lifecycle" — simulated EOL, EOS, support availability, upgrade-path data) were never implemented — both already documented as gaps in Phase 2's and Phase 3's own documentation.

Per this session's explicit instruction — *"Do NOT invent a Vendor model unless the Phase 10 master task explicitly requires one"* (it does not) — **no Vendor model was created.** Instead, each of the five capabilities was evaluated individually against what real data actually exists, rather than treating the whole Tool as one binary "possible/impossible":

| Capability | What's real | Implementation |
|---|---|---|
| `get_vendor()` | `Asset.vendor`/`Contract.vendor_name` rows | **Fully implemented** — aggregates real asset/contract counts and categories per vendor name |
| `get_eos()` | `Asset.support_end_date` (a real column) and `LifecycleStatus.END_OF_SUPPORT` (a real enum value) | **Fully implemented** — both the boolean flag and the actual date are real |
| `get_eol()` | `LifecycleStatus.END_OF_LIFE` (a real enum value) — but **no `eol_date` column exists anywhere** | **Partially implemented** — `is_end_of_life` is a real fact; `eol_date` is always explicitly reported as unavailable, never fabricated |
| `get_vendor_lifecycle()` | `Asset.lifecycle_status` values, aggregated per vendor | **Implemented as a real, derived breakdown** (e.g. `{"active": 2, "end_of_support": 1}`) — not the EOL/EOS/support-availability/upgrade-path dataset Task 3.4 would have provided, since that dataset doesn't exist |
| `get_upgrade_options()` | Nothing — no field in the schema represents upgrade paths at all | **Always reports evidence unavailable**, honestly, for every asset — never a fabricated suggestion |

## Architecture (as built)

```
crewai.Task (build_vendor_intelligence_task)
        ↓ agent=
crewai.Agent (build_vendor_intelligence_agent) — tools=[VendorTool]
        ↓
VendorTool._run() → SQLAlchemy → Asset/Contract ORM (filtered by vendor name string)
```

## Design Decision — Vendor-wide vs. Asset-level Operations

`get_vendor()`/`get_vendor_lifecycle()` accept a `vendor_name` (aggregating across all of that vendor's assets/contracts); `get_eol()`/`get_eos()`/`get_upgrade_options()` accept an `asset_id` (a specific piece of equipment's lifecycle is what EOL/EOS/upgrade questions are normally asked about, not a vendor as a whole). This split is not stated in the master file's one-line function names — it is documented here as an explicit implementation design decision.

## Consistency With Existing Architecture Documentation

`docs/agents.md`'s pre-existing Phase 10 catalog row already named this agent's role **"Vendor Lifecycle Analyst"** — the implementation here uses that exact role, confirmed by a dedicated test (`test_role_matches_docs_agents_md_catalog_entry`), rather than inventing a different name.

## Actual Files Created

- `backend/app/tools/vendor_tool.py`
- `backend/app/agents/vendor_intelligence_agent.py`
- `backend/tests/test_vendor_tool.py`
- `backend/tests/test_vendor_intelligence_agent.py`
- `backend/tests/test_vendor_evaluation_scenarios.py`

No existing file was modified. No new database table or column was added; no Vendor model was created.

## Known Limitation — Live LLM Agent Execution Was Not Tested (unchanged from Phases 6-9)

Same as before: no LLM API key configured, `crew.kickoff()` was not run.

## Evaluation — What Was Actually Tested

The master file defines no separate "Task 10.3 evaluation" for this phase (unlike Phase 9's Task 9.3) — Phase 10 has only Tasks 10.1 and 10.2. Per this session's general "test all Phase 10 requirements" instruction, `test_vendor_evaluation_scenarios.py` still exercises `VendorTool` thoroughly (10 scenarios): known vendor with multiple asset categories, unknown vendor, an asset already at end-of-life (real flag, no fabricated date), an asset at end-of-support with a real date, an active asset correctly reporting neither, upgrade options never fabricated even for an EOL asset, missing asset across all asset-level operations, a mixed lifecycle-status breakdown across one vendor's assets, an invalid asset ID, and deterministic repeated aggregation.

## Security — Reviewed for This Phase's Actual Scope

Same guarantees as Phases 5-9: ORM-only queries (`Asset.vendor ==`/`Contract.vendor_name ==`, both parameterized), no raw SQL, no HTTP import.

## Scope

Exactly Tasks 10.1 and 10.2, as implemented.

## Out of Scope (confirmed not implemented in this phase)

RAG Knowledge Base (Phase 11), any Vendor ORM model or vendor lifecycle dataset (explicitly not added, per this phase's instructions), the Crew (Phase 16), the Flow (Phase 17), any Vendor API endpoints.

## Dependencies

Phase 2 (`Asset`/`Contract` ORM models) — satisfied, unchanged. Phase 5-9's Tool/Agent pattern — reused as the architectural template.

## Future Considerations

If a future phase is explicitly authorized to implement Master Task 2.3 (Vendor model) and/or Task 3.4 (vendor lifecycle dataset), `get_vendor_lifecycle()`, `get_eol()`, and `get_upgrade_options()` should be revisited to query that real data instead of deriving from `Asset.lifecycle_status` or reporting unavailable.
