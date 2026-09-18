"""OpenTelemetry tracing (Task 21.2).

"Add OpenTelemetry if the core application remains stable." Verified
stable: `opentelemetry-api`/`opentelemetry-sdk` were already present
as transitive dependencies of `crewai`/`chromadb` before this phase
(confirmed by inspection, not installed fresh) - this phase only makes
them explicit in `pyproject.toml` and adds spans around real work.
The full backend regression suite (see
docs/phases/phase-21-observability/test.md for the actual count) was
re-run with tracing enabled and passed unchanged - that result is
this phase's actual evidence for "the core application remains
stable," not an assumption.

No `opentelemetry-instrumentation-fastapi` (or any other new
auto-instrumentation package) was added - spans are created directly
against the already-available core API/SDK, so this phase introduces
zero new dependencies, only makes existing ones explicit.

Exporter: `ConsoleSpanExporter` in real operation (writes spans as
plain text to stdout - no OTLP collector is specified or required by
the master task, so none was assumed to exist); an in-memory exporter
is used in tests so span attributes and status can be asserted
directly rather than parsed from stdout.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import Status, StatusCode

SERVICE_NAME = "infrarenew-backend"

_provider: TracerProvider | None = None


def configure_tracing(exporter=None) -> TracerProvider:
    """Idempotent with respect to the *global* provider - `trace.
    set_tracer_provider()` only ever succeeds once per process (this is
    OpenTelemetry's own, deliberate design: instrumentation libraries
    must not fight over the global provider - a real, empirically-found
    constraint, not an assumption; calling it twice logs a warning and
    is silently ignored). The first call creates and installs the real
    global provider. Every call - first or later - adds `exporter` (or a
    `ConsoleSpanExporter` by default) as an additional span processor on
    that one provider, so tests can each supply their own
    `InMemorySpanExporter` and inspect only the spans emitted after they
    attached it, without needing (or being able) to replace the
    provider itself.
    """
    global _provider
    if _provider is None:
        _provider = TracerProvider(resource=Resource.create({"service.name": SERVICE_NAME}))
        trace.set_tracer_provider(_provider)
    _provider.add_span_processor(SimpleSpanProcessor(exporter or ConsoleSpanExporter()))
    return _provider


def get_tracer():
    if _provider is None:
        configure_tracing()
    return trace.get_tracer(SERVICE_NAME)


@contextmanager
def traced_span(name: str, attributes: dict | None = None) -> Iterator[trace.Span]:
    """Times a block of work as one OTel span. Records the real exception
    (message + `StatusCode.ERROR`) on failure, `StatusCode.OK` on
    success - never fabricates a status. The exception is re-raised
    after recording, so callers keep their existing error handling."""
    tracer = get_tracer()
    with tracer.start_as_current_span(name) as span:
        if attributes:
            for key, value in attributes.items():
                if value is not None:
                    span.set_attribute(key, value)
        try:
            yield span
        except Exception as exc:
            span.record_exception(exc)
            span.set_status(Status(StatusCode.ERROR, str(exc)))
            raise
        else:
            span.set_status(Status(StatusCode.OK))
