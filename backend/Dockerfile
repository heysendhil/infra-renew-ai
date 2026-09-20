# Phase 24, Task 24.1 — backend Dockerfile.
#
# `pip install .` against backend/pyproject.toml's real [project]
# dependency list (no Alembic/lock file exists - none is an
# authorized V1 technology) - verified locally in a clean venv before
# writing this file (see docs/phases/phase-24-docker/test.md).
#
# `app/` must be present BEFORE `pip install .` runs: setuptools'
# auto-discovery needs the real package directory to build a non-empty
# wheel (confirmed by a real local test - installing with only
# pyproject.toml present silently produces a 9KB wheel containing no
# application code at all, vs. 124KB with app/ present). This means
# dependency installation cannot be cached in its own layer separately
# from source changes here - correctness over layer-cache efficiency.

FROM python:3.11-slim

# libpq (psycopg[binary] still needs libpq's runtime libs on some
# platforms) and curl (for the HEALTHCHECK below) - nothing else.
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml ./
COPY app ./app
RUN pip install --no-cache-dir .
# Phase 27: app/mcp/config.py resolves the real, local storage-platform
# MCP server script relative to this image's own /app root
# (parents[2] from app/mcp/config.py) - copied in AFTER pip install,
# never before: setuptools' flat-layout auto-discovery (see the note
# above `app/` must be present before pip install) breaks with
# "Multiple top-level packages discovered" the moment a second
# top-level directory exists alongside app/ at install time - a real
# failure found and fixed via an actual `docker build` of this image.
COPY mcp_servers ./mcp_servers
# Phase 28: app/a2a/config.py resolves the two real, local A2A server
# scripts the same way - relative to this image's own /app root,
# copied in after pip install for the identical reason as mcp_servers/
# above.
COPY a2a_servers ./a2a_servers

# No credential/secret is ever baked into the image - DATABASE_URL,
# CHROMA_HOST/CHROMA_PORT, OPENAI_API_KEY, CREATE_TABLES_ON_STARTUP
# are all read from the real process environment at container start
# (docker-compose.yml's `environment:` block), never copied in as a
# file or hard-coded here (CLAUDE.md: "Never commit secrets or
# hard-code API keys - use environment variables").
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
