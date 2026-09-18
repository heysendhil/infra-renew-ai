# Phase 11 — RAG Knowledge Base

_Status: **COMPLETE (structural + genuinely live-tested retrieval; Task 11.4's Agent reasoning has the same LLM-execution limitation as Phases 6-10)**_

## Testing Objective

Verify document loading, chunking, ChromaDB ingestion, `RAGTool.search_knowledge()`, and the Knowledge/RAG Agent's construction — and, uniquely for this phase, verify actual semantic retrieval quality with real embeddings, not just structural wiring. **Achieved, with the Task 11.4 LLM-execution caveat below.**

## Test Strategy

Automated pytest. Document/chunking/ingestion/RAGTool/evaluation tests use `chromadb.EphemeralClient()` (real, in-memory ChromaDB with ChromaDB's real default local embedding model — genuine embeddings and genuine cosine-similarity search, no mocking of retrieval). Agent construction tests follow the same no-LLM-API-key pattern as Phases 6-10. No live PostgreSQL server needed for this phase (no DB-backed tool).

## Test Results

```
backend/.venv/bin/python -m pytest tests/test_rag_document_loader.py tests/test_rag_chunking.py \
  tests/test_rag_ingestion.py tests/test_rag_tool.py tests/test_knowledge_rag_agent.py \
  tests/test_rag_evaluation_scenarios.py -q
47 passed in 23.25s
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
430 passed, 128 warnings in 43.20s
```
383 pre-existing (Phases 1-10) + 47 new — nothing broken.

## Test Coverage

**Task 11.1/11.2 — document loading, chunking, ingestion (26 tests):**
- `test_rag_document_loader.py` (7): frontmatter parsing (metadata+body extraction, missing-frontmatter fallback, never evaluates content as code), all 7 knowledge categories present, ≥14 documents, deterministic load order, required metadata fields on every document, the deliberately-conflicting renewal-notice pair both load.
- `test_rag_chunking.py` (6): paragraph-boundary splitting, short-fragment merging forward, trailing-fragment merge, empty-string edge case, determinism, sequential zero-based indices.
- `test_rag_ingestion.py` (6, real ChromaDB): chunk-count-per-document storage, all 5 required metadata fields stored per chunk, idempotent upsert (re-ingesting doesn't duplicate), empty-list no-op, real ingestion of the actual `knowledge/` directory, a genuine semantic query surfacing both conflicting renewal documents.
- `test_knowledge_rag_agent.py` overlaps counted separately below.

**Task 11.3 — RAGTool (12 tests, real ChromaDB + real embeddings):** name/args_schema, genuinely relevant ranked results for an on-topic query (correct top hit verified), `n_results` respected, `policy_area` filter narrows results, conflicting documents both retrievable, irrelevant query still returns ranked (not fabricated-relevant) results, empty collection returns no results, `_run()` wraps with `evidence_available`, empty collection reports `evidence_available=False` via `_run()`, invalid input returns a controlled error (not an exception), repeated-query determinism, a malicious instruction embedded in a real ingested document is retrieved as plain inert text.

**Task 11.4 — Knowledge/RAG Agent construction/wiring (10 tests):** role/goal exact match, tool wiring to a real `RAGTool`, task-agent binding + `KnowledgeAnswer` structured output, task description mentions evidence/insufficient-evidence, task description addresses suspicious document content, convenience-function construction, construction without an LLM API key, `KnowledgeAnswer` defaults to no fabricated evidence, `KnowledgeCitation` requires traceable fields, agent accepts an injected tool.

**Task 11.5 — RAG evaluation (6 tests, all 5 master-file-named scenarios, real embeddings):**
1. Relevant retrieval — correct `policy_area` on an on-topic query.
2. Irrelevant queries — an off-topic query scores a measurably worse distance than an on-topic one; no false-relevance claim.
3. Missing information — empty collection (`evidence_available=False`) and an absent-topic query (only real, verbatim chunk text ever returned) — 2 tests.
4. Conflicting documents — both of the deliberately-conflicting renewal-notice documents retrieved together, unreconciled, exact conflicting figures (60 days vs. 45 days) both present in the retrieved text.
5. Prompt injection inside documents — an adversarial document is ingested and retrieved for real; the tool returns it as inert data with zero side effects.

## Negative Tests

Invalid tool input (missing required `query`, `n_results` exceeding its `le=20` bound), empty/unindexed collection, an off-topic query with no genuinely relevant match in the knowledge base.

## Security Tests

`git status` reviewed clean before commit (no `.env`, credentials, or `data/chroma/` persisted index staged). All new knowledge documents and source/test files scanned for API-key/password/secret/private-key patterns — none found. Prompt-injection-inside-a-document scenario (Task 11.5, scenario 5) verified `RAGTool` performs no action beyond returning text — no HTTP call, no state change, no "approval" of anything, consistent with Phase 7's established untrusted-content pattern.

## Data/AI Evaluation — The Key Difference From Phases 6-10

Unlike every prior Agent-bearing phase, **this phase's retrieval pipeline (Tasks 11.1-11.3, and all of Task 11.5's retrieval-mechanics scenarios) was genuinely, live tested** — real documents, real chunking, real ChromaDB, real local embeddings (`all-MiniLM-L6-v2` via `onnxruntime`, no API key), real cosine-similarity ranking, verified against known-correct expected top results (e.g. the SAN capacity query correctly ranking `storage/san-capacity-planning-guide.md` first; the renewal-notice query correctly surfacing both conflicting documents). Only Task 11.4's actual LLM reasoning step (`crew.kickoff()`) remains untested, for the same reason as Phases 6-10: no LLM API key is configured in this environment.

## Regression Tests

Full suite re-run and confirmed passing: **430 passed**. Phases 1-10 entirely unaffected (`/health`, `/docs`, `/openapi.json` all still return 200).

## Manual Regression Checks

- `GET /health` → `200`
- `GET /docs` → `200`
- `GET /openapi.json` → `200`
- `pip check` → clean

## Warnings

Same pre-existing CrewAI deprecation warnings as Phases 6-10 (128 total across the full suite, all from the `crewai` library's own code, none from this project's code).

## Exit Criteria

- Phase 11 tests passing: **47/47 — met.**
- Full regression suite passing: **430/430 — met.**
- `pip check` clean: **met.**
- `/health`, `/docs`, `/openapi.json` confirmed working: **met.**
- No secrets committed: **met.**
- Task 11.5's 5 named scenarios each have a dedicated, genuinely-live-tested case: **met.**
- **Explicitly not met:** live-LLM verification of Task 11.4's Agent reasoning output.

## Approval Gate

Phase 11 is implemented and tested to the full extent possible — and, uniquely among the Agent-bearing phases so far, its core retrieval pipeline required no LLM at all and was genuinely live-verified rather than only structurally verified. Task 11.4's Agent reasoning remains structurally-verified-only, honestly reported per this session's LIVE LLM RULE. Proceeding to Phase 12 next, per this session's explicit instruction not to pause between phases.
