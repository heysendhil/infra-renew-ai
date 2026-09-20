# Phase 21 — Observability

_Status: **COMPLETE (fully, genuinely live-tested — both structured logging and OpenTelemetry tracing capture real, not fabricated, telemetry, including a real LLM-call failure)**_

## Testing Objective

Verify structured logging emits all 7 named fields correctly and never leaks a real secret while never over-redacting a harmless diagnostic message; verify OpenTelemetry spans genuinely wrap real work (HTTP requests, Flow steps, the real Crew/LLM-call attempt, deterministic Tool calls) with correct OK/ERROR status; verify the full application remains stable with both enabled. **Fully achieved.**

## Test Strategy

Automated pytest, real components throughout: real JSON parsing of real log output (via a `configure_logging(stream=io.StringIO())` override), a real `opentelemetry.sdk.trace.TracerProvider` with a real `InMemorySpanExporter` (spans genuinely created and genuinely inspected, never mocked), and a real `fastapi.testclient.TestClient` for the middleware tests.

## Test Results

```
backend/.venv/bin/python -m pytest tests/test_observability.py tests/test_observability_middleware.py \
  tests/test_flow_observability.py -q
26 passed in 6.36s
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
687 passed, 2869 warnings in 67.93s
```
661 pre-existing (Phases 1-20) + 26 new — nothing broken.

## Test Coverage

**Task 21.1 — redaction (6 tests):** masks a field keyed by a secret-shaped name (`api_key`, `password`); masks a real OpenAI-style key value (`sk-proj-...`, including the hyphenated `-proj-` form - a real bug this phase found and fixed, see below); masks a `Bearer` token value; masks a `key=value` assignment; **never masks a diagnostic message that only names a key** (`"OPENAI_API_KEY is required"` - the other real bug this phase found and fixed); never masks an ordinary short string.

**Task 21.1 — structured JSON logging (5 tests):** one JSON line per event with all 7 named fields always present; omitted fields render as `null`, never missing; redaction is applied before emission; `logged_step()` records `completed` status and a real duration on success, `failed` status + the real exception message on failure while still re-raising it.

**Task 21.2 — OpenTelemetry tracing (3 tests):** `traced_span()` records `StatusCode.OK` on success with the given attributes; records a genuine `StatusCode.ERROR` + the real exception message on failure while still re-raising it; omits `None`-valued attributes rather than passing them through.

**Middleware integration (5 tests, real `TestClient` requests):** a generated `X-Request-ID` is present and is a real UUID when the caller supplies none; a caller-supplied `X-Request-ID` is echoed back unchanged; exactly one structured log line is emitted per request with the correct `request_id`/`status` (and `agent`/`investigation_id` correctly `null` - a request is not tied to one investigation); the logged duration is real and non-negative; a `404` response still gets a request id and a correctly-logged `"404"` status (required fixing this test's own `get_db` override first - see below).

**Flow integration (7 tests, real `InfraRenewFlow.kickoff()`):** `investigation_id` flows from `kickoff(inputs=...)` through to the final result; all 7 named Flow steps each emit exactly one structured log line with the correct `investigation_id` and `status="completed"`; exactly 10 per-agent log lines are emitted, in the real Crew sequence, with agent 1 genuinely `"failed"` (its `error` field matching the real `crew_error`) and agents 2-10 genuinely `"pending"` (mirroring Phase 20's frontend inference, now also in structured logs); the two deterministic-fallback Tool calls are each logged with the correct owning agent name; the real `crew.kickoff` span genuinely records `StatusCode.ERROR` with `"OPENAI_API_KEY"` in its description (never a fabricated success); all 7 Flow-step spans are present; an early-stopped investigation (asset not found) logs zero per-agent lines, since the Crew was never built for it.

## Negative Tests

An over-redacted diagnostic message (found as a real failure on first run, fixed); a misconfigured repeat call to `configure_tracing()` that silently dropped spans (found as a real `IndexError` on first run, fixed - see below); a `404` response tested against a real DB connection failure before the test's own `get_db` override was added (found as a real, different failure mode on first run, fixed).

## Real Bugs Found and Fixed During This Phase's Own Testing

1. **Over-aggressive secret redaction.** An early `redact()` matched the bare word "key" anywhere in a value, redacting the harmless, genuinely useful error message `"OPENAI_API_KEY is required"` into `"***REDACTED***"` - which would have silently destroyed the diagnostic evidence every phase since 17 relies on. Found by `test_redact_never_masks_a_diagnostic_message_that_only_names_a_key` failing on first run. Fixed by replacing the blanket keyword match with a precise secret-*value*-shaped pattern.
2. **OpenTelemetry's set-once global `TracerProvider`.** An early `configure_tracing()` assumed it could install a fresh provider on every call (for test isolation); OpenTelemetry silently ignores every call after the first. Found as `IndexError: tuple index out of range` (an empty exporter) on 2 of the first tracing tests. Fixed by installing the provider once and adding each new exporter as an additional span processor on that one provider.
3. **Test-authoring bug, not a product defect**: the original `test_a_404_response_still_gets_a_request_id_and_a_logged_status` test omitted the standard `get_db` override (Phase 4's established pattern), so it hit a real Postgres connection failure instead of a clean 404 - correctly exercising the middleware's real error-handling path (confirmed via the genuinely-recorded `sqlalchemy.exc.OperationalError` in the span), but not the scenario the test intended. Fixed by adding the override.

## Security Tests

`git status` reviewed clean before commit. All new/modified files scanned for API-key/password/secret/private-key patterns — only benign references (regex source, docstrings, and test fixtures using obviously-fictional values). The "never log secrets" guarantee (Task 21.1) is directly, repeatedly tested rather than only documented (6 dedicated redaction tests).

## Data/AI Evaluation — Deterministic vs. Live LLM Telemetry

Every span/log this phase produces around deterministic work (HTTP requests, Flow steps, Tool calls) is genuinely, live tested. The one LLM-related span (`crew.kickoff`) is also genuinely, live tested - it is not skipped, mocked, or assumed - and its status has only ever been observed as `ERROR`, with the real exception, in this environment. No test in this phase asserts or depends on a successful live LLM call, consistent with the LLM Validation Rule.

## Regression Tests

Full suite re-run and confirmed passing: **687 passed**. Phases 1-20 entirely unaffected (`/health`, `/docs`, `/openapi.json` all still return 200, now each also returning a real `X-Request-ID` header).

## Manual Regression Checks

- `GET /health` → `200`, with a real `X-Request-ID` response header.
- `GET /docs` → `200`; `GET /openapi.json` → `200`.
- Live server stdout inspected directly: real JSON log lines and real OTel console-exported spans both genuinely present.
- `pip check` → clean.

## Warnings

Same pre-existing CrewAI/litellm deprecation warnings as Phases 6-20 (2869 total across the full suite). One `opentelemetry.trace` `WARNING` ("Overriding of current TracerProvider is not allowed") is expected and benign in the test suite - it is the direct, documented consequence of the set-once provider design (see the bugs list above), never surfaced in real single-process application startup (where `configure_tracing()` is called exactly once).

## Exit Criteria

- Phase 21 tests passing: **26/26 — met.**
- Full regression suite passing: **687/687 — met.**
- `pip check` clean: **met.**
- `/health`, `/docs`, `/openapi.json` confirmed working, with a real request-id header: **met.**
- No secrets committed: **met.**
- "Never log secrets" genuinely tested, including the false-positive case: **met.**
- OpenTelemetry stability confirmed with real evidence before being marked done: **met.**
- Deterministic vs. live LLM telemetry clearly distinguished: **met.**

## Approval Gate

Phase 21 is implemented and tested to the full extent possible - and, unusually, has no structural-only gap of its own, since every log line and every span it produces reflects genuinely real work, including the one LLM-related span that will always show a real failure in this environment. Two real implementation bugs were found and fixed during this phase's own testing before being marked complete. Proceeding to Phase 22 next, per this session's explicit instruction not to pause between phases.

## Validation Pass — 2026-09-20

A dedicated Phases 21–26 validation pass re-ran all 26 pre-existing observability tests (26/26 passing) and, per its own rule to fix a genuine defect only when necessary to make an existing requirement actually hold, found and fixed a **third real bug**, beyond the two already documented above:

**`log_event()` never redacted its own `message` parameter.** `redact()` was (and remains) correctly applied to every *structured field* (`request_id`, `error`, `status`, ...), but the human-readable `message` string passed straight to `logging.Logger.log()` bypassed redaction entirely. Confirmed live: a `message` containing a real secret-shaped credential assignment (the same synthetic shape `test_observability.py`'s own existing fixtures use) was emitted completely unredacted in the JSON output's `message` field — a real, direct violation of Task 21.1's "Never log secrets," even though no *current* call site in this codebase happened to construct a message this way (verified by inspecting every `log_event(message=f"...")` call site — exactly one exists, `app/mcp/client.py`, and it only interpolates a fixed, allowlisted tool name, never a credential).

**Fix**: a new `redact_message()` function applies `SECRET_VALUE_PATTERN` as a substring substitution (not `redact()`'s whole-value replacement, which would destroy a message's non-secret diagnostic prefix) to `message` before it reaches the logger. Verified live: `"failed: api_key=sk-..."` → `"failed: ***REDACTED***"`, while the load-bearing diagnostic `"OPENAI_API_KEY is required"` (the exact message this project has depended on being legible since Phase 17) passes through completely unchanged — confirmed not to regress the original Task 21.1 finding.

**2 new tests added** (`test_log_event_redacts_a_secret_embedded_directly_in_the_message_field`, `test_log_event_never_masks_a_message_that_only_names_a_key`) — both genuinely passing. Full observability suite: **28/28 passing** (26 pre-existing + 2 new). Full backend regression, from a clean Phase 21–26-only tree (Phase 27's in-progress, unrelated work was stashed for the duration of this check): **755/755 passing** (753 baseline + these 2 new tests), zero regressions.

**OpenTelemetry**: re-confirmed `ConsoleSpanExporter` only — no OTLP/Jaeger/Tempo or other external backend is configured anywhere. **Local instrumentation validated; external telemetry backend not validated** (none exists to validate).
