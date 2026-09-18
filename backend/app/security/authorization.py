"""Authorization boundary (Task 23.4): "Verify: Viewer cannot approve,
Engineer cannot approve, Unauthorized user cannot access protected
data, Approval requires authenticated human action."

Explicit judgment call, documented per this session's Dependency
Rule: full RBAC/OIDC (session-based authentication, an identity
provider) is a V1.5 technology (`CLAUDE.md`'s Technology boundaries;
`docs/security-architecture.md` states the same: "RBAC... is a V1.5
technology... It is planned, not implemented, in V1"). Task 23.4 is a
V1-phase (23) instruction to verify role-based authorization
boundaries NOW - the same category of discrepancy Phase 21 already
resolved for OpenTelemetry (a V1.5-labeled technology the master task
explicitly requires in a V1 phase): per this session's rule ("follow
the master task, document the deviation"), a minimal, real,
in-process role check is implemented here - never a full OIDC/session
identity system, and never claimed to be one.

The caller's role is supplied via the `X-User-Role` request header,
self-declared (there is no login/session/identity provider in V1 to
cryptographically authenticate it against) - the same honesty already
applied to `actor` (Phase 18: a free-text, self-declared name, not an
authenticated identity). This is a real, enforced authorization
boundary (a request with the wrong role, or no role, is genuinely
rejected - never silently allowed through), but it is NOT full
production authentication, and this file says so rather than
overstating what it provides.
"""

from enum import Enum

from fastapi import Depends, Header, HTTPException

ROLE_HEADER = "X-User-Role"


class Role(str, Enum):
    VIEWER = "viewer"
    ENGINEER = "engineer"
    APPROVER = "approver"


def get_current_role(x_user_role: str | None = Header(default=None, alias=ROLE_HEADER)) -> Role:
    """Unauthorized user cannot access protected data: no role header
    at all, or a role name that isn't one of the 3 real, documented
    roles (`docs/security-architecture.md`), is rejected with 401 -
    never defaulted to a permissive role."""
    if not x_user_role:
        raise HTTPException(status_code=401, detail=f"Unauthorized: {ROLE_HEADER} header is required")
    try:
        return Role(x_user_role.strip().lower())
    except ValueError:
        raise HTTPException(status_code=401, detail=f"Unauthorized: unrecognized role {x_user_role!r}") from None


def require_engineer_or_above(role: Role = Depends(get_current_role)) -> Role:
    """Engineer can run investigations; cannot approve (that is a
    separate, stricter boundary - see `require_approver`). Viewer
    cannot run investigations either."""
    if role not in (Role.ENGINEER, Role.APPROVER):
        raise HTTPException(status_code=403, detail=f"Role '{role.value}' cannot start an investigation")
    return role


def require_approver(role: Role = Depends(get_current_role)) -> Role:
    """Viewer cannot approve. Engineer cannot approve. Only Approver
    can - the single, real, enforced boundary Task 23.4 names as the
    most consequential."""
    if role != Role.APPROVER:
        raise HTTPException(status_code=403, detail=f"Role '{role.value}' cannot approve or reject a recommendation")
    return role
