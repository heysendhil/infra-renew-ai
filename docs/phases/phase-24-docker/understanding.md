# Phase 24 — Docker

_Status: **COMPLETE — Docker was installed (Colima + a real Docker Engine, no Homebrew/sudo available, so installed via direct user-space binaries instead) and Task 24.3's exact instruction, `docker compose up`, was genuinely run. All 4 services (postgres, chromadb, backend, frontend) reached `healthy` simultaneously, and a real, complete investigation lifecycle (seed data → RAG ingestion against a real remote ChromaDB → investigate → genuine Crew/LLM failure → deterministic fallback recommendation → human approval) was exercised end to end through the real container network. Four real, previously-undiscovered bugs were found and fixed in the process — see "Task 24.3 — Live Validation Results" below.**_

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

## Task 24.3 — Live Validation Results

**Docker was not installed in this environment when Phase 24 was first implemented, and remained uninstalled through the initial Phase 21-26 sequence.** In a later, dedicated validation pass, Docker was genuinely installed and `docker compose up` was genuinely run. No Homebrew and no passwordless `sudo` were available, so Docker could not be installed via the usual `brew install --cask docker` path; instead, [Colima](https://github.com/abiosoft/colima) (a lightweight, user-space Docker runtime using macOS's native Virtualization framework, no kernel extension or root helper required) plus the Docker CLI and Compose plugin were installed as direct, user-writable binaries from their official GitHub/download.docker.com release artifacts — no package manager, no root privileges. Colima was started with a modest resource allocation (2 CPU, 2GB RAM, a 20GB VM disk) given constrained host disk space (~6GB free at the start of this validation).

**`docker compose up` was run for real, and all 4 services reached `healthy` simultaneously** — a first for this project. Getting there required finding and fixing **four real, previously-undiscovered bugs**, none of which any amount of outside-Docker reproduction (the method used in the original Phase 24 implementation) could have surfaced, since each is specific to real container behavior:

1. **The `chromadb` healthcheck used a `python` command that does not exist in the `chromadb/chroma` image.** `docker exec ... which python3 curl wget` found none of the three — only `bash`/`sh` (symlinked to `dash`) and the `chroma` binary itself. The container ran correctly (confirmed via its own startup logs and a real response from `/api/v2/heartbeat`) but was permanently marked `unhealthy`, which blocked `backend`'s `depends_on: condition: service_healthy` gate. **Fixed**: the healthcheck now uses bash's built-in `/dev/tcp` pseudo-device (no external binary needed) — but since Docker's `CMD-SHELL` runs via `/bin/sh` (which this image symlinks to `dash`, and `dash` has no `/dev/tcp` support), the fix explicitly invokes `["CMD", "bash", "-c", ...]` rather than relying on the default shell.
2. **The frontend's Next.js standalone server bound to the wrong address.** Docker automatically sets the `HOSTNAME` environment variable inside every container to the container's own short ID; `.next/standalone/server.js` reads `process.env.HOSTNAME` as its literal bind address when set. The server was silently listening only on its own container-ID hostname's resolved bridge IP (e.g. `172.18.0.5:3000`), never on `0.0.0.0` or `127.0.0.1` — host access still worked (Docker's port-publishing forwards to the bridge IP, which the server *was* listening on), but the container's own `HEALTHCHECK` (run via `docker exec`, testing `127.0.0.1:3000`) failed with `ECONNREFUSED` every single time. **Fixed**: `docker-compose.yml`'s `frontend` service now explicitly sets `HOSTNAME: "0.0.0.0"`, overriding Docker's automatic value.
3. **`OPENAI_API_KEY: ${OPENAI_API_KEY:-}` always set the variable — to an empty string when unset in the invoking shell — which is not the same as leaving it unset.** Confirmed live and reproduced locally: an empty-but-present `OPENAI_API_KEY=""` makes `crewai`'s `create_llm()` eagerly attempt (and fail) to construct a real `OpenAI` client **during Agent construction** (`build_asset_inventory_agent(...)` → `Agent(...)` → `post_init_setup()`), raising an uncaught `ImportError` that crashed the entire Flow (`"result": null`) before it ever reached the established, tested "Crew/LLM failure → caught → deterministic fallback" path (Phase 17). A genuinely *unset* `OPENAI_API_KEY` defers this construction, and the existing, tested fallback behavior holds exactly as documented since Phase 17. **Fixed**: `docker-compose.yml` now uses the bare `OPENAI_API_KEY:` form (no value), which Compose resolves by passing the value through from the shell `docker compose` itself runs in, and — confirmed live — omits the variable from the container entirely when that shell doesn't have it set, rather than setting it empty.
4. **The `knowledge/` directory was never available inside the backend container at all.** The backend Dockerfile's build context is `./backend`, which cannot reach the repo-root `knowledge/` directory (outside its context) — so the RAG knowledge base had no documents to ingest in any real containerized deployment, with no error raised anywhere. **Fixed**: `docker-compose.yml` now mounts `./knowledge:/knowledge:ro` into the backend service — chosen because `app/rag/document_loader.py`'s `DEFAULT_KNOWLEDGE_DIR` (derived from `__file__`'s location) resolves to exactly `/knowledge` inside this image's real filesystem layout, confirmed live via `docker exec ... python -c "from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR; print(DEFAULT_KNOWLEDGE_DIR)"` → `/knowledge` — requiring no code change at all.

**After all four fixes, the complete application was genuinely validated end to end**, through the real container network, with real container-to-container DNS resolution (`backend` reaching `postgres`/`chromadb` by service name, `frontend` reaching `backend` by service name):

- Real synthetic data seeded inside the running `backend` container (`docker exec ... python -m app.synthetic_data.seed` — the exact command `docs/deployment.md` documents) → 40 real assets, 37 contracts, 33 renewals.
- Real RAG ingestion against the real, separate `chromadb` container, reached via `app/rag/chroma_client.py`'s `CHROMA_HOST`-gated `HttpClient` path — **the first time this exact code path has ever succeeded against a live remote Chroma server** (previously only tested via a genuine connection-refused failure) — 38 real documents ingested and embedded via the real ONNX embedding model.
- A real investigation (`POST /renewals/investigate`) that genuinely attempted `crew.kickoff()`, genuinely hit the real, established `ValueError("OPENAI_API_KEY is required")`, correctly classified `application_error` (Phase 22), and produced a complete, evidence-based deterministic-fallback recommendation — including real `safety_notices` (Phase 23.2/23.3) sourced from the real remote ChromaDB's genuinely conflicting policy documents.
- A real human approval (`POST /recommendations/{id}/approve`) recorded against that real recommendation, `real_transaction_executed: false`.
- The real authorization boundary (Phase 23.4), re-verified against the fully containerized stack: no role header → `401`; `viewer` role → `403`.
- Real security headers (Phase 26) present on both the backend and frontend's real responses.
- Real volume persistence: `postgres_data` and `chroma_data` were confirmed to genuinely survive a full container restart (`docker compose restart postgres chromadb backend`) — 40 assets and 38 ChromaDB documents both still present afterward.

This is now a **live-validated**, not merely "believed correct," claim. See `test.md` for the exact commands and their real output. The local (outside-Docker) verification method from the original Phase 24 implementation remains documented below for historical accuracy, since it is what was actually done at that time — but it has now been superseded by this genuine, real `docker compose up` run.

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
- `docker-compose.yml` — updated during the live validation pass with the 4 real fixes described above (`chromadb` healthcheck, `frontend`'s `HOSTNAME`, `backend`'s `OPENAI_API_KEY` handling, `backend`'s `./knowledge:/knowledge:ro` volume mount).

No database schema change beyond the additive startup table-creation call. No new FastAPI routes.

## Consistency With Existing Architecture Documentation

`docs/architecture.md`/`docs/data-architecture.md` describe PostgreSQL and ChromaDB as the system's real persistence layers but did not previously specify a container topology — this phase's compose design (service names, healthcheck-gated startup ordering, the `CHROMA_HOST` client/server switch) is original to this phase.

## Known Limitations

1. **Docker was installed via direct user-space binaries (Colima + standalone Docker/Compose binaries), not via Homebrew or Docker Desktop** — no Homebrew and no passwordless `sudo` were available in the validation environment. This works correctly (confirmed live) but is a non-standard install path; a different machine with Homebrew/Docker Desktop available should use the conventional install instead.
2. **The live validation ran with constrained host disk space** (~6GB free at the start) — Colima was configured with a modest 20GB VM disk and 2GB RAM, and disk usage was monitored throughout (peaking around 97-98% host disk utilization at one point, during the frontend image build, before `pip`/`npm` caches were purged to reclaim space). A machine with more free disk would have more headroom; this is noted as a real constraint encountered, not a design flaw in the compose file itself.
3. `CREATE_TABLES_ON_STARTUP` is a deliberate substitute for a real migration tool (none is authorized for V1) — it can create tables but never alters or versions an existing schema; a genuine schema change in a future phase would need a real migration strategy. (Confirmed live: it is idempotent across a container restart — no duplicate-table errors, no data loss.)
4. **No CI-equivalent automated test suite covers the 4 real bugs found in this validation** — they were found and fixed through manual, live investigation (`docker exec`, reading real container logs, reproducing locally), not by a new automated Docker-specific test file (writing genuine Docker-integration tests that run `docker compose up` themselves is a larger undertaking than this validation pass covered, and is not authorized/available in every environment this project might run in). A future phase could consider adding such tests if Docker becomes a guaranteed-available tool in this project's standard CI environment.

## Scope

Exactly Tasks 24.1 and 24.2, fully implemented; Task 24.3 attempted to the maximum extent possible without Docker, with the gap explicitly disclosed rather than fabricated.

## Out of Scope (confirmed not implemented in this phase)

CI/CD (Phase 25) through Predictive Renewal Intelligence (Phase 29) and beyond. No Kubernetes/orchestration beyond Docker Compose. No production deployment.

## Dependencies

Phases 1-23 (all complete and approved). Directly containerizes the existing backend (Phases 5-23) and frontend (Phases 19-20) without modifying their tested behavior beyond the two additive, off-by-default hooks described above.

## Future Considerations

If Docker becomes available in a future environment/session, Task 24.3 should be revisited first, before Phase 25's CI/CD build-validation step is trusted at face value — a genuine `docker compose up` run would be the first real end-to-end confirmation of the container topology this phase designed. (Since resolved twice: the original live validation, and the reproducibility check below.)

## Validation Pass — 2026-09-20 (Reproducibility Check)

**Implementation status**: unchanged, confirmed complete. **Validation status**: the complete lifecycle was reproduced from a genuinely clean state (fresh worktree at the exact committed commit, fresh build, fresh volumes) — build, all 4 services healthy, seed, RAG ingestion, a real investigation through the genuine LLM-unavailable/deterministic-fallback path, approval, authorization 401/403, security headers, and persistence across a real restart all re-confirmed. **Environment limitations found and disclosed**: Colima only mounts `$HOME` by default — a worktree under `/tmp` produces a silently-empty `knowledge/` bind mount; this is a validation-method artifact, not an application defect, and does not occur when working from the real project directory (always under `$HOME`). **Known gaps**: none newly found in the application/compose configuration itself. See `test.md`'s "Reproducibility Check" section for full command-level evidence.
