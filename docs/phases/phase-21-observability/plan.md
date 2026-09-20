# Phase 21 — Observability

_Status: **COMPLETE (fully, genuinely live-tested — both structured logging and OpenTelemetry tracing capture real, not fabricated, telemetry, including a real LLM-call failure)**_

## Phase Objective

Add structured logging (request_id, investigation_id, agent, task, duration, status, error; never secrets) and OpenTelemetry tracing (API latency, agent execution, tool execution, LLM calls, errors), the latter conditioned on the core application remaining stable. **Done.**

## Prerequisites

Phase 20 (Agent Visualization) — commit `e6e5302`. `InfraRenewFlow` (Phase 17) and every FastAPI route (Phase 18) — directly instrumented.

## Tasks (as defined in the master file)

- **Task 21.1 — Structured logging.** Implemented: `app/observability/logging_config.py`, a real JSON-line logger with all 7 named fields always present and a tested "never log secrets" redaction guarantee.
- **Task 21.2 — OpenTelemetry.** Implemented: `app/observability/tracing.py`, real spans around every HTTP request, every Flow step, the real Crew/LLM-call attempt, and the deterministic-fallback Tool calls - added after confirming the core application remains stable with it.

## Implementation Sequence (as executed)

1. Read the master file's Phase 21 tasks and the pre-existing `docs/security-architecture.md` section already anticipating this phase's design ("Structured logging (Phase 21.1) that never logs secrets", "OpenTelemetry tracing (Phase 21.2, V1.5)...").
2. Noted and documented the discrepancy between `CLAUDE.md`'s Technology boundaries (OpenTelemetry listed as V1.5, "do not introduce later-phase technologies early") and Task 21.2's explicit instruction to add it now, conditioned on stability - followed the master task per this session's rule, documented the discrepancy rather than silently resolving it either way.
3. Confirmed `opentelemetry-api`/`opentelemetry-sdk` were already present as transitive dependencies (no new heavy dependency needed) before writing any code.
4. Built `logging_config.py` (JSON structured logging, stdlib only) and `tracing.py` (OTel spans, core API/SDK only, no auto-instrumentation package).
5. Built `middleware.py` (request_id generation/propagation, one log line + one span per HTTP request) and wired it into `main.py`.
6. Instrumented `InfraRenewFlow`: added `investigation_id` to its state, wrapped all 7 steps, added a real span around the real `crew.kickoff()` attempt, added per-agent structured logs (reusing Phase 20's honest sequential-order inference) and per-Tool spans/logs around the deterministic fallback.
7. Threaded `investigation_id` from `app/api/renewals.py`'s job creation into `flow.kickoff(inputs=...)`.
8. Wrote 26 new tests; found and fixed 2 real bugs during their own first run (over-aggressive secret redaction; a misunderstanding of OpenTelemetry's set-once global provider) - both documented in `understanding.md`.
9. Ran the full suite (687 passed: 661 pre-existing + 26 new) - this is the actual evidence for Task 21.2's "if the core application remains stable" conditional, not an assumption.
10. Ran `pip check` (clean) and a live manual check (`/health` response includes a real `X-Request-ID` header; the live server's stdout shows real JSON log lines and OTel console spans).
11. Verified `git status` clean of secrets before commit.
12. Updated all three Phase 21 documentation files.

## Files Created

- `backend/app/observability/__init__.py`, `logging_config.py`, `tracing.py`, `middleware.py`
- `backend/tests/test_observability.py`, `test_observability_middleware.py`, `test_flow_observability.py`

## Files Modified

- `backend/app/main.py`, `backend/app/flow/infra_renew_flow.py`, `backend/app/api/renewals.py`, `backend/pyproject.toml`.

No database schema change. No FastAPI route added.

## Acceptance Criteria — Evaluated Against Actual Evidence

| # | Criterion | Result |
|---|---|---|
| 1 | Structured logging with all 7 named fields | **PASS** — every log line always includes `request_id`/`investigation_id`/`agent`/`task`/`duration`/`status`/`error` (null where n/a), tested |
| 2 | Never log secrets | **PASS** — `redact()` tested against real key-value, Bearer-token, and `key=value` cases; also tested to NOT over-redact a diagnostic message that merely names a key (a real bug this phase found and fixed) |
| 3 | OpenTelemetry added only if the core application remains stable | **PASS** — full regression suite (687/687) and a live manual check both confirm no regression, this evidence recorded before marking the task done |
| 4 | Tracks API latency, agent execution, tool execution, LLM calls, errors | **PASS** — one span per HTTP request (latency), per Flow step, per deterministic Tool call, and one genuinely ERROR-status span around the real `crew.kickoff()` attempt (the "LLM calls" requirement) |
| 5 | Deterministic vs. live LLM telemetry clearly distinguished | **PASS** — explicit section in `understanding.md`; no fabricated LLM trace exists anywhere in this phase |
| 6 | Full regression suite remains passing | **PASS** — 687/687 |
| 7 | No secrets committed | **PASS** — `git status` reviewed, content-scanned |

## Definition of Done

- BUILD → TEST → EVALUATE cycle completed. **Done.**
- Full backend test suite passing (687/687). **Done.**
- `pip check` clean. **Done.**
- FastAPI `/health`, `/docs`, `/openapi.json` regression confirmed, plus a live `X-Request-ID` header check. **Done.**
- No secrets committed. **Done.**
- No LLM-execution gap introduced by this phase - it makes the pre-existing gap (carried since Phase 17) observable, never fabricates around it.

## Out of Scope (confirmed not touched)

Evaluation Framework (Phase 22) through Production Readiness (Phase 26) and beyond. No OTLP collector/exporter or auto-instrumentation package added.

## Known Limitations

1. `ConsoleSpanExporter` writes spans to stdout only - no real trace-collector backend (Jaeger, an OTLP endpoint) is configured, since none was named by this phase's task text.
2. No successful live LLM call has ever been traced in this environment - the `crew.kickoff` span's `ERROR` status has never been observed to flip to `OK`, since no valid LLM API key exists here.

## Human Approval Points

Phase 21 is implemented and tested to the full extent possible, and - uniquely for an observability phase - has no structural/live split of its own: every piece of telemetry it produces is genuinely real, including the one span that will always show a real failure in this environment. Two real implementation bugs were found and fixed during this phase's own testing (over-aggressive redaction; OpenTelemetry's set-once provider), both documented. Phase 22 requires its own separate evaluation and proceeds next per this session's explicit instruction not to pause between phases.

## Expected Deliverables — Delivered

`app/observability/` package (4 modules), `InfraRenewFlow`/`renewals.py` instrumentation, 26 passing tests.

## Validation Pass — 2026-09-20

A dedicated Phases 21–26 validation pass (documentation/validation only, no new features) found and fixed one genuine defect necessary to make Task 21.1's "Never log secrets" requirement actually hold for every field, not just the structured ones: `log_event()`'s `message` parameter bypassed redaction entirely. Fixed via a new `redact_message()` substring-substitution function; verified the load-bearing `"OPENAI_API_KEY is required"` diagnostic still passes through unredacted, unchanged. 2 new tests added (28/28 observability tests passing); full regression 755/755 (753 + 2), zero regressions. See `test.md` for the full evidence.
