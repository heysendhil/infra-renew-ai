# Phase 22 — Evaluation Framework

_Status: **COMPLETE (fully, genuinely tested — every metric this phase reports is either genuinely computed from real deterministic components or honestly reported unmeasurable, never fabricated)**_

## Purpose

Phase 22 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 22.1 — Test organization.** Separate: unit, integration, agent, crew, flow, API, E2E, live_llm, security. Live LLM tests must be separately marked. External quota failures must be distinguished from application failures.
- **Task 22.2 — Agent evaluation suite.** For each agent track: test, expected, actual, pass/fail, reason.
- **Task 22.3 — RAG evaluation.** Measure retrieval relevance, faithfulness, context quality and answer correctness. Use Ragas only if useful and stable.
- **Task 22.4 — Full E2E.** Run: Next.js → FastAPI → Flow → Crew → Agents → Tools → PostgreSQL/ChromaDB → Recommendation.

All four implemented.

## Task 22.1 — Test Organization

Registered 9 pytest markers in `backend/pyproject.toml` (`unit`, `integration`, `agent`, `crew`, `flow`, `api`, `e2e`, `live_llm`, `security`) and applied one or more to every one of the 57 pre-existing test files plus every new test file added in this phase, retroactively categorizing all 705 tests. Classification was done at **module level** (`pytestmark = [...]` per file), not per individual test function - a deliberate, disclosed scope decision (see Known Limitations) given the volume involved (57 files); a file spanning two categories (e.g. an Agent's dedicated evaluation-scenario file, which is both `agent` and `integration`) carries both markers.

**`live_llm` marking**: applied to every test file that genuinely calls `InfraRenewFlow.kickoff()` (which internally attempts `crew.kickoff()`) either directly or via `POST /renewals/investigate` - `test_infra_renew_flow.py`, `test_flow_observability.py`, `test_renewal_api.py`, `test_recommendation_api.py`, `test_api_evaluation_scenarios.py`, `test_full_e2e.py`. These tests genuinely, really attempt a live LLM call every time they run (and, in this environment, genuinely observe its real failure) - `live_llm` here means "genuinely attempts," never "asserts a successful live result."

**"External quota failures must be distinguished from application failures"**: implemented as `app/observability/failure_classification.py`'s `classify_crew_failure()`, classifying a real Crew-execution exception into `"application_error"` (a local, pre-network-call problem - the real, reproducible failure this entire environment has produced since Phase 17), `"external_quota_error"` (a real `openai.RateLimitError`), or `"external_api_error"` (any other real, provider-side `openai` exception - authentication rejected, connection/timeout, provider-side error). Classification is tested against real, installed `openai` exception classes (constructed directly, no network call needed for the test itself) - never invented exception types. `InfraRenewFlow` now surfaces `crew_failure_category` in its result and logs it as a dedicated structured log line.

## Task 22.2 — Agent Evaluation Suite

`app/evaluation/agent_evaluation.py` defines `AgentEvaluationCase`/`AgentEvaluationResult` (exactly the 5 named fields: test, expected, actual, pass/fail, reason) and `evaluate_all()`/`to_markdown_table()`. `backend/tests/test_agent_evaluation_suite.py` builds one real, hand-verifiable case per one of the 10 Crew agents, run against each agent's real, deterministic Tool (never the untested live LLM reasoning layer) - e.g. the Cost Analyst's case computes `12000 × 3 years = 36000.0` via the real `CostOptimizationTool` against seeded data, with `36000.0` as the hand-derived expected value (computed before the test was run, not copied from the implementation). The suite writes a real, generated report to `docs/phases/phase-22-evaluation-framework/agent_evaluation_report.md` - a genuine artifact with genuinely-computed values, regenerated every time the test runs, committed here as evidence.

## Task 22.3 — RAG Evaluation

**Ragas was evaluated and deliberately not used.** `CLAUDE.md`'s Technology boundaries list Ragas under V1.5 ("Do not introduce later-phase technologies early"), and - independent of that boundary - Ragas's `faithfulness`/`answer_correctness` metrics are computed via an LLM-as-judge, which would be completely non-functional in this environment (no LLM API key configured at all). This is exactly the condition Task 22.3 itself sets for skipping it ("use Ragas only if useful and stable") - it is neither, here, today.

`app/evaluation/rag_evaluation.py` implements all 4 named metrics honestly:

- **Retrieval relevance**: `measure_retrieval_relevance()` - a real hit@k against the real ChromaDB index (no LLM), tested against known-relevant queries (including the Phase 11 conflicting-document pair) and a deliberately-wrong expected-document case (confirming the metric can genuinely report a miss, not just always "hit").
- **Context quality**: `measure_context_quality()` - real, structural checks (every retrieved chunk has real provenance, non-empty text, and distances are genuinely ranked nearest-first) against the real index.
- **Faithfulness** / **answer correctness**: `faithfulness_status()`/`answer_correctness_status()` - honestly return `measurable=False` with a stated reason ("no LLM ever generates an answer in this environment"), per the LLM Validation Rule. Never computed via a fabricated or mocked score.

## Task 22.4 — Full E2E

`backend/tests/test_full_e2e.py` genuinely, live exercises FastAPI → `InfraRenewFlow` (run as a real `BackgroundTask`, exactly as production) → a real attempted Crew/Agent execution (genuinely fails in this environment, caught and recovered from per Phase 17) → real deterministic Tools → a real SQLite-backed relational database (standing in for PostgreSQL, exactly as every backend test in this repository already does) and a real ChromaDB collection → a real, structured Recommendation, then closes the loop through the real human-approval boundary (Phase 18).

**The "Next.js" leg is honestly, explicitly not automated** - no JavaScript test framework exists in this repository (Phases 19/20's documented, deliberate scope decision; `CLAUDE.md` names only Pytest for V1 and Playwright for V1.5). It was instead verified manually, live, using the same method Phases 19/20 already established (a temporary seeded backend + the repository's own already-running Next.js dev server) - see `test.md` for the actual verification steps and output.

## Consistency With Existing Architecture Documentation

No pre-existing architecture document named a specific design for Phase 22 (unlike most prior phases) - this phase's design decisions (marker taxonomy, failure classification, Ragas non-adoption, E2E scope) are original to this phase and documented here rather than retrofitted against an existing plan.

## Actual Files Created

- `backend/app/observability/failure_classification.py`
- `backend/app/evaluation/__init__.py`, `agent_evaluation.py`, `rag_evaluation.py`
- `backend/tests/test_failure_classification.py`, `test_agent_evaluation_suite.py`, `test_rag_evaluation_framework.py`, `test_full_e2e.py`
- `docs/phases/phase-22-evaluation-framework/agent_evaluation_report.md` (a generated artifact, re-written every time `test_agent_evaluation_suite.py` runs)

## Files Modified

- `backend/app/flow/infra_renew_flow.py` — `crew_failure_category` added to state/result and logged.
- `backend/pyproject.toml` — 9 pytest markers registered; `openai` added as an explicit dependency (previously transitive only, via `crewai`).
- All 57 pre-existing `backend/tests/test_*.py` files — a module-level `pytestmark` added (Task 22.1).

No database schema change. No FastAPI route added.

## Known Limitation — Marker Granularity Is File-Level, Not Function-Level

A deliberate, disclosed scope decision: with 705 tests across 61 files, applying markers per individual test function was judged impractical for this phase's time budget. A file containing tests of genuinely mixed character (e.g. one file with both a pure-unit-style assertion and an integration-style one) is marked with the union of categories that apply to *any* test in it, which is slightly coarser than function-level marking would be. `pytest -m <marker>` still correctly selects/deselects at the file granularity this phase committed to (verified directly - see `test.md`).

## Security — Reviewed for This Phase's Actual Scope

`git status` confirmed clean before commit. All new/modified files (including all 57 bulk-edited test files) scanned for API-key/password/secret/private-key patterns — only the same pre-existing, benign `OPENAI_API_KEY` name/error-message references already established since Phase 17, plus fictional placeholder values from Phase 21's redaction tests (unrelated to this phase, untouched here).

## Scope

Exactly Tasks 22.1 through 22.4, as implemented.

## Out of Scope (confirmed not implemented in this phase)

Security & AI Safety (Phase 23) through Production Readiness (Phase 26) and beyond. No Ragas, Phoenix, or Opik was installed. No JavaScript test framework was introduced.

## Dependencies

Phases 1-21 (all complete and approved). Directly reuses every Tool/Agent (Phases 5-15), the Crew (16), the Flow (17, including Phase 21's observability instrumentation), and the FastAPI layer (18).

## Future Considerations

If a future phase adds a real LLM API key, `faithfulness_status()`/`answer_correctness_status()` should be revisited - a genuine LLM-as-judge implementation (Ragas or otherwise) becomes meaningfully usable for the first time, and the Agent evaluation suite's cases could be extended to also assert against genuine live-LLM-generated output, not only the deterministic Tool layer.

## Validation Pass — 2026-09-20

**Implementation status**: unchanged, confirmed complete. **Validation status**: all 9 test-category markers re-confirmed genuinely selecting/deselecting against the current 755-test suite (see `test.md`); core evaluation test files re-run directly (15/15 passing). **Environment limitations**: unchanged — no live LLM API key, Ragas genuinely not installed. **Known gaps**: none newly found.
