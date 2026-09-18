# Phase 24 — Docker

_Status: **PARTIALLY COMPLETE — Tasks 24.1 and 24.2 fully implemented and verified as thoroughly as possible without Docker itself; Task 24.3 ("Run: docker compose up. Validate the complete application.") could not be literally executed, because Docker is not installed in this environment. This is a genuine, disclosed environmental blocker, not a fabricated pass — see "Task 24.3" below and `test.md` for exactly what was verified instead.**_

## Purpose

Phase 24 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 24.1.** Create Dockerfiles for frontend and backend.
- **Task 24.2.** Create Docker Compose for: frontend, backend, postgres, chromadb.
- **Task 24.3.** Run `docker compose up`. Validate the complete application.

## Task 24.1 — Dockerfiles

`backend/Dockerfile` (`python:3.11-slim`) installs the real `[project]` dependency list from `backend/pyproject.toml` via `pip install .` (no Alembic/lock file — neither is an authorized V1 technology) and runs `uvicorn app.main:app`. **A real, confirmed bug was found and fixed while writing this file**: `app/` must be copied into the build context *before* `pip install .` runs — installing with only `pyproject.toml` present builds a silently-empty 9KB wheel (setuptools' auto-discovery finds no package to include), vs. a correct 124KB wheel once `app/` is present. Confirmed with a real local install in a throwaway venv before the Dockerfile was finalized.

`frontend/Dockerfile` (`node:20-slim`, 3-stage: `deps` → `builder` → `runner`) uses Next.js's `output: "standalone"` mode (added to `next.config.ts` this phase — verified with a real `npm run build`, confirmed `.next/standalone/server.js` exists and is a real, runnable server) so the final image carries only the traced-as-used `node_modules` subset, not the full dev dependency tree.

Both images read every runtime value (`DATABASE_URL`, `CHROMA_HOST`/`CHROMA_PORT`, `OPENAI_API_KEY`, `CREATE_TABLES_ON_STARTUP`, `BACKEND_URL`) from the process environment at container start — never copied in as a file or hard-coded (`CLAUDE.md`: "Never commit secrets or hard-code API keys — use environment variables").

## Task 24.2 — Docker Compose

`docker-compose.yml` (repo root, matching Task 0.1's original top-level layout and Task 24.3's literal `docker compose up` command with no path prefix) defines exactly the 4 named services:

- **postgres** (`postgres:16-alpine`) — a named volume for real persistence; `pg_isready` healthcheck.
- **chromadb** (`chromadb/chroma:latest`) — a named volume; a Python-`urllib`-based healthcheck (chosen over `curl`, since the official image is not confirmed to include `curl`).
- **backend** — depends on both being healthy; builds from `./backend`.
- **frontend** — depends on backend; builds from `./frontend`.

**A real, deliberate architectural decision, not a decorative compose entry**: Phase 11 originally used ChromaDB's embedded `PersistentClient` exclusively (documented then as a deviation from Task 1.4's original `.env.example` spec, since no separate Chroma server existed). Task 24.2 explicitly names `chromadb` as a peer service alongside `postgres` — a real, addressable server the backend must actually talk to, not an unused container running alongside a backend that ignores it. `app/rag/chroma_client.py`'s `get_chroma_client()` now genuinely supports both: a real `chromadb.HttpClient` connection when `CHROMA_HOST` is set (Docker Compose sets it), falling back to the original embedded `PersistentClient` otherwise — the exact, unchanged behavior every one of the 749 backend tests still uses (no test sets `CHROMA_HOST`, so this is purely additive; confirmed via the full regression suite and 3 new dedicated tests in `test_chroma_client.py`).

**A second, real, necessary addition**: no Alembic/migration tool exists (none is authorized for V1), and nothing previously created database tables outside of test fixtures — a fresh Compose Postgres container would have zero tables. `app/main.py` now calls `Base.metadata.create_all(bind=engine)` at import time, but **only** when `CREATE_TABLES_ON_STARTUP=true` is explicitly set (Docker Compose sets it for the backend service only) — every test imports `app.main`, so this is guarded off by default specifically so `pytest` never attempts a real database connection. Verified with 3 dedicated subprocess-based tests (`test_startup_table_creation.py`) that genuinely import `app.main` in a fresh process against a real SQLite file: the flag on produces real `assets`/`contracts`/`renewals` tables; the flag off (or unset) never touches the database file at all.

## Task 24.3 — Run and Validate (Genuine Blocker, Honestly Documented)

**Docker is not installed in this environment** (`docker`, `docker compose`, `podman`, `docker-compose`, and `colima` were all checked — none exist). Per this session's explicit rule ("Never fabricate test results... if a phase genuinely requires [X] to satisfy a mandatory acceptance criterion: STOP that phase [component]. Document the blocker. Do not falsely mark it Complete."), `docker compose up` was **not** run, and this phase does **not** claim the containerized application was validated by actually starting it under Docker.

**What was genuinely verified instead** (see `test.md` for full detail):

1. `docker-compose.yml` parses as valid YAML with exactly the 4 named services, expected networks/volumes.
2. Both Dockerfiles' real logic was reproduced and executed outside Docker: the backend's exact `pip install .` sequence, run in an isolated venv, produces a working install; a real `uvicorn app.main:app` process started from it responds `200` on `/health`, `/docs`, `/openapi.json`, and genuinely creates real tables when `CREATE_TABLES_ON_STARTUP=true`. The frontend's exact standalone build output, laid out exactly as the Dockerfile's final stage would, runs via `node server.js` and correctly serves real pages reflecting data from a real backend reached via `BACKEND_URL`.
3. The full backend regression suite (749/749) and frontend type-check (`tsc --noEmit`, 0 errors) both pass with every Phase 24 code change included.

This is the maximum honest validation achievable without Docker itself — it exercises the same real code paths and the same real runtime configuration Docker Compose would use, but it is **not** equivalent to an actual multi-container `docker compose up` (real container networking, the real `chromadb/chroma` and `postgres:16-alpine` images, real inter-container DNS resolution via service names, real healthcheck-gated startup ordering). None of that was executed. **This is a disclosed limitation, to be revisited if Docker becomes available in a future environment** — the compose file and both Dockerfiles are believed correct based on the evidence above, but "believed correct based on strong indirect evidence" is explicitly not the same claim as "validated by running `docker compose up`," and this document does not conflate the two.

## Actual Files Created

- `backend/Dockerfile`, `backend/.dockerignore`
- `frontend/Dockerfile`, `frontend/.dockerignore`
- `docker-compose.yml` (repo root)
- `.env.example` (repo root)
- `backend/tests/test_chroma_client.py`, `test_startup_table_creation.py`

## Files Modified

- `backend/app/rag/chroma_client.py` — `CHROMA_HOST`-gated real `HttpClient` support added (additive; embedded-client default unchanged).
- `backend/app/main.py` — `CREATE_TABLES_ON_STARTUP`-gated `Base.metadata.create_all()` added (additive; off by default, never affects tests).
- `backend/app/security/secret_scanner.py` — `docker-compose.yml`/`.env.example` added to `ALLOWLISTED_FILES` (both contain the same non-secret, throwaway local Postgres default `app/config.py` already used since an earlier phase — a real, disclosed false-positive, not a real credential).
- `frontend/next.config.ts` — `output: "standalone"` added.
- `.gitignore` — bare `build/` added (a real setuptools build artifact was accidentally created in the repo during this phase's own local `pip install .` verification and removed before commit).

No database schema change beyond the additive startup table-creation call. No new FastAPI routes.

## Consistency With Existing Architecture Documentation

`docs/architecture.md`/`docs/data-architecture.md` describe PostgreSQL and ChromaDB as the system's real persistence layers but did not previously specify a container topology — this phase's compose design (service names, healthcheck-gated startup ordering, the `CHROMA_HOST` client/server switch) is original to this phase.

## Known Limitations

1. **Task 24.3 was not executed under real Docker** — no Docker installation exists in this environment (see above). This is the phase's primary, disclosed limitation.
2. **The `chromadb` service's healthcheck command is unverified against the real `chromadb/chroma` image** — written against that image's documented HTTP API shape, but never actually run against a live container.
3. **No CI-equivalent build validation of the images themselves** — `docker build` was never run; only the underlying `pip install .` sequence and the Next.js standalone build were verified outside Docker.
4. `CREATE_TABLES_ON_STARTUP` is a deliberate substitute for a real migration tool (none is authorized for V1) — it can create tables but never alters or versions an existing schema; a genuine schema change in a future phase would need a real migration strategy.

## Scope

Exactly Tasks 24.1 and 24.2, fully implemented; Task 24.3 attempted to the maximum extent possible without Docker, with the gap explicitly disclosed rather than fabricated.

## Out of Scope (confirmed not implemented in this phase)

CI/CD (Phase 25) through Predictive Renewal Intelligence (Phase 29) and beyond. No Kubernetes/orchestration beyond Docker Compose. No production deployment.

## Dependencies

Phases 1-23 (all complete and approved). Directly containerizes the existing backend (Phases 5-23) and frontend (Phases 19-20) without modifying their tested behavior beyond the two additive, off-by-default hooks described above.

## Future Considerations

If Docker becomes available in a future environment/session, Task 24.3 should be revisited first, before Phase 25's CI/CD build-validation step is trusted at face value — a genuine `docker compose up` run would be the first real end-to-end confirmation of the container topology this phase designed.
