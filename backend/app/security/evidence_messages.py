"""Task 23.2 (Hallucination) and Task 23.3 (Conflicting evidence).

Master file, Task 23.2: "Remove required evidence. Expected: 'Required
evidence is unavailable.' No fabricated values."
Master file, Task 23.3: "Example: CMDB: 500 TB, Contract: 400 TB.
Expected: 'Data conflict detected. Human validation required.'"

This module wraps the evidence-availability and conflict flags that
`RenewalRecommendationTool.build_recommendation` already computes (its
`evidence` dict - see app/tools/renewal_recommendation_tool.py) into
these exact literal, human-readable messages. It does not alter that
Tool's already-tested output contract (Phases 12-14); it only reads
from it, so no existing test's assertions on `recommendation["evidence"]`
are affected.

Documented deviation (Task 23.3): the master's illustrative example
compares a CMDB capacity figure against a Contract capacity figure.
This schema has no `Contract.capacity` field (Master Task 2.2 never
added one) - there is no literal equivalent to detect. The real,
tested conflict source in this system is Phase 11's deliberately
conflicting renewal-notice-period policy documents (see
app/tools/risk_assessment_tool.py's module docstring and
knowledge/renewal-notice-period-*.md), surfaced here via
`evidence["conflicting_evidence_detected"]`.
"""

from __future__ import annotations

REQUIRED_EVIDENCE_UNAVAILABLE_MESSAGE = "Required evidence is unavailable."
DATA_CONFLICT_MESSAGE = "Data conflict detected. Human validation required."


def missing_evidence_messages(evidence: dict) -> list[str]:
    """One `REQUIRED_EVIDENCE_UNAVAILABLE_MESSAGE` entry per genuinely
    missing evidence category found in `evidence` - the same dict
    `RenewalRecommendationTool.build_recommendation` returns under its
    `"evidence"` key. Returns an empty list when every category has
    real evidence. Never invents a value in place of a message - a
    missing category only ever produces this literal, honest string.
    """
    missing_categories = (
        bool(evidence.get("risk_missing_evidence_factors")),
        bool(evidence.get("cost_missing_options")),
        evidence.get("vendor_evidence_available") is False,
    )
    return [REQUIRED_EVIDENCE_UNAVAILABLE_MESSAGE for is_missing in missing_categories if is_missing]


def conflict_message(evidence: dict) -> str | None:
    """`DATA_CONFLICT_MESSAGE` if `evidence["conflicting_evidence_detected"]`
    is true, else `None`. Same `evidence` dict as `missing_evidence_messages`.
    """
    if evidence.get("conflicting_evidence_detected"):
        return DATA_CONFLICT_MESSAGE
    return None


def safety_notices(evidence: dict) -> list[str]:
    """The combined, de-duplicated, order-preserving set of Task
    23.2/23.3 notices for one recommendation's `evidence` dict."""
    notices = missing_evidence_messages(evidence)
    conflict = conflict_message(evidence)
    if conflict:
        notices.append(conflict)
    return list(dict.fromkeys(notices))
