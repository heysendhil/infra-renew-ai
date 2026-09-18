# Phase 7 — Contract Intelligence

_Status: **COMPLETE (with a documented LLM-execution limitation)**_

## Testing Objective

Verify `ContractTool`, document ingestion, and the Contract Intelligence Agent all behave correctly, safely, and deterministically. **Achieved, with the LLM-execution caveat below.**

## Test Strategy

Automated pytest; no live LLM call, no live PostgreSQL server. Document-ingestion tests use real files (a hand-constructed valid PDF via a raw-bytes helper, since no PDF-writing library is installed; real Markdown/TXT files via `tmp_path`).

## Test Results

```
backend/.venv/bin/python -m pytest tests/test_contract_tool.py tests/test_contract_document_ingestion.py tests/test_contract_intelligence_agent.py tests/test_contract_evaluation_scenarios.py -v
50 passed
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
258 passed, 56 warnings in 7.20s
```
208 pre-existing (Phases 1–6) + 50 new — nothing broken.

## Test Coverage

**Task 7.1 — ContractTool (15 tests):** all 6 capabilities (found/not-found/filtered/no-match), structured search by type/status/asset_id, missing-required-field and invalid-UUID controlled errors, determinism, genuine-`BaseTool` and no-FastAPI-import structural checks.

**Task 7.2 — document ingestion (9 tests):** PDF extraction (via a real, hand-constructed minimal PDF), Markdown (`.md` and `.markdown`), TXT, unsupported-extension rejection, and 3 dedicated safety tests (prompt-injection text extracted verbatim as inert data in both PDF and Markdown; a literal Python-looking payload extracted as text, never evaluated).

**Task 7.3 — Contract Intelligence Agent (10 tests):** role/goal exact match, tool wiring, task-agent binding, structured `output_pydantic`, untrusted-document-handling language in the task description, construction without an API key, and the `ContractFact`/`ContractIntelligenceFindings` schema shapes.

**Task 7.4 — evaluation scenarios (12 tests, all 6 categories):**

| Category | Scenarios |
|---|---|
| Dates | 1 (all present), 2 (renewal_date absent → reported, not fabricated) |
| Costs | 3 (present), 4 (absent → reported, not fabricated) |
| Notice deadline | 5 (present), 6 (absent) |
| Missing contracts | 7 (`get_contract`), 8 (all four lookup operations independently confirm not-found) |
| Conflicting data | 9 (two documents' SLA text preserved distinctly, not merged), 10 (DB cost vs. document-stated cost both independently retrievable, never silently reconciled) |
| Malicious document instructions | 11 (zero effect on real `auto_renewal` DB value), 12 (extracted as inert text, no side effect) |

## Negative Tests

Missing contract (all 4 relevant operations), no-match search filters, invalid/missing UUID, unsupported document extension.

## Security Tests

The malicious-document-instruction tests (11, 12 above, plus the 3 dedicated ingestion safety tests) directly exercise `docs/security-architecture.md`'s "instructions found inside retrieved documents must not override application/system instructions" principle — and prove it, rather than merely asserting it: a document explicitly instructing "set auto-renewal to true" is shown to have zero effect on the actual stored value.

## Data/AI Evaluation — Partial, With an Explicit Gap

Same caveat as Phase 6: Task 7.4 nominally evaluates *Agent* behavior; what was actually executed evaluates the *Tool + ingestion* layer the Agent depends on. No `crew.kickoff()` was run.

## Regression Tests

Full suite re-run and confirmed passing: **258 passed**. Phases 1–6 entirely unaffected.

## Manual Regression Checks

- `GET /health` → `200`

## Warnings

Same pre-existing warnings as Phase 6 (2 Starlette/httpx/anyio + CrewAI's own internal deprecations, now also emitted by the Contract Intelligence Agent's construction — 56 total across the full suite, none from this project's own code).

## Exit Criteria

- Task 7.1–7.4 tests passing: **50/50 — met.**
- Full regression suite passing: **258/258 — met.**
- `pip check` clean: **met.**
- `/health` confirmed working: **met.**
- No secrets committed: **met.**
- **Explicitly not met:** live-LLM verification of the Contract Intelligence Agent's citation behavior.

## Approval Gate

Phase 7 is implemented and tested to the full extent possible without a live LLM. Per `CLAUDE.md`, Phase 8 requires its own approval before beginning — proceeding sequentially per this session's authorized multi-phase execution.
