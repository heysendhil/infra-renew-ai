"""Observability (Phase 21): structured logging and tracing.

Task 21.1 — structured logging (request_id, investigation_id, agent,
task, duration, status, error; never secrets).
Task 21.2 — OpenTelemetry tracing (API latency, agent execution, tool
execution, LLM calls, errors), added because the core application
remains stable with it (verified: full regression suite passes
unchanged with tracing enabled - see test_observability.py and
docs/phases/phase-21-observability/test.md).
"""
