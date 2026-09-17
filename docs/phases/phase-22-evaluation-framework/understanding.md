# Phase 22 — Evaluation Framework

_Status: **Planned**_

## Purpose

Phase 22 (Evaluation Framework) is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` under "# Phase 22 — Evaluation Framework". Its tasks, as written in the master file, are:

- **Task 22.1 — Test organization.** Separate unit, integration, agent, crew, flow, API, E2E, live_llm, security tests. Live LLM tests must be separately marked; external quota failures distinguished from application failures.
- **Task 22.2 — Agent evaluation suite.** For each agent track: test, expected, actual, pass/fail, reason.
- **Task 22.3 — RAG evaluation.** Measure retrieval relevance, faithfulness, context quality and answer correctness. Use Ragas only if useful and stable.
- **Task 22.4 — Full E2E.** Run Next.js -> FastAPI -> Flow -> Crew -> Agents -> Tools -> PostgreSQL/ChromaDB -> Recommendation.

**PLANNED — NOT YET IMPLEMENTED**. Nothing in this phase has been built. This document is a forward-looking plan derived only from the master task file and the existing architecture documents (`docs/architecture.md`, `docs/agents.md`, `docs/data-architecture.md`, `docs/security-architecture.md`, `docs/human-in-the-loop.md`) — it is not a description of working code.

## Business Context

This phase serves InfraRenew AI's overall goal: evidence-based, human-approved infrastructure renewal recommendations (see `docs/human-in-the-loop.md`). It sits at position 22 in the master file's phase sequence and depends on every phase before it being complete and approved.

## What This Phase Builds

**PLANNED — NOT YET IMPLEMENTED**. Per the master file, this phase is expected to build exactly what the task list above describes — nothing more, nothing invented beyond it.

## Why It Matters

**PLANNED — NOT YET IMPLEMENTED**. Per the master file's framing, this phase is a prerequisite for later phases in the sequence (e.g. Crew/Flow assembly in Phases 16-17, or the FastAPI/dashboard integration in Phases 18-19) that depend on it.

## Architecture Context

See `docs/architecture.md` for the overall system architecture (User → Next.js → FastAPI → CrewAI Flow → Crew → Agents → Tools → PostgreSQL/ChromaDB → Evidence Validation → Human Approval → Final Report) and `docs/agents.md` for the planned agent catalog, where relevant to this phase.

## Key Concepts

Per `CLAUDE.md`'s Global Safety Rules, which apply to every phase: evidence over assumptions; deterministic tools for deterministic calculations; the LLM only where reasoning/generation is genuinely useful; no hallucinated infrastructure data; no autonomous production/commercial actions; small, testable components.

## Learning Objectives

**PLANNED — NOT YET IMPLEMENTED**. Understand what the master file requires before implementation begins, so the eventual build can be checked against this plan.

## Scope

Exactly the task(s) listed above, as written in the master file. No additional tasks, phases, or functionality.

## Out of Scope

Any phase numbered higher than 22, and any functionality not explicitly listed in this phase's tasks above.

## Dependencies

Phase 21 (Observability) and all phases before it must be complete and approved first.

## Future Considerations

**PLANNED — NOT YET IMPLEMENTED**. No implementation exists to evaluate for future considerations yet.
