# InfraRenew AI — Deployment Documentation

_Phase 26, Task 26.3. Describes how to actually run this system, using only what has been built and verified through Phase 25. See `docs/production-architecture.md` (Task 26.2) for the reviewed architecture and its honestly-disclosed gaps this document does not repeat._

## Prerequisites

- Docker Engine + Docker Compose v2 (`docker compose`, not the standalone `docker-compose` v1 binary). The procedure below was executed end to end under real Docker in the Phase 24 and Phase 29 validations (Engine 29.5.2, Compose 5.5.1): all four services built, started and reached `healthy`. A first run also needs outbound internet once, because ChromaDB's local embedding model (`all-MiniLM-L6-v2`, ~79 MB) is downloaded at first use.
- No `OPENAI_API_KEY` is required to run the application — every phase since 17 has confirmed the deterministic fallback path produces a complete, evidence-based recommendation without one. Set one only if you want to test genuine live Crew/Agent LLM reasoning (never exercised in this project's own history).

## Quick Start

```bash
git clone <this repository>
cd infra-renew-ai
cp .env.example .env   # optional — every default already works with none of this set
docker compose up --build
```

This starts, in order (via `depends_on: condition: service_healthy`):

1. `postgres` (real PostgreSQL 16, a named volume for persistence).
2. `chromadb` (the real ChromaDB server, a named volume for persistence).
3. `backend` (FastAPI, `CREATE_TABLES_ON_STARTUP=true` — creates `assets`/`contracts`/`renewals` on first boot; safe/idempotent on every subsequent boot against the same volume).
4. `frontend` (Next.js, reaching `backend` via the compose network's service-name DNS — `BACKEND_URL=http://backend:8000`).

Once up:
- Frontend: `http://localhost:2000` (host port 2000 maps to the container's port 3000)
- Backend API docs: `http://localhost:8000/docs`
- Backend health: `http://localhost:8000/health`

## Seeding Data

Neither the frontend nor the backend ships with any data by default — `assets`/`contracts`/`renewals` genuinely start empty in a fresh Postgres volume. The repository's synthetic-data seed script (`backend/app/synthetic_data/seed.py`, Phase 3) can be run against the running `backend` container's database:

```bash
docker compose exec backend python -m app.synthetic_data.seed
```

The command above was run against the real containers in the Phase 29 validation (result: 40 assets, 37 contracts, 33 renewals).

The RAG knowledge base is **also empty on a fresh volume** and nothing ingests it automatically. Ingest `knowledge/` (mounted read-only into the backend container) once:

```bash
docker compose exec backend python -c "
from app.rag.chroma_client import get_chroma_client, get_knowledge_collection
from app.rag.ingestion import ingest_knowledge_directory
from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR
c = get_knowledge_collection(get_chroma_client())
print(ingest_knowledge_directory(c, DEFAULT_KNOWLEDGE_DIR), c.count())"
```

Ingestion is an idempotent upsert (38 chunks at the time of writing). Without it, investigations still complete but cite no policy sources.

## Configuration Reference

All variables are read from the environment at container start (never baked into an image) — see `.env.example` for the full list with safe, non-secret defaults:

| Variable | Consumed by | Default | Notes |
|---|---|---|---|
| `POSTGRES_USER`/`POSTGRES_PASSWORD`/`POSTGRES_DB` | `postgres`, `backend` | `infrarenew`/`infrarenew`/`infrarenew` | Change for anything beyond local/demo use — this default is intentionally a known, non-secret placeholder |
| `DATABASE_URL` | `backend` | built from the 3 vars above, pointing at the `postgres` service | `postgresql+psycopg://...` |
| `CHROMA_HOST`/`CHROMA_PORT` | `backend` | `chromadb`/`8000` (compose only) | Unset in local dev/tests — falls back to the embedded, file-based ChromaDB client (Phase 11/24) |
| `CREATE_TABLES_ON_STARTUP` | `backend` | `true` in compose, `false` everywhere else (including every test) | Idempotent; never destructive |
| `OPENAI_API_KEY` | `backend` | unset | Optional; the deterministic fallback path works correctly without it |
| `AUTH_TOKEN_VIEWER`/`AUTH_TOKEN_ENGINEER`/`AUTH_TOKEN_APPROVER` | `backend` (all 3); `frontend` (`AUTH_TOKEN_APPROVER` only) | unset | **Required for real use.** Per-role shared-secret bearer tokens (`backend/app/security/authorization.py`) — a caller must present the matching one as `Authorization: Bearer <token>` to authenticate as that role. Unset means no request can authenticate at all (fail-closed, never an insecure default) |
| `BACKEND_URL` | `frontend` | `http://backend:8000` (compose) / `http://127.0.0.1:8000` (local dev) | Server Actions only — never exposed to the browser |

## Known Deployment Limitations (Disclosed, Not Hidden)

1. **No per-user authentication.** Every write/action request now requires a real, verified bearer token (`AUTH_TOKEN_VIEWER`/`AUTH_TOKEN_ENGINEER`/`AUTH_TOKEN_APPROVER` — see the Configuration Reference above), but it is one shared secret per role, not per-user identity; the frontend sends its one configured approver token for every user (no login UI exists). Do not expose this deployment to untrusted users without first building real per-user authentication (RBAC/OIDC, V1.5) — see `docs/production-architecture.md`'s Authentication row.
2. **No rate limiting.** Any endpoint can be called as fast as the network allows.
3. **ChromaDB has no authentication of its own** in this compose configuration — anything that can reach its port can query the knowledge base.
4. **No TLS/HTTPS termination is configured anywhere in this compose file.** A real deployment needs a reverse proxy (e.g. nginx, Caddy, or a cloud load balancer) in front of both `frontend` and `backend` — out of scope for this phase, not built.
5. **No database backup/restore procedure exists.** The named Postgres volume persists data across container restarts but has no backup strategy.
6. **Investigation jobs and approval records are in-memory** and are lost whenever the backend restarts; only PostgreSQL rows and ChromaDB documents persist (a `docker compose down` without `-v` keeps both volumes; verified live in Phase 29).
7. **`/health` is liveness-only.** It returns 200 even when PostgreSQL or ChromaDB is down; with PostgreSQL down, data endpoints return 500, and with ChromaDB down an investigation ends `failed`. Both recover once the dependency returns.
8. **`chromadb/chroma:latest` is unpinned.** The image's data path changed from `/chroma/chroma` to `/data`; the compose volume now mounts `/data`. Pin the image for reproducible deployments.

## Rollback

`git revert` the relevant phase commit(s) and `docker compose up --build` again — no database migration exists to roll back (see the Database limitation in `docs/production-architecture.md`), so a schema-changing revert would require manual intervention. No such schema change has occurred since Phase 24's additive `CREATE_TABLES_ON_STARTUP` hook.
