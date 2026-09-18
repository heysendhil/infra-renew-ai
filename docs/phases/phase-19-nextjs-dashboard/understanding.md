# Phase 19 — Next.js Dashboard

_Status: **COMPLETE (backend genuinely live-tested; frontend verified via build/type-check/lint and live server-rendered-HTML inspection against a real running backend - not a visual browser, see the Testing note below)**_

## Purpose

Phase 19 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 19.1 — Dashboard.** Show: Total Assets, Upcoming Renewals, Renewals <30 Days, Renewals <90 Days, High Risk, Estimated Renewal Spend.
- **Task 19.2 — Renewal table.** Columns: Asset, Vendor, Contract, Expiry, Days Remaining, Risk, Annual Cost, Status.
- **Task 19.3 — Asset detail.** Show asset, contract, capacity, lifecycle, renewal, risk and cost.
- **Task 19.4 — Investigation page.** Show: Asset Analysis, Contract Analysis, Renewal Analysis, Capacity Analysis, Vendor Analysis, RAG Analysis, Risk Analysis, Cost Analysis, Recommendation.
- **Task 19.5 — Human approval UI.** Buttons: Approve Recommendation, Reject Recommendation, Request Re-analysis, Add Comment. Clearly display: AI GENERATED, HUMAN APPROVAL REQUIRED.

All five implemented.

## Explicit Judgment Call — Two Documented, Required-Now Backend Additions

**This is the most important fact about this phase.** Task 18.1 named exactly 8 endpoints; Task 19's five sub-tasks need aggregate/lookup data those 8 endpoints do not provide. Per this session's Dependency Rule, each gap was classified individually rather than blanket-invented:

1. **`GET /dashboard/summary`** (new) - Task 19.1's 6 widgets require a total asset count, three renewal-window counts, and an aggregated spend figure that no existing endpoint returns. This endpoint computes all of them from already-tested, deterministic sources only (`Asset`/`Contract` queries, `renewal_calculations`, Phase 8) - **required now**, not invented business logic.
2. **`GET /investigations?asset_id=`** (new) - Task 19.3's Asset Detail page needs to discover an asset's past investigations without already knowing a `job_id`. Backed by the same `InvestigationJobStore` Phase 18 already built, adding only a `list_by_asset()` lookup method - **required now**, no new store or schema.

Neither addition touches the Crew/Flow/LLM layer, invents a new ORM entity, or fabricates business data - both are read-only aggregations of Phases 5-18's already-tested Tools/stores.

## Explicit Judgment Call — "High Risk" Is Honestly Reported Unavailable, Never a New Heuristic

Task 19.1 asks for a "High Risk" count. Phase 12 deliberately made `overall_risk_level` an **LLM-only judgment** (`RiskAssessmentTool` returns structured factors; only the Agent's live reasoning classifies overall risk - see Phase 12's `understanding.md`). Computing a "High Risk" count would require either (a) a live LLM classifying every asset (not available in this environment) or (b) inventing a new, undocumented risk-bucketing formula in the API/frontend layer that contradicts Phase 12's own design decision. Neither is acceptable. `GET /dashboard/summary` returns `high_risk_count: null, high_risk_evidence_available: false`, and the Dashboard widget honestly displays "Not available" with the real reason - never a fabricated number. This is not a phase-blocking gap: the other 5 widgets are fully, genuinely computable and delivered.

## Design Decision — Server Actions, Not CORS

The frontend never calls FastAPI directly from the browser. Every read happens in a Server Component (`lib/api.ts`, server-only); every mutation (`startInvestigation`, `approveRecommendation`, `rejectRecommendation`, the status poll) is a React Server Function (`"use server"`, `lib/actions.ts` and per-route `actions.ts` files) that runs on the Next.js server and calls FastAPI server-to-server. This keeps `docs/architecture.md`'s "Next.js → FastAPI → CrewAI Flow" boundary literal - FastAPI needs no CORS configuration at all, and the browser never has a direct network path to the backend.

## Design Decision — "Add Comment" Is Not a Standalone Persisted Action

Task 19.5 lists "Add Comment" as one of four buttons alongside Approve/Reject/Request Re-analysis. No Phase 18 endpoint stores a standalone comment independent of an approve/reject decision (`ApprovalActionRequest.comment` only exists attached to that decision). Rather than invent a new comment-storage endpoint Task 18.1 never named, "Add Comment" is implemented as a text field on the same form as Approve/Reject - the comment is recorded together with whichever decision the human makes. This is documented here as a scope decision, not silently resolved.

## Design Decision — Risk/Cost on the Asset Detail Page Come From the Latest Investigation

Task 19.3 asks the Asset Detail page to show risk and cost. No standalone per-asset `GET .../risk` or `.../cost` endpoint exists (Risk/Cost are only produced as part of a full investigation, Phase 14/17/18). The Asset Detail page shows the most recent **completed** investigation's risk/cost summary when one exists (via the new `GET /investigations?asset_id=`), and otherwise offers a "Run Investigation" button rather than fabricating a value - consistent with every other phase's evidence-availability pattern.

## Architecture (as built)

```
Browser
  → Next.js Server Components (lib/api.ts)   — reads: GET /assets, /contracts, /vendors,
                                                 /renewals/upcoming, /dashboard/summary,
                                                 /investigations, /investigations/{id}
  → Next.js Server Actions (lib/actions.ts)  — writes: POST /renewals/investigate,
                                                 /recommendations/{id}/approve|reject
→ FastAPI (Phase 18) → InfraRenewFlow (Phase 17) → Crew (Phase 16) → Agents/Tools
```

Pages: `/` (Dashboard, Task 19.1), `/renewals` (Renewal table, Task 19.2), `/assets/[assetId]` (Asset detail, Task 19.3), `/investigations/[jobId]` (Investigation page + Human approval UI, Tasks 19.4/19.5).

## A Real, Documented Test-Fixture Finding — `DetachedInstanceError` With a Shared Session

While writing `test_list_investigations_by_asset_returns_matching_jobs_most_recent_first`, accessing an untouched ORM object's attribute (`other_asset.id`) *after* a prior `InfraRenewFlow` run had already closed the shared `db_session` fixture raised a genuine `sqlalchemy.orm.exc.DetachedInstanceError`. Root cause: `InfraRenewFlow`'s internal steps call `db.close()` on whatever `session_factory()` returns; in production `session_factory` is `SessionLocal` (a fresh `Session()` per call, where closing is normal and expected), but the test fixture overrides it to `lambda: db_session` (one shared `Session` reused across multiple investigate calls), so closing it expunges every object the session was tracking. **This is a test-fixture behavior, not a product defect** - fixed by capturing needed ORM attribute values as plain strings before any investigate call, never by changing `InfraRenewFlow`'s (correct, production-appropriate) session lifecycle.

## Actual Files Created

**Backend:**
- `backend/app/schemas/dashboard.py`, `backend/app/api/dashboard.py`
- `backend/tests/test_dashboard_api.py`

**Backend (modified):**
- `backend/app/services/investigation_store.py` — added `InvestigationJobStore.list_by_asset()`
- `backend/app/api/renewals.py` — added `GET /investigations?asset_id=`
- `backend/app/main.py` — registered the dashboard router
- `backend/tests/test_renewal_api.py` — added 3 tests for the new list endpoint

**Frontend:**
- `frontend/lib/types.ts`, `api.ts`, `actions.ts`, `format.ts`
- `frontend/app/page.tsx` (Dashboard, replacing the placeholder scaffold page)
- `frontend/app/renewals/page.tsx`
- `frontend/app/assets/[assetId]/page.tsx`, `actions.ts`
- `frontend/app/investigations/[jobId]/page.tsx`, `actions.ts`, `investigation-poller.tsx`
- `frontend/app/components/nav.tsx`, `badges.tsx`, `stat-card.tsx`, `key-value-grid.tsx`

No database schema change beyond the already-established, process-local `InvestigationJobStore` (Phase 18).

## Known Limitation — Frontend Testing Method (Read Before Trusting "It Works")

**No browser or visual-rendering tool is available in this environment.** Per this session's instruction that UI claims must be honestly scoped, here is exactly what was and was not verified:

- **Verified**: `npx tsc --noEmit` (zero errors), `npm run lint` (zero errors, after fixing one real `react-hooks/refs` violation), `npm run build` (production build succeeds, all 4 routes compile).
- **Verified live, end to end**: a temporary FastAPI backend was started against a freshly-seeded SQLite database (real Phase 3 synthetic data, 40 assets), and the repository's own already-running Next.js dev server (started independently of this session, left untouched and never killed) picked up every new page via Turbopack hot-reload. Each of the 4 pages was fetched with `curl` and its **server-rendered HTML** was inspected: the Dashboard showed real counts (`Total Assets: 40`, real renewal-window counts, real `Estimated Renewal Spend: 32,206.48 USD`, and the honest "High Risk: Not available" message); the Renewal table showed real asset names/vendors/contract numbers/dates; the Asset Detail page showed real asset/contract/capacity fields and a working investigation form; a real investigation was started via a direct `POST /renewals/investigate` call (confirmed to genuinely transition `pending → running → completed` on the live async server, unlike `TestClient`'s synchronous shortcut), and the Investigation page rendered all 9 required section headings, the DRAFT communication draft, all 4 Task 19.5 buttons, and both the "AI Generated"/"Human Approval Required" badges; a real approve action was submitted and its confirmation banner text ("Recommendation approved. No real commercial transaction was executed...") was confirmed present in the page's React payload; an unknown asset ID correctly returned `404`.
- **Not verified**: actual interactive behavior in a browser (client-side hydration, the polling component's `setInterval`/`router.refresh()` cycle firing correctly, CSS visual layout/responsiveness, keyboard/mouse interaction, dark-mode toggling). These require a real browser, which this environment does not provide. This is reported honestly rather than claimed.

## Security — Reviewed for This Phase's Actual Scope

`git status` confirmed clean before commit. New/modified files (backend and frontend) scanned for API-key/password/secret/private-key patterns — zero matches. No CORS was enabled on FastAPI (not needed - see Design Decision above), keeping the backend's attack surface unchanged from Phase 18. No new database schema, no new credentials, no `.env` file was created or committed (`BACKEND_URL` has a safe, non-secret default and is read via `process.env`, never hard-coded to a real deployment target).

## Scope

Exactly Tasks 19.1 through 19.5, as implemented, plus the two documented required-now backend additions.

## Out of Scope (confirmed not implemented in this phase)

Agent Visualization (Phase 20). No authentication/authorization UI. No comment persisted independent of an approve/reject decision (see Design Decision above). No visual/E2E browser testing (Playwright is explicitly a V1.5 technology per `CLAUDE.md`, not yet introduced).

## Dependencies

Phases 1-18 (all complete and approved). Directly calls the 8 Task 18.1 endpoints plus the 2 new required-now endpoints.

## Future Considerations

If a future phase adds a real LLM API key, the Dashboard's "High Risk" widget should be revisited once `overall_risk_level` can be genuinely computed per asset (likely via a new bulk-risk-summary endpoint, not yet built). If Playwright/E2E testing is introduced in a V1.5 phase, this phase's pages are the natural first target for real browser-based verification of what this phase could only confirm via server-rendered HTML.
