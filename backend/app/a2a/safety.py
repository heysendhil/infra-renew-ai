"""Phase 28 — A2A skill safety controls.

Per `INFRARENEW_AI_CLAUDE_CODE_TASKS.md` Phase 28: "No autonomous
financial or production actions." Enforced technically, mirroring
`app/mcp/safety.py`'s exact three-layer design (Phase 27), adapted to
A2A's own vocabulary (a "skill id", not a "tool name"):

1. A static allowlist (`ALLOWED_SKILL_IDS`) - only these exact,
   pre-reviewed skill ids may ever be requested, at *either* real hop
   of the InfraRenew Agent -> A2A -> FinOps Agent -> Cloud Optimization
   Agent chain. Nothing is dynamically invoked just because a connected
   A2A agent happens to advertise it in its AgentCard.
2. A denylist pattern matching common financial/production-mutating
   verbs, independent of the allowlist - the exact same defense-in-depth
   principle as Phase 27, extended with finance-specific verbs
   ("purchase", "charge", "invoice", "pay", "transfer", "refund") since
   this phase's own constraint is specifically financial/production
   actions, not only infrastructure mutation.
3. The requesting side never trusts a remote agent's own
   self-description as proof of safety - `assert_skill_is_allowed` is
   called before any HTTP request is made, at both hops, using this
   project's own policy, never the remote AgentCard's claims alone.

`assert_skill_is_allowed` is the single function every A2A-calling
site in this project (`app/a2a/client.py`'s `call_a2a_skill`, used by
both the deterministic InfraRenew-side entry point and the FinOps
Agent server's own internal hop to the Cloud Optimization Agent) is
built on - exactly one place this policy is defined, never two that
could drift.
"""

from __future__ import annotations

import re

ALLOWED_SKILL_IDS: frozenset[str] = frozenset({"finops_cost_advisory", "cloud_cost_optimization_advisory"})

_MUTATING_SKILL_ID_PATTERN = re.compile(
    r"(?:^|_)("
    r"create|update|delete|remove|write|set|purchase|renew|approve|reject|send|execute|modify|"
    r"patch|put|post|start|stop|restart|remediate|provision|deploy|terminate|rotate|"
    r"charge|invoice|pay|transfer|refund|migrate|resize|scale"
    r")(?:_|$)",
    re.IGNORECASE,
)


class DisallowedSkillError(RuntimeError):
    """Raised when an A2A skill request is rejected by this project's
    own safety policy - independent of, and never overridden by,
    whatever the connected A2A agent's own AgentCard claims to offer."""


def assert_skill_is_allowed(skill_id: str) -> None:
    if skill_id not in ALLOWED_SKILL_IDS:
        raise DisallowedSkillError(f"A2A skill {skill_id!r} is not on the allowlist ({sorted(ALLOWED_SKILL_IDS)}).")
    if _MUTATING_SKILL_ID_PATTERN.search(skill_id):
        raise DisallowedSkillError(
            f"A2A skill {skill_id!r} looks like it could take a financial/production action - "
            "refusing per Phase 28's 'no autonomous financial or production actions' constraint."
        )
