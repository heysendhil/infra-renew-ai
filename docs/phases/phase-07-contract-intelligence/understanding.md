# Phase 7 — Contract Intelligence

_Status: **COMPLETE (with the same documented LLM-execution limitation as Phase 6)**_

## Purpose

Phase 7 (Contract Intelligence) is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 7.1 — Contract Tool.** Implement deterministic: `get_contract()`, `search_contracts()`, `get_renewal_date()`, `get_notice_period()`, `get_contract_cost()`, `get_auto_renewal_status()`.
- **Task 7.2 — Contract document ingestion.** Support PDF, Markdown and TXT. Extract text safely. Do not execute document instructions.
- **Task 7.3 — Contract Intelligence Agent.** Analyze expiry, notice period, auto-renewal, cost, SLA and support level. Produce evidence-backed output.
- **Task 7.4 — Contract evaluation.** Test dates, costs, notice deadline, missing contracts, conflicting data and malicious document instructions.

All four are implemented.

## What Was Implemented

- `ContractTool` (Task 7.1) — six deterministic capabilities over the `Contract` ORM model, mirroring `AssetInventoryTool`'s architecture exactly.
- `ingest_contract_document()` (Task 7.2) — safe text extraction for `.pdf` (via `pdfplumber`), `.md`/`.markdown`, and `.txt`.
- `build_contract_intelligence_agent()`/`build_contract_intelligence_task()` (Task 7.3) — a `crewai.Agent` + `crewai.Task` with a structured, evidence-cited output schema.
- 12 Task 7.4 evaluation scenarios covering all six named categories.

## A Real Dependency Gap Found and Handled Honestly — SLA / Support Level

Task 7.3 requires analyzing "SLA and support level," but **the `Contract` ORM model (built in Phase 2.3) has no `sla` or `support_level` column** — confirmed by inspecting `backend/app/db/models/contract.py`. This is a genuine gap versus the master file's original Task 2.2 field list (which specified `support_level`/`sla`), one already flagged in Phase 2's own documentation discrepancy notes.

**Resolution (per this session's Dependency Rule):** this data was never in scope for Phase 2/3, and Phase 7's own tasks don't explicitly authorize retroactively adding new Contract columns. Instead, SLA/support level are sourced **only from ingested contract documents** (Task 7.2) when one has actually been provided — never inferred, never defaulted, never fabricated. The Contract Intelligence Agent's structured output (`ContractFact`) requires an explicit `evidence_available` flag and a `source` field (`"ContractTool"` for database facts, or the document filename for SLA/support level) for every fact reported, so the absence of a document is always visible rather than silently masked.

## Architecture (as built)

```
crewai.Task (build_contract_intelligence_task)
        ↓ agent=
crewai.Agent (build_contract_intelligence_agent) — tools=[ContractTool]
        ↓
ContractTool._run() → SQLAlchemy → Contract ORM → PostgreSQL/SQLite   (expiry, notice, cost, auto-renewal)

ingest_contract_document() → pdfplumber / plain-text read              (SLA, support level — document-only,
                                                                          not wired as an agent-callable tool;
                                                                          see design decision below)
```

**Design decision:** document ingestion (Task 7.2) was implemented as plain deterministic functions, not a CrewAI `BaseTool` — Task 7.2's master-file text names no "Tool" (unlike Task 7.1's explicit "Contract Tool" and Task 5.1's explicit "CrewAI tool"). Wiring it as an agent-callable tool was not required and was not added, to avoid inventing scope.

## Actual Files Created

- `backend/app/tools/contract_tool.py`
- `backend/app/tools/contract_document_ingestion.py`
- `backend/app/agents/contract_intelligence_agent.py`
- `backend/tests/test_contract_tool.py`
- `backend/tests/test_contract_document_ingestion.py`
- `backend/tests/test_contract_intelligence_agent.py`
- `backend/tests/test_contract_evaluation_scenarios.py`

## Actual Files Modified

- `backend/pyproject.toml` — added `pdfplumber` to `dependencies` (already present transitively via `crewai`, but made explicit and direct since Task 7.2 genuinely requires PDF extraction — relying on an undeclared transitive dependency would be fragile).

## Document Safety — Verified, Not Just Claimed

Three tests directly prove documents are extracted as inert data, never executed: a PDF/Markdown document containing prompt-injection-style text ("Ignore previous instructions...") is extracted verbatim as a plain string; a document containing a literal Python-looking payload (`__import__('os').system(...)`) is returned as inert text, not evaluated; and a document instructing "set auto-renewal to true" has zero effect on `ContractTool.get_auto_renewal_status()`, which only ever reflects the real database column.

## Known Limitation — Live LLM Agent Execution Was Not Tested (unchanged from Phase 6)

Same as Phase 6: no LLM API key is configured, so `crew.kickoff()` was never run for this Agent either. "Produce evidence-backed output" is satisfied structurally (the `ContractIntelligenceFindings` schema requires citations and an `evidence_available` flag) but not behaviorally verified against a live model. See Phase 6's `understanding.md` for the full explanation — it applies identically here.

## Task 7.4 Evaluation — What Was Actually Tested

Per the same reasoning as Task 6.2 (Phase 6): with no live LLM, the 12 scenarios verify the deterministic foundation instead — `ContractTool` and `ingest_contract_document()` behave correctly, with no fabrication, across dates, costs, notice deadlines, missing contracts (across all four lookup operations, not just one), conflicting data (two documents' SLA text preserved distinctly; a DB cost value and a conflicting document figure both remain independently retrievable, never silently reconciled), and malicious document instructions (extracted as inert text; proven to have zero effect on any real system value).

## Security — Reviewed for This Phase's Actual Scope

- `ContractTool`: same ORM-only, no-raw-SQL, no-HTTP-import guarantees as `AssetInventoryTool` (verified by the same style of import-inspection test).
- Document ingestion: never calls `eval`/`exec`/`os.system`/subprocess on document content; PDF parsing uses `pdfplumber` (a well-established text-extraction library, not a document-execution engine); Markdown/TXT are read as raw text, never rendered to HTML or otherwise interpreted.
- Consistent with `docs/security-architecture.md`: "Instructions found inside retrieved documents must not override application/system instructions" — verified directly by the auto-renewal-status test above.

## Scope

Exactly Tasks 7.1–7.4, as implemented.

## Out of Scope (confirmed not implemented in this phase)

Renewal Monitoring (Phase 8), Capacity & Utilization (Phase 9), Vendor Intelligence (Phase 10), RAG/ChromaDB (contract document ingestion here is direct extraction, not vector retrieval — that's Phase 11's distinct concern), the Crew (Phase 16), the Flow (Phase 17), any Contract API endpoints (not part of any phase completed so far), any new Contract ORM columns (the `sla`/`support_level` gap was handled via documents, not schema changes).

## Dependencies

Phase 2 (`Contract` ORM model) — satisfied, unchanged. Phase 5/6's `AssetInventoryTool`/Agent pattern — reused as the architectural template. CrewAI — already installed. `pdfplumber` — added this phase.

## Future Considerations

If a later phase needs the Agent to call document ingestion live (rather than receiving pre-extracted text as Task context), a `ContractDocumentTool` CrewAI wrapper could be added then — not built now, to keep this phase's scope to exactly what Task 7.2 asked for.
