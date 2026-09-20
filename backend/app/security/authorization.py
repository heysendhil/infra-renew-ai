"""Authentication & Authorization boundary (Task 23.4, hardened by a
dedicated production-hardening remediation pass).

**Authentication** (this pass's real addition — "who is making this
request, genuinely verified?"): `authenticate_request()` requires a
real `Authorization: Bearer <token>` header and verifies the presented
token against this deployment's own configured, per-role shared
secrets (`AUTH_TOKEN_VIEWER`/`AUTH_TOKEN_ENGINEER`/`AUTH_TOKEN_APPROVER`
— environment-only, per `CLAUDE.md`'s "never hard-code API keys," never
logged, never echoed back in any response). A caller can no longer
*claim* a role for free — they must actually possess its real token.

This directly replaces the previous, genuinely unverified mechanism: a
caller-supplied, self-declared `X-User-Role` header that anyone could
set to anything, including `approver`, with zero verification (see
`docs/production-architecture.md`'s Authentication row, and this
project's own git history for the original Task 23.4 implementation).
That mechanism is retired, not left running alongside the new one —
leaving it live in parallel would have made the new token check
optional-in-practice and not a real hardening at all.

**Authorization** (the pre-existing, unchanged boundary):
`require_engineer_or_above()`/`require_approver()` still enforce the
exact same three-role policy Task 23.4 originally defined (Viewer <
Engineer < Approver; only Approver may approve/reject). What changed
is *only* where the role comes from — a genuinely authenticated
identity, never a self-declared claim. Authentication and authorization
remain two distinct steps here, never conflated: `authenticate_request`
answers "is this a real, recognized credential, and whose is it?";
`require_engineer_or_above`/`require_approver` separately answer "is
that identity allowed to do *this specific thing*?" A valid credential
for the Viewer role, for example, authenticates successfully but is
still rejected by both authorization checks.

Still not a full OIDC/session identity provider (RBAC/OIDC remains a
V1.5 technology, `CLAUDE.md`'s Technology boundaries) — there is one
shared secret per role, not a per-user identity or session — and this
module says so rather than overstating what it provides. It is,
however, a real, verified credential check where none previously
existed, which is the specific gap this pass closes.
"""

from __future__ import annotations

import os
import secrets
from enum import Enum

from fastapi import Depends, Header, HTTPException

AUTH_SCHEME = "Bearer"


class Role(str, Enum):
    VIEWER = "viewer"
    ENGINEER = "engineer"
    APPROVER = "approver"


# Environment-only, per CLAUDE.md ("never hard-code API keys - use
# environment variables"). No default value is baked in here for any
# role: an unconfigured role's token is simply never satisfiable by any
# real request (see _UNCONFIGURED_TOKEN_SENTINEL below) - an insecure
# default is never silently substituted in its place.
_ROLE_TOKEN_ENV_VARS: dict[Role, str] = {
    Role.VIEWER: "AUTH_TOKEN_VIEWER",
    Role.ENGINEER: "AUTH_TOKEN_ENGINEER",
    Role.APPROVER: "AUTH_TOKEN_APPROVER",
}

# A fixed, random, process-lifetime value - never logged, never
# derivable by a caller, and never itself a valid credential (the
# probability of any real request's token colliding with it is
# cryptographically negligible). Comparing against this placeholder
# whenever a role's own token is unconfigured means `_authenticate_token`
# always performs the same number of constant-time comparisons
# regardless of which roles happen to be configured - a response's
# timing cannot be used to infer which roles exist in a given
# deployment.
_UNCONFIGURED_TOKEN_SENTINEL = secrets.token_hex(32)


def _configured_token(role: Role) -> str | None:
    """Read lazily (never cached at import time) so a role's token can
    be genuinely rotated by changing the environment and restarting the
    process - and so tests can configure/reconfigure it per-test."""
    value = os.environ.get(_ROLE_TOKEN_ENV_VARS[role])
    return value or None


def _authenticate_token(token: str) -> Role | None:
    """Checks `token` against every role's configured secret, in a
    fixed order, using `secrets.compare_digest` (constant-time) for
    every comparison - never short-circuiting on the first match, so
    no early exit could leak which comparison actually succeeded via
    timing."""
    matched: Role | None = None
    for role in Role:
        configured = _configured_token(role)
        candidate = configured if configured is not None else _UNCONFIGURED_TOKEN_SENTINEL
        if secrets.compare_digest(token, candidate) and configured is not None:
            matched = role
    return matched


def authenticate_request(authorization: str | None = Header(default=None)) -> Role:
    """Authentication: verifies a real bearer token and returns the
    role it genuinely belongs to. Every failure path returns a generic
    401 with no detail beyond the failure category - never the
    presented header/token value (which would leak a credential into
    the response body and, via FastAPI's default exception logging,
    into logs), and never a hint about which roles are configured or
    which part of a multi-part credential was wrong."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Authentication required")

    scheme, _, credential = authorization.partition(" ")
    if scheme != AUTH_SCHEME or not credential:
        raise HTTPException(status_code=401, detail="Malformed authentication credentials")

    role = _authenticate_token(credential)
    if role is None:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    return role


def require_engineer_or_above(role: Role = Depends(authenticate_request)) -> Role:
    """Authorization (unchanged boundary): Engineer and Approver may
    start an investigation; Viewer may not. Depends on a genuinely
    authenticated role, never a self-declared one."""
    if role not in (Role.ENGINEER, Role.APPROVER):
        raise HTTPException(status_code=403, detail=f"Role '{role.value}' cannot start an investigation")
    return role


def require_approver(role: Role = Depends(authenticate_request)) -> Role:
    """Authorization (unchanged boundary): only Approver may
    approve/reject a recommendation - the single, most consequential,
    human-approval boundary this project enforces (Task 23.4)."""
    if role != Role.APPROVER:
        raise HTTPException(status_code=403, detail=f"Role '{role.value}' cannot approve or reject a recommendation")
    return role
