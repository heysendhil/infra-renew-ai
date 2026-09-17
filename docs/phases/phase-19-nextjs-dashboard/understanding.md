# Phase 19 — Next.js Dashboard

_Status: **Planned**_

## Purpose

Phase 19 (Next.js Dashboard) is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` under "# Phase 19 — Next.js Dashboard". Its tasks, as written in the master file, are:

- **Task 19.1 — Dashboard.** Show Total Assets, Upcoming Renewals, Renewals <30 Days, Renewals <90 Days, High Risk, Estimated Renewal Spend.
- **Task 19.2 — Renewal table.** Columns: Asset, Vendor, Contract, Expiry, Days Remaining, Risk, Annual Cost, Status.
- **Task 19.3 — Asset detail.** Show asset, contract, capacity, lifecycle, renewal, risk and cost.
- **Task 19.4 — Investigation page.** Show Asset/Contract/Renewal/Capacity/Vendor/RAG/Risk/Cost Analysis and the Recommendation.
- **Task 19.5 — Human approval UI.** Buttons: Approve Recommendation, Reject Recommendation, Request Re-analysis, Add Comment. Clearly display AI GENERATED / HUMAN APPROVAL REQUIRED.

**PLANNED — NOT YET IMPLEMENTED**. Nothing in this phase has been built. This document is a forward-looking plan derived only from the master task file and the existing architecture documents (`docs/architecture.md`, `docs/agents.md`, `docs/data-architecture.md`, `docs/security-architecture.md`, `docs/human-in-the-loop.md`) — it is not a description of working code.

## Business Context

This phase serves InfraRenew AI's overall goal: evidence-based, human-approved infrastructure renewal recommendations (see `docs/human-in-the-loop.md`). It sits at position 19 in the master file's phase sequence and depends on every phase before it being complete and approved.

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

Any phase numbered higher than 19, and any functionality not explicitly listed in this phase's tasks above.

## Dependencies

Phase 18 (FastAPI Integration) and all phases before it must be complete and approved first.

## Future Considerations

**PLANNED — NOT YET IMPLEMENTED**. No implementation exists to evaluate for future considerations yet.
