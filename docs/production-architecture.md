# InfraRenew AI — Production Architecture

_Phase 26, Task 26.2. Status: reflects the real, implemented state of the system as of Phase 26 (commit history: Phases 0-25), not a forward-looking plan. Every claim below is backed by code, a test, or a documented, disclosed limitation — never an assumption. This document does not claim the system is production-ready merely because its test suite passes; see "Production Readiness — Evidence, Not Assumption" at the end._

## Topology

```
Browser
  │
  ▼
Next.js (frontend container, port 3000)
  │  Server Actions call FastAPI server-to-server —
  │  the browser never talks to FastAPI directly (no CORS needed)
  ▼
FastAPI (backend container, port 8000)
  │
  ├──▶ PostgreSQL (postgres container, port 5432) — Asset/Contract/Renewal
  │
  ├──▶ ChromaDB (chromadb container, port 8001→8000) — knowledge base,
  │     real chromadb.HttpClient when CHROMA_HOST is set (Phase 24)
  │
  └──▶ CrewAI Flow → Crew → 10 Agents → deterministic Tools
        → OpenAI API (only if OPENAI_API_KEY is set — none is
          configured anywhere in this repository; the deterministic
          fallback path runs correctly without it, see Phase 17)
```

Defined concretely in `docker-compose.yml` (Phase 24, Task 24.2) and the two Dockerfiles (`backend/Dockerfile`, `frontend/Dockerfile`). **Never actually run under real Docker in this environment** (no Docker installation exists here — see `docs/phases/phase-24-docker/understanding.md`); its real logic was instead verified by reproducing each Dockerfile's install/build/serve sequence outside a container.

## Task 26.1 Review — 12 Named Areas, With Evidence

| Area | Finding | Evidence |
|---|---|---|
| **Configuration** | Environment-variable-driven throughout (`app/config.py`'s `Settings`, `DATABASE_URL`, `CHROMA_HOST`/`CHROMA_PORT`, `OPENAI_API_KEY`, `CREATE_TABLES_ON_STARTUP`). No config is hard-coded per-environment. | `app/config.py`; `docker-compose.yml`'s `environment:` blocks |
| **Secrets** | Never committed. `.gitignore` excludes `.env`/`.env.*` (allowing only `.env.example`, which contains no real value). A real, automated, repository-wide scanner (Phase 23.5) verifies this on every phase since Phase 23. | `.gitignore`; `backend/app/security/secret_scanner.py`; re-run clean before every commit since Phase 23 |
| **Logging** | Structured JSON logs with automatic secret redaction (value-shaped, not keyword-only — a real bug was found and fixed in this exact distinction, Phase 21). Every request gets one log line with `request_id`/duration/status. | `backend/app/observability/logging_config.py`, `middleware.py`; `test_observability.py` |
| **Error handling** | Unhandled exceptions are logged (with `request_id`, duration, error message) and traced (a real OTel span records the exception) before FastAPI's default safe 500 response — no stack trace or internal detail leaks to the client (`debug` is never set to `True` anywhere). | `backend/app/observability/middleware.py`; `app/main.py` (no `debug=True`) |
| **Authentication** | **Updated by a dedicated production-hardening remediation pass.** Every write/action endpoint now requires a real, verified `Authorization: Bearer <token>` credential, checked against per-role shared secrets (`AUTH_TOKEN_VIEWER`/`AUTH_TOKEN_ENGINEER`/`AUTH_TOKEN_APPROVER`, environment-only, `secrets.compare_digest`-verified). This replaced the earlier, genuinely unverified `X-User-Role` self-declared header. **Remaining, disclosed gap**: this is one shared secret per role, not per-user identity/session management — full RBAC/OIDC remains a V1.5 technology (`CLAUDE.md`), correctly not built here. The frontend sends its one configured approver token for every user (still no login UI — `frontend/lib/actions.ts`). | `backend/app/security/authorization.py`'s own docstring; `backend/tests/test_authorization.py` |
| **Authorization** | Real, tested, minimal role-based authorization gates the two highest-consequence endpoints (`POST /renewals/investigate`, `POST /recommendations/{id}/approve\|reject`). 14 dedicated boundary tests, plus a live, non-`TestClient` server verification. | `backend/app/security/authorization.py`; `backend/tests/test_authorization.py` |
| **Database** | Real PostgreSQL via SQLAlchemy (`pool_pre_ping=True`), `DATABASE_URL`-driven. **Genuine gap**: no migration tool is authorized for V1 (no Alembic) — `CREATE_TABLES_ON_STARTUP` (Phase 24) can create tables but never alters or versions an existing schema; a real schema change would need a real migration strategy in a future phase. | `backend/app/db/session.py`; `app/main.py` |
| **RAG** | Real ChromaDB, either embedded (`PersistentClient`, local dev/test — unchanged since Phase 11) or a real remote server (`HttpClient`, Docker Compose — Phase 24). **Genuine gap**: the ChromaDB HTTP server, as configured in `docker-compose.yml`, has no authentication of its own — anyone who can reach the `chromadb` container's port can query it. Acceptable for V1's simulated-data-only scope; would need addressing before any real production data. | `backend/app/rag/chroma_client.py`; `docker-compose.yml` |
| **LLM provider** | OpenAI via CrewAI. No API key is configured anywhere in this repository or this session's environment — every phase since 17 has genuinely, honestly observed and documented this, never fabricated a successful call. Failures are classified (`application_error`/`external_quota_error`/`external_api_error`, Phase 22) against the real `openai` exception hierarchy. | `backend/app/observability/failure_classification.py`; every phase's docs since 17 |
| **Rate limits** | **Genuine gap, disclosed, not fabricated.** No rate limiting exists anywhere in this backend. No rate-limiting library (e.g. `slowapi`) is an authorized V1 technology, and introducing one now would be inventing unauthorized tech rather than reviewing what exists. Documented here as a real limitation for a future phase, not silently left unmentioned. | Confirmed by direct code search: no rate-limiting middleware/library anywhere in `app/` |
| **API validation** | Strong. Every request body/query param is a Pydantic model; extensively tested for 422 on malformed input across nearly every API test file since Phase 4. | e.g. `backend/tests/test_api_evaluation_scenarios.py`'s "Validation" section |
| **CORS** | **Deliberately not configured — a reasoned decision, not an oversight.** The browser never talks to FastAPI directly; every mutation and every page-data fetch goes through a Next.js Server Action or Server Component running server-side (confirmed: no `"use client"` component anywhere calls `BACKEND_URL` directly — only `lib/actions.ts`/`lib/api.ts`, both server-only). Adding a permissive CORS policy would only widen the attack surface for no functional benefit under this architecture. | `frontend/lib/actions.ts`/`lib/api.ts` docstrings; direct code search confirming no client-side fetch to `BACKEND_URL` |
| **Security headers** | Implemented this phase, both sides. Backend: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` on every response (`SecurityHeadersMiddleware`), verified on a `200`, a `404`, and a `422`. Frontend: the same 4 headers via `next.config.ts`'s `headers()`, verified on a real built-and-served standalone response. **Deliberately no Content-Security-Policy on either side** — FastAPI's `/docs` (Swagger UI) loads CDN assets and would break under a naive CSP, and correctly tuning one needs live, in-browser verification this environment cannot perform (no browser automation is authorized for V1). | `backend/app/security/security_headers.py`; `backend/tests/test_security_headers.py`; `frontend/next.config.ts` |

## Production Readiness — Evidence, Not Assumption

This system is **not** claimed production-ready because its test suite passes. It is specifically **not** ready for real production data or real production credentials because:

1. No per-user authentication/session management exists — authentication is a real, verified, shared secret per role (bearer token), not a per-user identity (a dedicated production-hardening pass replaced the earlier, genuinely unverified self-declared role header with this — see the Authentication row above).
2. No rate limiting exists.
3. The ChromaDB server (if deployed via Compose) has no authentication of its own.
4. No live LLM has ever been successfully exercised in this environment — every "AI-generated" result in every test and every manual verification since Phase 17 is honestly the deterministic fallback path, not a genuine multi-agent LLM reasoning result.
5. `docker compose up` has never actually been run (no Docker installed here) — the container topology is believed correct based on strong indirect evidence (see `docs/phases/phase-24-docker/`), not confirmed by an actual run.
6. This workflow's CI file has never run under real GitHub Actions (no remote configured) — see `docs/phases/phase-25-ci-cd/`.

It **is** ready, with evidence, for exactly what `CLAUDE.md` scopes V1 to: a simulated-data, human-approved, no-real-credentials demonstration of the full Next.js → FastAPI → Flow → Crew → Agents → Tools → PostgreSQL/ChromaDB → Recommendation → Human Approval pipeline, with real observability, real deterministic evaluation, real security-boundary tests, and a real (if unexecuted) containerization/CI design.

See `docs/deployment.md` (Task 26.3) for what an operator would actually need to do to run this, and its own explicitly listed prerequisites/limitations.
