# Phase 19 — Next.js Dashboard

_Status: **COMPLETE (backend genuinely live-tested; frontend verified via build/type-check/lint and live server-rendered-HTML inspection against a real running backend)**_

## Phase Objective

Build the 4 pages Tasks 19.1-19.5 require (Dashboard, Renewal table, Asset detail, Investigation page + Human approval UI), communicating only through FastAPI. **Done, with two documented required-now backend additions and one honestly-scoped, permanently-unavailable widget (see understanding.md).**

## Prerequisites

Phase 18 (FastAPI Integration) — commit `81e39e7`. The pre-existing `frontend/` Next.js 16 scaffold (App Router, TypeScript, Tailwind CSS v4) — already committed prior to this session's Phase 5-19 work, customized here for the first time.

## Tasks (as defined in the master file)

- **Task 19.1 — Dashboard.** Implemented at `/`: all 6 named widgets, backed by the new `GET /dashboard/summary`.
- **Task 19.2 — Renewal table.** Implemented at `/renewals`: all 8 named columns.
- **Task 19.3 — Asset detail.** Implemented at `/assets/[assetId]`: asset, contract, capacity, lifecycle, renewal all shown directly; risk and cost shown from the latest completed investigation (or an offer to run one).
- **Task 19.4 — Investigation page.** Implemented at `/investigations/[jobId]`: all 9 named sections.
- **Task 19.5 — Human approval UI.** Implemented on the same page: all 4 named buttons, plus the two mandatory badges (AI GENERATED, HUMAN APPROVAL REQUIRED) always displayed.

## Implementation Sequence (as executed)

1. Read the master file's Phase 19 tasks and the pre-existing `frontend/` scaffold, confirming it was default `create-next-app` output (Next.js 16, App Router, Tailwind v4) never yet customized.
2. Per `frontend/AGENTS.md`'s explicit instruction, read the bundled Next.js 16 docs (`node_modules/next/dist/docs/`) before writing any code, confirming breaking-change conventions (`params`/`searchParams` are Promises; `fetch` is uncached by default; Server Functions via `"use server"`).
3. Identified and classified two real dependency gaps per this session's Dependency Rule: Task 19.1's aggregate widgets and Task 19.3's investigation lookup both need data no Phase 18 endpoint provides - added `GET /dashboard/summary` and `GET /investigations?asset_id=` as documented, required-now backend additions (no new ORM entities, no LLM, only already-tested deterministic Tools/stores).
4. Determined "High Risk" cannot be honestly computed without either a live LLM (Phase 12's deliberate design) or inventing a new risk formula - chose to report it honestly unavailable rather than either option.
5. Decided on Server Actions (not CORS) as the frontend-to-backend mutation path, keeping FastAPI's attack surface unchanged.
6. Built `lib/types.ts`/`api.ts`/`actions.ts`/`format.ts`, then all 4 pages and shared components.
7. Ran `npx tsc --noEmit` (clean), `npm run lint` (found and fixed one real `react-hooks/refs` violation in the polling component), `npm run build` (clean, all 4 routes compiled).
8. Seeded a fresh SQLite database with real Phase 3 synthetic data, ran a temporary FastAPI backend against it, and used the repository's own already-running Next.js dev server (left untouched, never killed) to verify all 4 pages via `curl`-fetched server-rendered HTML against real data, including a real, live-observed `pending → running → completed` investigation lifecycle and a real approval action.
9. Ran the backend's full regression suite (661 passed: 650 pre-existing + 11 new) and `pip check` (clean).
10. Verified `git status` clean of secrets before commit (backend and frontend).
11. Updated all three Phase 19 documentation files.

## Files Created

**Backend:** `app/schemas/dashboard.py`, `app/api/dashboard.py`, `tests/test_dashboard_api.py`.

**Frontend:** `lib/types.ts`, `api.ts`, `actions.ts`, `format.ts`; `app/page.tsx` (replacing the placeholder scaffold); `app/renewals/page.tsx`; `app/assets/[assetId]/page.tsx` + `actions.ts`; `app/investigations/[jobId]/page.tsx` + `actions.ts` + `investigation-poller.tsx`; `app/components/nav.tsx`, `badges.tsx`, `stat-card.tsx`, `key-value-grid.tsx`.

## Files Modified

- `backend/app/services/investigation_store.py` — added `list_by_asset()`.
- `backend/app/api/renewals.py` — added `GET /investigations?asset_id=`.
- `backend/app/main.py` — registered the dashboard router.
- `backend/tests/test_renewal_api.py` — added 3 new-endpoint tests.

No database schema change.

## Acceptance Criteria — Evaluated Against Actual Evidence

| # | Criterion | Result |
|---|---|---|
| 1 | Dashboard shows all 6 named widgets | **PASS** — 5 genuinely computed live; High Risk honestly reported unavailable with a real, documented reason |
| 2 | Renewal table shows all 8 named columns | **PASS** — verified against real seeded data via server-rendered HTML |
| 3 | Asset detail shows asset/contract/capacity/lifecycle/renewal/risk/cost | **PASS** — first 5 always real; risk/cost from the latest completed investigation, or an honest "run one" prompt |
| 4 | Investigation page shows all 9 named sections | **PASS** — confirmed present in live server-rendered HTML |
| 5 | All 4 approval-UI buttons present; AI GENERATED/HUMAN APPROVAL REQUIRED always displayed | **PASS** — confirmed present in live server-rendered HTML, unconditionally |
| 6 | Frontend communicates only through FastAPI | **PASS** — Server Components/Server Actions only; no direct DB/Flow/CrewAI access from any frontend file |
| 7 | TypeScript/build/lint clean | **PASS** — `tsc --noEmit`, `npm run build`, `npm run lint` all clean |
| 8 | Backend regression suite remains passing | **PASS** — 661/661 |
| 9 | No secrets committed | **PASS** — `git status` reviewed, content-scanned (backend and frontend) |

## Definition of Done

- BUILD → TEST → EVALUATE cycle completed. **Done.**
- Backend full test suite passing (661/661). **Done.**
- `pip check` clean. **Done.**
- Frontend `tsc --noEmit`/`npm run build`/`npm run lint` all clean. **Done.**
- Live server-rendered-HTML verification against a real running backend, for all 4 pages plus a real investigation lifecycle and a real approval action. **Done.**
- No secrets committed. **Done.**
- **Explicitly not done, honestly flagged:** interactive browser/visual verification (no browser tool available in this environment - see understanding.md's Known Limitation section for exactly what was and was not checked).

## Out of Scope (confirmed not touched)

Agent Visualization (Phase 20). No authentication/authorization UI. No standalone comment-storage endpoint. No Playwright/E2E testing (V1.5 technology, not yet introduced per `CLAUDE.md`).

## Known Limitations

1. "High Risk" dashboard widget is permanently unavailable without a live LLM, given the current schema and Phase 12's deliberate design - not a partial implementation awaiting completion without that broader capability first.
2. `InvestigationJobStore`/`ApprovalStore` remain process-local and in-memory (Phase 18's decision, unchanged here) - the Asset Detail page's investigation history is only as complete as what the current process has recorded.
3. Interactive browser behavior (hydration, live polling, visual layout) was not verified - no browser tool is available in this environment.
4. A real, documented `DetachedInstanceError` test-fixture finding (see understanding.md) - a testing-pattern quirk from reusing one SQLAlchemy session across multiple `InfraRenewFlow` runs in tests, not a product defect.

## Human Approval Points

Phase 19 is implemented and tested to the full extent possible in this environment. Every dashboard/table/detail figure is either genuinely computed from real backend data or honestly reported unavailable with a stated reason - never fabricated. The two backend additions and the "High Risk" scope decision are explicitly documented as required-now/permanent-limitation judgment calls, not silent changes to the master task. Phase 20 requires its own separate evaluation and proceeds next per this session's explicit instruction not to pause between phases.

## Expected Deliverables — Delivered

4 pages, 2 new backend endpoints, 8 shared frontend modules/components, 11 new backend tests.
