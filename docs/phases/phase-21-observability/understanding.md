# Phase 21 — Observability

_Status: **COMPLETE (fully, genuinely live-tested — both structured logging and OpenTelemetry tracing capture real, not fabricated, telemetry, including a real LLM-call failure)**_

## Purpose

Phase 21 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 21.1 — Structured logging.** Add structured logging: request_id, investigation_id, agent, task, duration, status, error. Never log secrets.
- **Task 21.2 — OpenTelemetry.** Add OpenTelemetry if the core application remains stable. Track API latency, agent execution, tool execution, LLM calls and errors.

Both implemented.

## Design Decision — Standard Library Logging, Not `structlog`

Neither `CLAUDE.md`'s Technology boundaries nor any master task phase names a structured-logging library. Rather than introduce one, `app/observability/logging_config.py` implements Task 21.1 with Python's standard `logging` module plus a custom `JsonFormatter` — every log record renders as one JSON line with all 7 named fields always present (`null` where not applicable to that event), and zero new dependencies.

## The Central Finding of This Phase — OpenTelemetry Was Already Present, and Adding It Kept the Application Stable

`opentelemetry-api`/`opentelemetry-sdk` (1.44.0) were already installed as transitive dependencies of `crewai`/`chromadb` **before this phase began** — confirmed by direct inspection, not assumed. Task 21.2's own conditional ("if the core application remains stable") was evaluated as real evidence, not a formality: the full backend regression suite was run with tracing enabled and passed unchanged (687/687, see `test.md`), and a live FastAPI server was manually confirmed still serving `/health`/`/docs`/`/openapi.json` correctly with tracing active. This phase adds zero new heavy dependencies — only `opentelemetry-instrumentation-fastapi` (an auto-instrumentation package) was considered and explicitly **not** added; spans are instead created directly against the already-present core API/SDK.

## A Real Bug Found and Fixed During This Phase's Own Testing — Over-Aggressive Secret Redaction

**This is the most important fact about this phase's implementation.** An early version of `redact()` matched the *word* "key"/"password" anywhere in a log value, which redacted the genuinely useful, non-secret diagnostic message `"OPENAI_API_KEY is required"` into `"***REDACTED***"` — destroying the one piece of evidence every prior phase (17-20) relies on to prove the Crew/LLM failure is real. Found by `test_redact_never_masks_a_diagnostic_message_that_only_names_a_key` failing on first run, fixed by replacing the blanket keyword match with a precise pattern that only redacts actual secret-*shaped values* (an `sk-...`-style key, a `Bearer ...` token, or a `key=value`/`key: value` assignment) — never a bare mention of a key's *name*. This is exactly the kind of real, evidence-driven fix this session's rigor exists to catch, not a hypothetical.

## A Second Real Bug Found and Fixed — OpenTelemetry's Global Provider Is Set-Once

`opentelemetry.trace.set_tracer_provider()` is deliberately only allowed to succeed once per process (OpenTelemetry's own design, to prevent instrumentation libraries from fighting over the global provider) — a second call logs a warning and is silently ignored. An early version of `configure_tracing()` assumed it could be called repeatedly to swap in a fresh exporter for each test, which silently failed after the first call (three tests' spans went nowhere - discovered as `IndexError: tuple index out of range` when reading an empty exporter). Fixed by making `configure_tracing()` install the global provider only once, and have every call (first or later) *add* its exporter as an additional span processor on that one provider instead of trying to replace it.

## Architecture (as built)

```
FastAPI request
  → ObservabilityMiddleware (request_id generated/propagated, 1 structured log line, 1 OTel span)
  → route handler
  → (for /renewals/investigate) InfraRenewFlow.kickoff(inputs={"investigation_id": job_id, ...})
      → each of the 7 Flow steps: 1 structured log line + 1 OTel span ("flow.<step>")
      → run_crew(): 1 OTel span around the real crew.kickoff() attempt ("crew.kickoff" -
                     genuinely ERROR status + real exception in this environment)
                   → 1 structured log line per real Crew agent (Task 21.1's "agent" field),
                     using the same honest, CrewAI-sequential-order-grounded inference
                     Phase 20's frontend visualization already established
                   → 1 structured log line + 1 OTel span per real deterministic-fallback
                     Tool call ("tool.RenewalRecommendationTool", "tool.VendorCommunicationTool")
```

`investigation_id` is threaded from the API layer (`app/api/renewals.py`'s `_run_investigation()`, which already creates a `job_id` before calling `flow.kickoff()`) into `InfraRenewFlowState` (one new field) so every log/span emitted during that investigation carries the same identifier a caller polling `GET /investigations/{job_id}` already has.

## Consistency With Existing Architecture Documentation

`docs/security-architecture.md` already stated: "Structured logging (Phase 21.1) that never logs secrets" and "OpenTelemetry tracing (Phase 21.2, V1.5) for API latency, agent execution, tool execution, LLM calls, and errors" — matches this phase's implementation exactly. That document labels OpenTelemetry "V1.5," while `CLAUDE.md`'s Technology boundaries also list it under V1.5 and say "Do not introduce later-phase technologies early" — this is the documented discrepancy the master file's Task 21.2 itself resolves: it explicitly instructs "Add OpenTelemetry if the core application remains stable," which is a V1-phase instruction to add a V1.5-labeled technology. Per this session's rule ("if the master task and existing documentation differ: identify the discrepancy, follow the master task, document the deviation"), the master task's explicit instruction was followed; the discrepancy is documented here rather than silently resolved either way.

## Actual Files Created

- `backend/app/observability/__init__.py`, `logging_config.py`, `tracing.py`, `middleware.py`
- `backend/tests/test_observability.py`, `test_observability_middleware.py`, `test_flow_observability.py`

## Files Modified

- `backend/app/main.py` — `configure_logging()`/`configure_tracing()` called at startup; `ObservabilityMiddleware` registered.
- `backend/app/flow/infra_renew_flow.py` — `investigation_id` state field added; every step wrapped in a logged/traced scope; per-agent structured logs and per-Tool spans added around the deterministic fallback; `investigation_id` surfaced in the final result.
- `backend/app/api/renewals.py` — `investigation_id` passed into `flow.kickoff(inputs=...)`.
- `backend/pyproject.toml` — `opentelemetry-api`/`opentelemetry-sdk` added as explicit dependencies (previously transitive only, same "make it explicit" pattern as `chromadb`/`pdfplumber` in earlier phases).

No database schema change. No FastAPI route added.

## Known Limitation — None New for This Phase; the Same Carried LLM Gap, Now Genuinely Observable

Unlike a typical "structural vs. live" split, **this phase has no untested gap of its own** for either task: structured logging is fully, deterministically real for every code path, and OpenTelemetry tracing is fully real for every span it creates - including the "LLM calls" span (`crew.kickoff`), which genuinely, correctly records `ERROR` status with the real exception, because that call genuinely, actually happens and genuinely, actually fails in this environment (no LLM API key). This phase does not fabricate a successful LLM trace anywhere - it makes the real failure that every phase since 17 has relied on now directly observable in both logs and traces.

## Deterministic Telemetry vs. Live LLM Telemetry — Explicitly Distinguished

Per this session's explicit instruction to distinguish these:

- **Deterministic telemetry** (fully live-tested, no LLM involved): every HTTP request/response (`ObservabilityMiddleware`), every one of the Flow's 7 named steps, and every deterministic-fallback Tool call (`RenewalRecommendationTool.build_recommendation`, `VendorCommunicationTool.draft_message`).
- **Live LLM telemetry** (genuinely attempted, genuinely fails in this environment - never mocked or fabricated): the `crew.kickoff` span and the per-agent structured logs derived from its real outcome. No successful live LLM call has ever been traced by this phase, because none has ever occurred in this environment - and this phase does not pretend otherwise.

## Security — Reviewed for This Phase's Actual Scope

`git status` confirmed clean before commit. All new/modified files scanned for API-key/password/secret/private-key patterns — only benign references (regex source code, docstrings, and test fixtures using obviously-fictional placeholder values like `"sk-abc123"`/`"hunter2"`, never a real credential). `redact()`'s "never log secrets" guarantee is directly, repeatedly tested (6 dedicated tests in `test_observability.py`), not just documented.

## Scope

Exactly Tasks 21.1 and 21.2, as implemented.

## Out of Scope (confirmed not implemented in this phase)

Evaluation Framework (Phase 22) through Production Readiness (Phase 26) and beyond. No `opentelemetry-instrumentation-fastapi` or any OTLP collector/exporter was added — `ConsoleSpanExporter` is the default real-operation exporter, sufficient for this phase's requirement.

## Dependencies

Phases 1-20 (all complete and approved). Directly instruments `InfraRenewFlow` (Phase 17) and every FastAPI route (Phase 18).

## Future Considerations

If a future phase needs spans exported to a real collector (Jaeger, an OTLP endpoint, etc.), swap `ConsoleSpanExporter` for an OTLP exporter in `configure_tracing()` - the rest of this phase's instrumentation needs no change. If a future phase adds a real LLM API key, the `crew.kickoff` span's status should be re-verified against a genuinely successful call for the first time.

## Validation Pass — 2026-09-20

**Implementation status**: unchanged, confirmed still complete, with one addition — a third real redaction gap (`message` bypassing `redact()`) found and fixed; see `test.md`'s "Validation Pass" section for full detail. **Validation status**: 28/28 observability tests passing (26 pre-existing + 2 new); full backend regression 755/755 (753 baseline + the 2 new tests), zero regressions. **Environment limitations**: unchanged — `ConsoleSpanExporter` only, no external telemetry backend configured or validated. **Known gaps**: none newly found beyond the fixed defect.
