# Phase 22 — Evaluation Framework

_Status: **Planned**_

## Phase Objective

Per the master file: implement the tasks listed below for Phase 22 (Evaluation Framework). **PLANNED — NOT YET IMPLEMENTED**.

## Prerequisites

Phase 21 (Observability) approved and complete. All phases before it also approved.

## Tasks (as defined in the master file)

- **Task 22.1 — Test organization.** Separate unit, integration, agent, crew, flow, API, E2E, live_llm, security tests. Live LLM tests must be separately marked; external quota failures distinguished from application failures.
- **Task 22.2 — Agent evaluation suite.** For each agent track: test, expected, actual, pass/fail, reason.
- **Task 22.3 — RAG evaluation.** Measure retrieval relevance, faithfulness, context quality and answer correctness. Use Ragas only if useful and stable.
- **Task 22.4 — Full E2E.** Run Next.js -> FastAPI -> Flow -> Crew -> Agents -> Tools -> PostgreSQL/ChromaDB -> Recommendation.

## Implementation Sequence

**PLANNED — NOT YET IMPLEMENTED**. Per `CLAUDE.md`'s mandatory methodology, these tasks would be executed **one at a time**, each following Build → Test → Evaluate → Approve → Next Task, with an explicit STOP for human approval after each task before proceeding to the next.

## Dependencies

Phase 21 and all phases before it.

## Acceptance Criteria

**PLANNED — NOT YET IMPLEMENTED**. Per the master file, acceptance for each task above is whatever that task's own text literally states (e.g. specific endpoints, specific tool functions, "no invented assets", "do not automatically approve an option"). No additional acceptance criteria beyond what the master file states should be introduced when this phase is actually implemented.

## Definition of Done

**PLANNED — NOT YET IMPLEMENTED**. Based on the pattern established in Phases 0-3: full backend test suite passing, `pip check` clean, FastAPI `/health` regression confirmed, no secrets committed, and explicit human approval recorded before moving to the next task.

## Human Approval Points

**PLANNED — NOT YET IMPLEMENTED**. Per `CLAUDE.md`, each task in this phase must STOP and wait for explicit approval before the next task begins; this phase must not proceed automatically to any later phase.

## Expected Deliverables

**PLANNED — NOT YET IMPLEMENTED**. Per the master file's task text above — nothing beyond what is explicitly listed there.
