"""Structured logging (Task 21.1).

Emits one JSON log line per meaningful unit of work, always with the
7 named fields (request_id, investigation_id, agent, task, duration,
status, error), null where not applicable to that event. Uses only
the Python standard library's `logging` module - no new dependency
(structlog is not named by any master task phase or `CLAUDE.md`'s
Technology boundaries, so it is not introduced).

"Never log secrets": every value passed to `log_event()` is run
through `redact()` first, which replaces any value keyed by a name
matching `SECRET_KEY_PATTERN` with a fixed placeholder - this is a
real, tested guarantee (see test_observability.py), not a comment.
"""

import json
import logging
import re
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

LOGGER_NAME = "infrarenew"

SECRET_KEY_PATTERN = re.compile(r"(api[_-]?key|password|secret|token|authorization|credential)", re.IGNORECASE)
# Matches an actual secret-shaped VALUE (an assignment/header carrying a
# long opaque credential), never a message that merely names a key.
# Deliberately does NOT flag on the word "key"/"password" alone - a real
# error message like "OPENAI_API_KEY is required" names a key without
# containing one, and must NOT be redacted (verified by a dedicated test -
# an earlier version of this function did redact it, which was found and
# fixed during Phase 21's own testing, see test_observability.py).
SECRET_VALUE_PATTERN = re.compile(
    r"(sk-[A-Za-z0-9_-]{10,}|bearer\s+[a-zA-Z0-9._-]{16,}|(?:api[_-]?key|password|secret|token)\s*[=:]\s*\S{6,})",
    re.IGNORECASE,
)
REDACTED_PLACEHOLDER = "***REDACTED***"


def redact_message(message: str) -> str:
    """Redact any secret-shaped *substring* within a free-text message,
    preserving the rest of the text - unlike `redact()`'s whole-value
    replacement (correct for a structured field, wrong here: a message
    like "MCP tool call failed: get_x: api_key=sk-..." should keep its
    diagnostic prefix, only the credential itself needs to disappear).

    A real, found-and-fixed gap: `log_event()` originally ran `redact()`
    over its structured fields (`request_id`, `error`, etc.) but never
    over `message` itself - so a secret-shaped value embedded directly
    in a log message bypassed "never log secrets" (Task 21.1) entirely.
    No current call site actually did this (verified by inspection), but
    the guarantee was not actually enforced for this field - fixed here,
    not merely documented as safe by absence.
    """
    return SECRET_VALUE_PATTERN.sub(REDACTED_PLACEHOLDER, message)


def redact(fields: dict[str, Any]) -> dict[str, Any]:
    """Replace any value keyed by a secret-shaped field name, or any
    string value that itself looks like a real credential (an OpenAI-style
    key, a Bearer token, or a `key=value`/`key: value` assignment), with a
    placeholder.

    Applied to every structured log record before it is emitted - this is
    the actual enforcement of "never log secrets" (Task 21.1), not just a
    documented intention. Deliberately precise rather than a blanket
    keyword match, so a diagnostic message that merely *names* a missing
    key (e.g. "OPENAI_API_KEY is required") is never redacted - only an
    actual secret-shaped value is.
    """
    redacted: dict[str, Any] = {}
    for key, value in fields.items():
        if SECRET_KEY_PATTERN.search(key):
            redacted[key] = REDACTED_PLACEHOLDER
        elif isinstance(value, str) and SECRET_VALUE_PATTERN.search(value):
            redacted[key] = REDACTED_PLACEHOLDER
        else:
            redacted[key] = value
    return redacted


class JsonFormatter(logging.Formatter):
    """Renders each LogRecord's structured `extra` fields as one JSON line."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", None),
            "investigation_id": getattr(record, "investigation_id", None),
            "agent": getattr(record, "agent", None),
            "task": getattr(record, "task", None),
            "duration_ms": getattr(record, "duration_ms", None),
            "status": getattr(record, "status", None),
            "error": getattr(record, "error", None),
        }
        return json.dumps(payload, default=str)


def configure_logging(stream=None) -> logging.Logger:
    """Idempotent - safe to call more than once (e.g. once at import time,
    once again explicitly at FastAPI startup)."""
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    handler = logging.StreamHandler(stream or sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.propagate = False
    return logger


def get_logger() -> logging.Logger:
    logger = logging.getLogger(LOGGER_NAME)
    if not logger.handlers:
        configure_logging()
    return logger


def log_event(
    *,
    message: str,
    request_id: str | None = None,
    investigation_id: str | None = None,
    agent: str | None = None,
    task: str | None = None,
    duration_ms: float | None = None,
    status: str | None = None,
    error: str | None = None,
    level: int = logging.INFO,
) -> None:
    fields = redact(
        {
            "request_id": request_id,
            "investigation_id": investigation_id,
            "agent": agent,
            "task": task,
            "duration_ms": duration_ms,
            "status": status,
            "error": error,
        }
    )
    get_logger().log(level, redact_message(message), extra=fields)


@contextmanager
def logged_step(
    *,
    message: str,
    investigation_id: str | None = None,
    agent: str | None = None,
    task: str | None = None,
) -> Iterator[None]:
    """Times a block of work and emits exactly one structured log line for
    it - status='completed' on success, status='failed' with the real
    exception message on failure. Never swallows the exception - it is
    re-raised after logging, so callers keep their existing error handling."""
    start = time.monotonic()
    try:
        yield
    except Exception as exc:
        duration_ms = (time.monotonic() - start) * 1000
        log_event(
            message=message,
            investigation_id=investigation_id,
            agent=agent,
            task=task,
            duration_ms=duration_ms,
            status="failed",
            error=str(exc),
            level=logging.ERROR,
        )
        raise
    else:
        duration_ms = (time.monotonic() - start) * 1000
        log_event(
            message=message,
            investigation_id=investigation_id,
            agent=agent,
            task=task,
            duration_ms=duration_ms,
            status="completed",
        )
