# InfraRenew AI — Phases 27–29 Final Evaluation

## Executive Summary

Phases 27 (MCP Integration), 28 (Agent-to-Agent Integration) and 29 (Predictive Renewal Intelligence) were each implemented and tested in sequence. Two later rounds followed: a Phase 28 integration-hardening round, and a final validation and demonstration pass over the whole system (recorded as Part B of the Phase 29 documents). The master file defines Phase 29 as forecasting; it defines no separate closing phase, so the final pass followed the master's "Final Production Gate" list and the explicit request, with no feature work and no invented task numbers.

The final pass built and ran a fresh Docker stack (PostgreSQL, ChromaDB, backend, frontend) and exercised the end-to-end workflow, authorization, MCP, A2A, RAG, human approval, failure injection and persistence against it. It found and fixed **one defect**: ChromaDB data was lost whenever its container was recreated, because the volume was mounted at a path the current image does not use. Earlier in the hardening round, live failure injection also exposed and led to the fix of an **A2A retry-classification defect** (a refused connection was treated as non-retryable). Both fixes were re-validated live.

Final backend regression: **901 passed, 0 failed, 0 skipped, 0 xfailed.** Every claim below rests on a command actually run; items that could not be validated are listed under "Blocked Validation" and "Remaining Limitations" and are not claimed. No live LLM has ever run in this environment, and no real external MCP or FinOps provider exists.

## Final Architecture

```
Next.js (server-rendered, Server Actions)
  -> FastAPI (bearer auth: viewer / engineer / approver; security headers; request-id logs; OpenTelemetry)
     -> InfraRenewFlow (CrewAI Flow; deterministic fallback)
        -> Renewal Management Crew (11 agents)
           -> deterministic Tools
              -> PostgreSQL | ChromaDB (local all-MiniLM-L6-v2 embeddings)
              -> MCP client -> stdio -> read-only storage-platform MCP server
              -> A2A client -> FinOps Agent -> Cloud Optimization Agent
        -> evidence -> risk -> cost options -> recommendation (+ forecasts, communication draft)
  -> human approval required -> authorized approver -> approve / reject -> recorded outcome
```

External evidence (MCP, A2A) is additive only. It cannot change a cost figure, select an option, or bypass approval.

## Phase 27

- **Implementation:** one complete, representative external-system integration (storage platforms) — a real standalone MCP server (official `mcp` SDK, stdio, two read-only tools) consumed by a deterministic client (`app/mcp/client.py`) and wired into the Capacity Agent beside its unchanged `CapacityTool`. No InfraRenew capability is exposed outward as an MCP server.
- **MCP:** real JSON-RPC over stdio with real tool discovery and `readOnlyHint`/`destructiveHint` annotations.
- **Read-only enforcement:** three independent layers — a static allowlist, a write-verb denylist (13 verb families after the hardening pass), and a live check of the connected server's own `readOnlyHint`.
- **Security:** prompt-injection sentence planted as real external data and returned inertly; secrets redacted from logged and returned errors; retry only for transient transport failures; a malformed response shape that crashed the Tool was found and fixed to fail closed.
- **Tests:** 45 new tests; regression 800 passed at completion.
- **Validation:** a real `docker build`/`run` found and fixed a missing-file defect (the MCP server script was never copied into the image) and a follow-on setuptools discovery conflict; a real MCP call then succeeded in the container. Re-validated in the final pass (below).
- **Limitations:** no real external MCP provider or credentials; the live-LLM consumption path is structurally wired and never exercised. Commit `5a63224`.

## Phase 28

- **Implementation:** a genuine two-hop chain `InfraRenew Agent -> A2A -> FinOps Agent -> Cloud Optimization Agent`, two real standalone servers (official `a2a-sdk`, JSON-RPC over HTTP), wired into the Cost Optimization Agent through `FinOpsAdvisoryTool`. The master's scope conflict (real A2A vs. generic hardening) was surfaced to the user and resolved for the master's literal text.
- **A2A safety:** skill allowlist plus a financial/production-verb denylist, and a structural guarantee that the advisory never alters `total_cost` or selects an option.
- **Hardening round (commit `3e627e3`):** bounded, capped exponential backoff; response-size cap; structured audit metadata (server, skill, attempt, duration, error category) for both A2A and MCP; 15 integration-hardening tests.
- **Retries and resilience:** transport failures are retried three times and audited as `timeout_or_transport`; deterministic failures are not retried. **Defect found and fixed:** `a2a-sdk` wraps a refused connection as `A2AClientHTTPError(503)` with the transport error as `__cause__`, which the classifier ignored, so a refused connection failed after one attempt as `non_retryable`. `_is_retryable()` now checks `__cause__` for `httpx.TransportError`/`TimeoutError` and treats `A2AClientTimeoutError` as retryable. It deliberately does not use `httpx.HTTPError`, so a wrapped 401/403 (`HTTPStatusError`) stays non-retryable.
- **Authentication and authorization:** per-role bearer tokens (viewer, engineer, approver), fail-closed when unset; the legacy self-declared role header was removed (separate commit `0a2e5f3`).
- **Docker:** real two-hop call inside a built container; the new server scripts were added to the image after `pip install .` (Phase 27's lesson applied).
- **Tests:** 36 new tests at Phase 28 completion (836 passed); 898 after the hardening round and the fix.
- **Limitations:** no real external FinOps/cloud-optimization provider; live-LLM path never exercised. Commits `7c45e31` and `3e627e3`.

## Phase 29

**Part A — the master's Phase 29 (commit `1a24955`).** A deterministic forecasting engine for Capacity, Lifecycle, Renewal timing, Cost and Replacement risk; each forecast keeps historical fact, assumption, forecast and AI-generated recommendation as separate fields (`ai_generated_recommendation` is always `None` at the deterministic layer), and every result carries the "never guaranteed" disclaimer. No history is fabricated: with no capacity time-series in the schema, growth and escalation rates are explicit caller assumptions; the cost forecast reuses the existing cost engine. It adds an 11th Crew agent. 37 tests; 873 passed at that point.

**Part B — final validation and demonstration (this pass).** Results, all from a fresh Docker stack built from the working tree:

- **Docker:** Engine 29.5.2, Compose 5.5.1; backend, frontend, PostgreSQL and ChromaDB all healthy; service-to-service paths exercised (seed, ingest, rendered frontend data).
- **End-to-end workflow:** seed 40 assets / 37 contracts / 33 renewals; ingest 38 RAG chunks; investigations on an asset with a live contract (NetApp NAS, 13 days to expiry, 88 % utilization, real `renew_current` cost 19,758.96, draft-only vendor email, human approval required) and on one without a contract (evidence reported unavailable, nothing invented). Both ran on the deterministic fallback path.
- **Authorization:** no/malformed/invalid credential -> 401; viewer investigate and engineer approve -> 403; engineer investigate permitted; approver approve/reject -> 200; the legacy `X-User-Role` header -> 401; credentials neither echoed nor logged.
- **MCP:** real local server; both allowed tools work; unknown and mutating tools rejected before any subprocess; injection record returned as inert data; audit events emitted; a missing server degrades safely.
- **A2A:** normal advisory; refused connection -> 3 attempts `timeout_or_transport`; real HTTP 401 and 403 -> 1 attempt `non_retryable`; a never-answering server -> 3 attempts `timeout_or_transport`; disallowed skill rejected before any HTTP. This is the live confirmation of the Phase 28 fix.
- **RAG:** ChromaDB server, local `all-MiniLM-L6-v2` embeddings (not OpenAI); retrieval and policy citations verified; the model is downloaded (~79 MB) from the internet at first use.
- **Human approval:** approve and reject recorded with `real_transaction_executed: false`; duplicates 409; unknown id 404; MCP/A2A failure never removed the approval requirement.
- **Failure handling:** A2A servers killed, MCP server removed, ChromaDB stopped, PostgreSQL stopped, invalid credentials — no unsafe action; database counts stayed 40/37/33 throughout; recovery verified. Observed behavior: A2A/MCP loss degrades to "advisory unavailable"; a ChromaDB outage fails the investigation closed; with PostgreSQL down `/health` still returns 200 (a documented liveness-only check) and data endpoints return 500.
- **Persistence:** PostgreSQL survived every restart and a full `down`/`up`. ChromaDB survived a stop/start but **not** a container recreation — fixed (below).
- **Frontend:** `npm run lint`, `npx tsc --noEmit`, `npm run build` all exit 0; rendered pages from the running container show live backend data. No browser automation was performed.
- **Backend:** 901 passed; marker groups `mcp` 113, `a2a` 70, `security` 84, `e2e` 3 all passed.
- **Defect fixed:** the `chromadb/chroma` image (v1.4.4) persists to `/data`; `docker-compose.yml` mounted the volume at `/chroma/chroma`. Fix: `chroma_data:/data`. Verified live (38 chunks -> recreate -> 38); guarded by `tests/test_docker_compose_config.py` (3 tests), which fails against the pre-fix file. Phase 24's persistence check had used `docker compose restart`, which does not exercise this.

## Regression Results

| Milestone | Passed | Failed | Skipped | xfailed |
|---|---|---|---|---|
| Baseline before Phase 27 | 755 | 0 | 0 | 0 |
| Phase 27 complete | 800 | 0 | 0 | 0 |
| Phase 28 complete | 836 | 0 | 0 | 0 |
| Phase 29 Part A complete | 873 | 0 | 0 | 0 |
| Phase 28 hardening round, first run | 895 | 0 | 0 | 0 |
| After the A2A classification fix (+3 tests) | 898 | 0 | 0 | 0 |
| **Final, after the compose fix (+3 tests)** | **901** | **0** | **0** | **0** |

The 873 -> 895 step spans the bearer-authentication commits and the integration-hardening tests; it is reported as recorded, not re-attributed test by test. The final +3 are exactly `test_docker_compose_config.py`. `pip check`: clean.

## Security Results

- Backend and frontend security headers present (nosniff, frame DENY, no-referrer, permissions-policy).
- Secret scanner: 0 findings across all tracked files with the scanner unchanged; direct scans of every changed or new file show only the two pre-existing, allowlisted `POSTGRES_PASSWORD` placeholder defaults in `docker-compose.yml`.
- The three real run tokens appear nowhere in the working tree, any image environment or history, or any container log; an invalid credential is not echoed or logged; the frontend holds only the approver token and leaks neither the backend URL nor any token into its HTML.
- MCP read-only enforcement, A2A skill/verb denylist, and prompt-injection inertness verified (live for MCP; local for the full two-hop chain).
- Earlier defects recorded in Phases 27–28: an MCP malformed-response crash, missing denylist verbs, a secret-scanner allowlist gap, and the A2A classification defect — all fixed.

## Runtime Results

Real Docker, real containers, real services. The runtime findings that mattered were all found by running the system rather than by inspection: a Dockerfile COPY gap (Phase 27), a Dockerfile COPY-ordering gap and an async/sync event-loop conflict (Phase 28), the SDK-wrapped transport error (Phase 28 hardening), and the ChromaDB volume path (this pass).

## Live Validation

Validated against the running Docker stack: service health and connectivity; seed and RAG ingestion; the end-to-end workflow; authentication and authorization (including legacy-header rejection); the human-approval boundary; the local MCP server (allowed, rejected, injection, audit, unavailable); the A2A chain (success, transport retry, real 401/403, timeout, disallowed skill); failure injection for A2A, MCP, ChromaDB and PostgreSQL; PostgreSQL and ChromaDB persistence; security headers; token and credential leakage checks; rendered frontend pages.

## Local Validation

Validated by tests or local execution only: the full pytest suite (901); malformed and oversized MCP/A2A responses; RAG malformed and unsupported content handling; the deterministic evaluation framework; the two-hop prompt-injection test; frontend lint, TypeScript and production build; the secret scanner over tracked files.

## Blocked Validation

- **Live LLM / real `crew.kickoff()`:** no `OPENAI_API_KEY`. Every investigation reports `crew_kicked_off: false`, `crew_error: "OPENAI_API_KEY is required"`, `crew_failure_category: application_error` (a local configuration problem, distinct from external quota/API failures) and completes on the deterministic fallback. The 57 `live_llm`-marked tests pass through that fallback, not a real model.
- **Real external MCP providers** (ServiceNow/CMDB, AWS, Azure, VMware, backup platforms): no credentials or endpoints. **Real external FinOps/cloud-optimization provider:** none.
- **GitHub Actions:** `.github/workflows/ci.yml` exists but no git remote is configured, so it has never run.
- **Browser automation:** no Playwright exists; the frontend approve/reject Server Action was not exercised through a browser (the backend endpoint it calls is live validated).
- **Clean `--no-cache` rebuild:** not performed; the host disk had ~3.4 GB free (it filled to 140 MB earlier in the project and corrupted Docker's content store). This is an environment constraint, not an application defect.

## Remaining Limitations

1. No live LLM execution has ever succeeded; agent reasoning over evidence is wired but untested.
2. No real external MCP or FinOps provider; only the project's local servers. Seeded assets carry `SYN-*` serials while the local MCP dataset uses `SN-STORAGE-*`, so seeded assets correctly receive no MCP evidence.
3. No GitHub remote, so no CI execution.
4. Shared role-level bearer secrets, not per-user OIDC/RBAC; the approver `actor` is a client-supplied string, not a verified identity.
5. Investigation jobs and approval records are in-memory: lost on backend restart (verified), so there is no durable approval audit trail.
6. A ChromaDB outage fails an investigation closed rather than degrading.
7. With PostgreSQL down, `/health` stays 200 (liveness-only by design) and data endpoints return a bare 500.
8. `chromadb/chroma:latest` is unpinned; image drift caused the persistence defect and can recur.
9. First use of the embedding model needs outbound internet.
10. No TLS, no rate limiting, no ChromaDB authentication, no database backup/restore, no migration tool, no Content-Security-Policy (Phase 26's disclosed gaps, unchanged).
11. No historical capacity time-series table (Phase 9 gap); capacity and cost forecasts use explicit assumptions and report `evidence_available: false` without them.
12. A missing MCP server script is classified `tool_error` (one attempt) rather than `timeout_or_transport`; left unchanged as a deterministic failure.

## Final Definition of Done

- Master file unchanged; no task numbers invented for Phase 29 Part B. **Met.**
- Fresh Docker stack built, run, healthy; end-to-end workflow, authorization, MCP, A2A, RAG, approval, failure injection and persistence exercised with recorded outputs. **Met (live), except items under Blocked Validation.**
- Defects found were fixed and re-validated: A2A retry classification (live), ChromaDB volume mount (live, with a regression guard). **Met.**
- Frontend lint, TypeScript and production build clean. **Met.**
- Full backend regression: 901 passed, 0 failed, 0 skipped, 0 xfailed. **Met.**
- Secret scan clean; no token leakage. **Met.**
- Three Phase 29 documents and this evaluation updated with measured evidence. **Met.**
- Live-LLM validation, real external MCP/FinOps validation, GitHub Actions execution, browser automation: **not met, not claimed.**
