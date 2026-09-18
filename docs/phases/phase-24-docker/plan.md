# Phase 24 — Docker

_Status: **PARTIALLY COMPLETE — Tasks 24.1/24.2 done and verified as thoroughly as possible without Docker; Task 24.3's literal `docker compose up` execution is a genuine, disclosed blocker (Docker is not installed in this environment) — see `understanding.md`.**_

## Phase Objective

Containerize the frontend and backend, define a 4-service Docker Compose topology (frontend/backend/postgres/chromadb), and validate the complete application under it. **Tasks 24.1/24.2 done; Task 24.3 blocked by environment, not by design.**

## Prerequisites

Phase 23 (Security & AI Safety) — commit `e8c5937`. The full backend (Phases 5-23) and frontend (Phases 19-20) — containerized without modifying their tested behavior beyond two additive, off-by-default hooks.

## Tasks (as defined in the master file)

- **Task 24.1 — Dockerfiles.** Implemented: `backend/Dockerfile`, `frontend/Dockerfile`, both with `.dockerignore`.
- **Task 24.2 — Docker Compose.** Implemented: `docker-compose.yml` with exactly `frontend`/`backend`/`postgres`/`chromadb`.
- **Task 24.3 — Run and validate.** **Blocked**: Docker is not installed in this environment. Validated everything possible without it (see below); did not fabricate a `docker compose up` result.

## Implementation Sequence (as executed)

1. Confirmed Docker is genuinely unavailable (`docker`, `docker compose`, `podman`, `docker-compose`, `colima` all checked — none exist).
2. Inspected the real backend dependency/build setup (`pyproject.toml`, no lock file, no `[build-system]` table) and confirmed `pip install .` works in a clean venv before writing the Dockerfile around it.
3. **Found and fixed a real bug**: an initial Dockerfile draft copied `pyproject.toml`, ran `pip install .`, then copied `app/` afterward (for layer-cache efficiency) — confirmed via a real local install that this produces a silently-empty 9KB wheel with no application code. Fixed by copying `app/` before installing; re-verified the resulting wheel is the correct, full 124KB build.
4. Investigated the existing ChromaDB integration (`app/rag/chroma_client.py`) and found it used only an embedded `PersistentClient` (a documented Phase 11 deviation) — since Task 24.2 explicitly names `chromadb` as its own compose service, added real, `CHROMA_HOST`-gated `HttpClient` support so the compose topology is genuinely functional, not decorative. Verified additive (all 749 pre-existing tests unaffected) via 3 new dedicated tests.
5. Investigated database initialization and found no migration tool exists and nothing creates tables outside test fixtures — added a `CREATE_TABLES_ON_STARTUP`-gated `Base.metadata.create_all()` call to `app/main.py`, off by default specifically so it never affects `pytest` (every test imports `app.main`). Verified via 3 new subprocess-based tests proving both the on and off behavior genuinely.
6. Added `output: "standalone"` to `next.config.ts`; ran a real `npm run build` and confirmed `.next/standalone/server.js` was produced.
7. Wrote both Dockerfiles and `docker-compose.yml`; validated `docker-compose.yml` as well-formed YAML with the exact expected services/networks/volumes.
8. **Simulated both containers' exact runtime behavior outside Docker** (the maximum honest validation possible): reproduced the backend Dockerfile's install+run sequence in an isolated venv and confirmed a real `uvicorn` process serves `/health`/`/docs`/`/openapi.json` (all `200`) and genuinely creates database tables; reproduced the frontend Dockerfile's final-stage file layout and confirmed `node server.js` serves real pages reflecting live data from a real backend via `BACKEND_URL`.
9. Ran a real repository-wide secret scan (this phase's own Phase 23 deliverable) against the new files — found 3 genuine, disclosed false positives (the intentional, non-secret local-only Postgres default already established by `app/config.py`) and added `docker-compose.yml`/`.env.example` to `ALLOWLISTED_FILES` with a stated reason, rather than weakening the scanner's pattern.
10. Ran the full backend regression suite (749/749) and frontend type-check (`tsc --noEmit`, 0 errors).
11. Cleaned up a stray `build/` artifact accidentally created in the repo by this phase's own local `pip install .` verification; added `build/` to `.gitignore`.
12. Updated all three Phase 24 documentation files, explicitly disclosing Task 24.3's execution gap rather than fabricating a pass.

## Files Created

- `backend/Dockerfile`, `backend/.dockerignore`, `frontend/Dockerfile`, `frontend/.dockerignore`
- `docker-compose.yml`, `.env.example` (repo root)
- `backend/tests/test_chroma_client.py`, `test_startup_table_creation.py`

## Files Modified

- `backend/app/rag/chroma_client.py`, `backend/app/main.py` — additive, env-gated real functionality (see `understanding.md`).
- `backend/app/security/secret_scanner.py` — 2 new, justified allowlist entries.
- `frontend/next.config.ts` — `output: "standalone"`.
- `.gitignore` — `build/` added.

## Acceptance Criteria — Evaluated Against Actual Evidence

| # | Criterion | Result |
|---|---|---|
| 1 | Dockerfiles exist for frontend and backend | **PASS** — both written, both verified by reproducing their exact logic outside Docker (see below) |
| 2 | Compose defines frontend/backend/postgres/chromadb | **PASS** — `docker-compose.yml` parsed and confirmed to contain exactly these 4 services |
| 3 | `docker compose up` runs and the complete application is validated | **BLOCKED, HONESTLY DISCLOSED** — Docker is not installed in this environment; not run; not claimed as passing |
| 4 | Backend image would actually work (install + serve) | **PASS (simulated outside Docker)** — a real `pip install .` + `uvicorn` process, run exactly as the Dockerfile specifies, served `/health`/`/docs`/`/openapi.json` (all `200`) and created real database tables |
| 5 | Frontend image would actually work (build + serve) | **PASS (simulated outside Docker)** — a real `npm run build` + the exact final-stage file layout + `node server.js` served real pages reflecting live backend data |
| 6 | ChromaDB is a real, addressable service the backend uses, not decorative | **PASS** — real `HttpClient` support added and tested (though the actual container itself was never started) |
| 7 | No secrets committed | **PASS** — real repository-wide scan; 2 new, individually-justified allowlist entries for a known, disclosed non-secret placeholder |
| 8 | Existing functionality preserved | **PASS** — 749/749 backend tests, 0 frontend type errors |

## Definition of Done

- BUILD → TEST → EVALUATE cycle completed for everything achievable without Docker. **Done.**
- Full backend test suite passing (749/749). **Done.**
- Frontend type-checks cleanly. **Done.**
- No secrets committed. **Done.**
- Both Dockerfiles' real logic verified by reproduction outside Docker. **Done.**
- Actual `docker compose up` execution: **NOT done — genuine environmental blocker, explicitly disclosed, not fabricated.**

## Out of Scope (confirmed not touched)

CI/CD (Phase 25) through Predictive Renewal Intelligence (Phase 29) and beyond. No Kubernetes/orchestration. No production deployment.

## Known Limitations

1. Task 24.3's actual `docker compose up` execution could not be performed — no Docker installation exists in this environment.
2. The `chromadb` service's healthcheck command is unverified against the real `chromadb/chroma` image.
3. Neither Dockerfile has actually been built into an image by `docker build`.
4. `CREATE_TABLES_ON_STARTUP` is a substitute for a real migration tool (none authorized for V1) — it creates tables but cannot version or alter an existing schema.

## Human Approval Points

Phase 24 implements everything the master file specifies for Tasks 24.1/24.2, verified as thoroughly as this environment allows. Task 24.3's literal instruction ("Run: docker compose up") could not be executed because Docker itself is not installed here — this is disclosed as a genuine blocker per this session's explicit rule against fabricating results, not glossed over or falsely marked complete. Phase 25 requires its own separate evaluation and proceeds next per this session's explicit instruction not to pause between phases; Phase 25's own Docker-image-build validation step (Task 25.2) will face the identical constraint and will be handled the same way.

## Expected Deliverables — Delivered

2 Dockerfiles + `.dockerignore` files, a 4-service `docker-compose.yml`, a `.env.example`, 2 real additive backend code changes (ChromaDB HTTP client support, guarded startup table creation) with 6 new passing tests, and the maximum honest validation of both images achievable without Docker itself installed.
