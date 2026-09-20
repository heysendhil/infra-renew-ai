# Phase 28 — Final Validation Evaluation

Scope: the Phase 28 (A2A) integration-boundary hardening round — the changes to `backend/app/a2a/client.py`, `backend/app/mcp/client.py` and `backend/tests/test_integration_hardening.py` — and the live Docker validation of the full stack. This document supplements `PHASE_27_TO_29_FINAL_EVALUATION.md`; it does not replace it. The corrected A2A classification was subsequently re-observed live in a rebuilt Docker stack during the Phase 29 final validation (see below).

## Summary

| Item | Result |
| --- | --- |
| Full backend regression (first run, before the A2A classification fix) | **895 passed, 0 failed**, exit code 0, 211 s |
| A2A-marked tests after the fix (`pytest -m a2a`) | **70 passed** |
| Full backend regression (final, after the fix) | **898 passed, 0 failed**, 240 s (895 + 3 new regression tests) |
| Live Docker stack | backend, frontend, postgres, chromadb all healthy |
| A2A failure classification | Defect found and fixed — see below |

## Live Docker validation

Stack: `docker compose` project `hardening`, built from the working tree, with throwaway tokens supplied only through the process environment.

- **Service health:** backend healthy, frontend healthy, postgres healthy, chromadb healthy. `/health` returned `{"status":"healthy"}`; the frontend returned HTTP 200.
- **Authentication and authorization:**
  - missing token → 401
  - malformed token (`Authorization: Basic …`) → 401
  - invalid token → 401
  - viewer starting an investigation → 403
  - engineer approving a recommendation → 403
  - engineer starting an investigation → allowed (reached the handler; an all-zero asset id returned 404 "Asset not found")
- **Security headers present:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy: geolocation=(), microphone=(), camera=()`.
- **Investigation (seeded asset, 40 assets seeded):** status `completed`; `human_approval_required = True`; MCP external-evidence field present; A2A FinOps advisory present (`finops_advisory_available = True`); predictive-intelligence output present.
- **Failure isolation:** the A2A server processes were killed inside the backend container. A subsequent investigation still completed with `finops_advisory_available = False`, `human_approval_required = True`, and all four deterministic cost options intact. PostgreSQL counts were unchanged at **40 assets / 37 contracts / 33 renewals** before and after, and `/health` remained HTTP 200.
  - The first kill attempt was a no-op (`pkill` does not exist in the slim image) and proved nothing; it was repeated with a Python `/proc` scan and SIGKILL. Only the second run is counted.
- **Secret validation:** none of the three test tokens appeared in the backend logs, the frontend logs, any image's environment, or `docker history` of the backend image.
- **Teardown:** the stack was torn down (`docker compose down -v`); no containers remain running (`docker ps` empty).

## Environment constraint (not an application defect)

The host disk filled during this round (140 MB free), which corrupted Docker's containerd content store and made an earlier build and tool output fail. It was recovered by deleting only this session's own scratch logs, pruning dangling images, build cache and stopped intermediate containers, and restarting Colima. The host now has roughly **3.4 GB free (85 % used)**. This is a host-capacity constraint on the development machine and is unrelated to the application code.

## A2A failure classification

**Observed:** during live failure injection, a connection-refused call to the FinOps A2A server was logged as `category=non_retryable`, after a single attempt (7 ms), instead of `category=timeout_or_transport` after `A2A_MAX_ATTEMPTS` (3) retried attempts.

**Root cause:** the `a2a-sdk` does not let the underlying `httpx.ConnectError` escape. It wraps it as `A2AClientHTTPError(503, "Network communication error fetching agent card …")` and sets the original error as `__cause__` (`a2a/client/card_resolver.py`). `_is_retryable()` in `app/a2a/client.py` inspected only the exception itself and its `.exceptions` sub-exceptions, never `__cause__`, so the wrapper — which is not an `httpx.HTTPError` — was classified as non-retryable.

**Intentional or not:** not intentional. The module's own retry policy (mirroring Phase 27's MCP client, whose `_error_category` maps transport failures to `timeout_or_transport`) says a connection/timeout failure is transient and retried up to three times, while an HTTP-level auth or authorization rejection fails closed after one attempt. A refused connection belongs to the former. The pre-existing tests missed this because they injected a bare `httpx`/`OSError`-style exception at the innermost call and never exercised the SDK's real wrapping.

**Fix (`app/a2a/client.py`):** `_is_retryable()` now also treats an exception as retryable when its `__cause__` is an `httpx.TransportError` or `TimeoutError`, and `A2AClientTimeoutError` is added to the retryable types. The cause check deliberately uses `TransportError`, not `HTTPError`: a real 401/403 is raised as `A2AClientHTTPError(status) from httpx.HTTPStatusError`, and `HTTPStatusError` is an `HTTPError` but not a `TransportError`, so authentication and authorization rejections remain non-retryable and fail closed after one attempt.

**Regression tests added (`tests/test_integration_hardening.py`):**
1. `test_a2a_connection_refused_is_a_retried_transport_failure` — real SDK against a genuinely refused port: exactly `A2A_MAX_ATTEMPTS` attempts, every audit event `category=timeout_or_transport`, none `non_retryable`, final status `error`, result fails closed with `evidence_available = False`.
2. `test_a2a_sdk_wrapped_http_status_rejection_is_not_retried` — `A2AClientHTTPError(403)` raised from an `httpx.HTTPStatusError`: exactly one attempt.
3. `test_a2a_sdk_timeout_error_is_retried` — `A2AClientTimeoutError`: `A2A_MAX_ATTEMPTS` attempts.

The existing `test_a2a_http_auth_rejection_is_not_retried` is unchanged and still passes.

**Status:** LOCALLY VALIDATED (pytest, real SDK against a real refused port) **and LIVE VALIDATED** in the Phase 29 Docker run, inside a freshly built backend container: a refused connection produced 3 audit events, all `category=timeout_or_transport`; a real local HTTP server answering 403 and another answering 401 each produced exactly 1 event, `category=non_retryable`; a server that accepts but never answers (1 s timeout) produced 3 `timeout_or_transport` events. See `docs/phases/phase-29-predictive-renewal-intelligence/test.md`.

## Not validated

- No live LLM execution (no `OPENAI_API_KEY` exists in this environment); the agents' live `crew.kickoff()` use of the MCP and A2A tools remains structurally wired but untested.
- No real external MCP server or real FinOps/cloud-provider A2A endpoint exists; the MCP and A2A servers validated here are the project's own local ones.
