# Phase 12 — Risk Assessment Agent

_Status: **Planned**_

## Testing Objective

**PLANNED — NOT YET IMPLEMENTED**. Once implemented, verify that Phase 12 (Risk Assessment Agent) satisfies the master file's task text (see `plan.md` in this directory) and does not regress any earlier phase.

## Test Strategy

**PLANNED — NOT YET IMPLEMENTED**. Based on the pattern established in Phases 0-3: automated pytest against a throwaway SQLite/in-memory test database (never a live PostgreSQL server or real LLM calls in the default suite), plus manual FastAPI regression checks.

## Unit Tests

**PLANNED — NOT YET IMPLEMENTED**. No test files exist for this phase yet.

## Integration Tests

**PLANNED — NOT YET IMPLEMENTED**.

## Negative Tests

**PLANNED — NOT YET IMPLEMENTED**. Per this phase's own Task 12.2 ('Risk evaluation'): Test critical asset, low-risk asset, expiring contract, EOL asset, high utilization, missing evidence and conflicting evidence. Nothing beyond the master file's own text for this phase should be invented.

## Security Tests

**PLANNED — NOT YET IMPLEMENTED**. Applicable only to the extent this phase's own tasks above touch authentication, RBAC, an externally-reachable endpoint, an LLM, or document ingestion; comprehensive security/AI-safety testing across the whole system is Phase 23's dedicated responsibility.

## Data/AI Evaluation

**PLANNED — NOT YET IMPLEMENTED**. Per this phase's own Task 12.2 ('Risk evaluation'): Test critical asset, low-risk asset, expiring contract, EOL asset, high utilization, missing evidence and conflicting evidence.

## Regression Tests

**PLANNED — NOT YET IMPLEMENTED**. Once implemented, the full backend test suite (all prior phases) must be re-run and confirmed passing before this phase is considered complete.

## Exit Criteria

**PLANNED — NOT YET IMPLEMENTED**. Per the pattern established in Phases 0-3: all this phase's tests passing, `pip check` clean, FastAPI regression confirmed, no secrets committed.

## Approval Gate

**PLANNED — NOT YET IMPLEMENTED**. Per `CLAUDE.md`, this phase must STOP and wait for explicit human approval before any later phase begins.
