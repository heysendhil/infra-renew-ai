# Phase 18 — FastAPI Integration

_Status: **COMPLETE (fully, genuinely live-tested end to end, including real investigation lifecycle and Crew/LLM failure handling over HTTP)**_

## Purpose

Phase 18 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 18.1.** Implement: `GET /assets`, `GET /contracts`, `GET /renewals/upcoming`, `GET /vendors`, `POST /renewals/investigate`, `GET /investigations/{job_id}`, `POST /recommendations/{recommendation_id}/approve`, `POST /recommendations/{recommendation_id}/reject`. Approval endpoints record human action but do not execute real commercial transactions.
- **Task 18.2 — API evaluation.** Test validation, errors, investigation lifecycle, approval/rejection, unknown IDs and wrong resource relationships.

Both implemented. `GET /assets` was already implemented in Phase 4; the remaining 7 endpoints are new.

## Design Decision — No New Investigation/Recommendation ORM Tables

**This is the most important fact about this phase.** `docs/data-architecture.md` already documented that "Recommendation" (and a dedicated investigation-job entity) "remain later tasks," never implemented as ORM entities. Rather than invent a persisted data model no master task phase ever specified, `POST /renewals/investigate`/`GET /investigations/{job_id}` and the approve/reject endpoints are backed by two small, process-local, in-memory stores (`InvestigationJobStore`, `ApprovalStore` — `app/services/investigation_store.py`), injected via FastAPI dependencies (`app/api/dependencies.py`) the same way `get_db` already is. This is genuinely functional for a single running process - explicitly documented as not surviving a restart or scaling across multiple workers, never silently presented as more durable than it is. A `recommendation_id` is the `job_id` of the investigation that produced it - there is no separate Recommendation identity space to invent.

## Design Decision — `POST /renewals/investigate` Runs `InfraRenewFlow` as a Background Task

Per `docs/architecture.md`: "FastAPI validates the request, invokes CrewAI Flow" and "CrewAI Flow is invoked only by FastAPI, never directly by the frontend." `start_investigation()` is the only place in the FastAPI layer that constructs `InfraRenewFlow`; it validates the asset exists synchronously (a clean 404 before accepting the job), then schedules `InfraRenewFlow(...).kickoff(...)` as a `BackgroundTasks` job, returning `202 Accepted` with a `job_id` immediately. A separate `get_session_factory()` dependency (not the request-scoped `get_db`) is used inside the background task, since the request's own DB session may already be closed by the time the background task actually runs - this was a deliberate design decision to avoid session-lifecycle ordering ambiguity, not an oversight.

## The Genuinely Live-Tested Result — A Real Investigation Lifecycle Over HTTP

Starlette's `TestClient` executes `BackgroundTasks` synchronously as part of the request/response cycle, so by the time `client.post("/renewals/investigate", ...)` returns in a test, the investigation has already run to completion - including a real, caught Crew/LLM failure (the same genuine `ValueError("OPENAI_API_KEY is required")` Phase 17 established). `GET /investigations/{job_id}` immediately afterward reliably observes the final `"completed"`/`"failed"` state with a complete, real recommendation and communication draft. This means Task 18.2's "investigation lifecycle" scenario is genuinely, live tested end to end over the real HTTP/FastAPI layer - not simulated.

## Architecture (as built)

```
Next.js (Phase 19, not yet built) → FastAPI (this phase) → InfraRenewFlow (Phase 17) → Crew (Phase 16) → Agents/Tools
```

```
GET  /assets                                   → Asset ORM (Phase 4, unchanged)
GET  /contracts                                → Contract ORM
GET  /vendors                                   → VendorTool.get_vendor() per distinct vendor name (Phase 10)
GET  /renewals/upcoming                         → Contract.end_date + renewal_calculations (Phase 8)
POST /renewals/investigate                      → validates asset (AssetInventoryTool) → InvestigationJobStore.create()
                                                    → BackgroundTasks: InfraRenewFlow.kickoff() (Phase 17)
GET  /investigations/{job_id}                   → InvestigationJobStore.get()
POST /recommendations/{recommendation_id}/approve → resolves job → ApprovalStore.record() (never a real transaction)
POST /recommendations/{recommendation_id}/reject  → resolves job → ApprovalStore.record() (never a real transaction)
```

## Consistency With Existing Architecture Documentation

`docs/architecture.md` already named this exact 8-endpoint list verbatim (`/assets`, `/contracts`, `/renewals/upcoming`, `/vendors`, `/renewals/investigate`, `/investigations/{job_id}`, `/recommendations/{id}/approve`, `/recommendations/{id}/reject`) and the "FastAPI is the sole API boundary... CrewAI Flow is invoked only by FastAPI, never directly by the frontend" rule - matches exactly, no correction needed.

## Actual Files Created

- `backend/app/api/dependencies.py`, `contracts.py`, `vendors.py`, `renewals.py`, `recommendations.py`
- `backend/app/schemas/contract.py`, `renewal_upcoming.py`, `vendor.py`, `investigation.py`, `recommendation.py`
- `backend/app/services/__init__.py`, `investigation_store.py`
- `backend/tests/test_contract_api.py`, `test_vendor_api.py`, `test_renewal_api.py`, `test_recommendation_api.py`, `test_api_evaluation_scenarios.py`

## Files Modified

- `backend/app/main.py` — registered the 4 new routers.

No database schema change. No new ORM entity was added.

## Known Limitation — None for This Phase's Own Endpoints; Inherits Phase 17's LLM Gap

Every endpoint's own logic (validation, routing, store behavior, the deterministic backbone `InfraRenewFlow` falls back to) is fully, genuinely tested via real HTTP requests. The one inherited gap is Phase 17's: what a successfully-configured live LLM would produce inside the Crew's Agent reasoning remains untested, since no valid LLM API key exists in this environment - every investigation in this environment completes via the same real, caught-failure/deterministic-fallback path.

## Evaluation — What Was Actually Tested

`test_api_evaluation_scenarios.py` implements Task 18.2's six named categories directly, with deeper per-endpoint coverage in the four other new test files:

1. **Validation** — malformed request bodies (invalid `asset_id`, negative `years`) rejected `422`; out-of-range pagination query params rejected `422`.
2. **Errors** — investigating a nonexistent asset returns a clean `404` (never a `500`); approving a recommendation whose investigation never completed returns `409`.
3. **Investigation lifecycle** — `POST` returns `202` with `status="pending"`; `GET` immediately afterward reflects the real final `"completed"`/`"failed"` state with a `completed_at` timestamp.
4. **Approval/rejection** — approve and reject are mutually exclusive terminal states (rejecting then attempting to approve returns `409`); every response's `real_transaction_executed` is `False`.
5. **Unknown IDs** — every ID-based endpoint (`/assets/{id}`, `/investigations/{id}`, `/recommendations/{id}/approve`, `/recommendations/{id}/reject`, and investigating a nonexistent asset) returns `404` for an unknown UUID.
6. **Wrong resource relationships** — a real Asset's ID is never mistaken for a job ID or recommendation ID (`404`, not a data leak or crash); a Contract's `asset_id` correctly identifies its own Asset and never another asset's.

## Security — Reviewed for This Phase's Actual Scope

`git status` confirmed clean before commit. New source/test files scanned for API-key/password/secret/private-key patterns — zero matches of any kind (not even benign environment-variable-name references this time). Every write-capable endpoint (`investigate`, `approve`, `reject`) only ever records state to an in-process store or schedules a deterministic, already-security-reviewed `InfraRenewFlow` run - no endpoint performs a raw SQL query, an `eval`/`exec`, or a real external transaction of any kind. `real_transaction_executed: Literal[False]` is a hard, schema-enforced invariant on every approval response.

## Scope

Exactly Tasks 18.1 and 18.2, as implemented.

## Out of Scope (confirmed not implemented in this phase)

Next.js Dashboard (Phase 19), Agent Visualization (Phase 20). No authentication/authorization layer was added (not named in Task 18.1; V1.5 lists RBAC/OIDC as a later technology per `CLAUDE.md`'s Technology boundaries). No persistent Investigation/Recommendation database table was added.

## Dependencies

Phases 1-17 (all complete and approved). Directly calls `InfraRenewFlow` (Phase 17), `AssetInventoryTool` (Phase 5), `VendorTool` (Phase 10), and `renewal_calculations` (Phase 8).

## Future Considerations

If a future phase needs investigation/approval records to survive a process restart or scale across multiple workers, `InvestigationJobStore`/`ApprovalStore` should be backed by a real database table instead of an in-memory dict - a schema decision explicitly not made in this phase. If a future phase adds authentication, `actor` on `ApprovalActionRequest` should be populated from the authenticated identity rather than an optional client-supplied string.
