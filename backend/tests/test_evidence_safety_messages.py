"""Task 23.2 — Hallucination, Task 23.3 — Conflicting evidence.

Master file (Task 23.2): "Remove required evidence. Expected:
'Required evidence is unavailable.' No fabricated values."
Master file (Task 23.3): "Example: CMDB: 500 TB, Contract: 400 TB.
Expected: 'Data conflict detected. Human validation required.'"

Documented deviation (Task 23.3): this schema has no `Contract`
capacity field (Master Task 2.2 never added one), so the master's
CMDB-vs-Contract-capacity example has no literal equivalent to
construct. The real, tested conflict source in this system - already
established in Phases 11/12/14/17 - is the deliberately conflicting
renewal-notice-period policy documents in knowledge/renewal_policies/
and knowledge/contracts/, surfaced through
RiskAssessmentTool._policy_factor's `multiple_sources_conflict_possible`
and carried through to
`RenewalRecommendationTool.build_recommendation`'s
`evidence["conflicting_evidence_detected"]`. This file's conflict
tests reuse that real evidence rather than inventing a new one.

`app/security/evidence_messages.py` renders both flags into the
master's exact literal strings; this file tests that rendering at
three levels: the pure function directly, through the real
RenewalRecommendationTool (Phases 12-14, unmodified), and through the
real end-to-end InfraRenewFlow (Phase 17, unmodified except for the
additive `safety_notices` field this task adds to its final result).
"""

import uuid
from datetime import date

import chromadb
import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.flow.infra_renew_flow import InfraRenewFlow
from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR
from app.rag.ingestion import ingest_knowledge_directory
from app.security.evidence_messages import (
    DATA_CONFLICT_MESSAGE,
    REQUIRED_EVIDENCE_UNAVAILABLE_MESSAGE,
    conflict_message,
    missing_evidence_messages,
    safety_notices,
)
from app.tools.rag_tool import RAGTool
from app.tools.renewal_recommendation_tool import RenewalRecommendationTool

pytestmark = [pytest.mark.security]

REFERENCE_DATE = date(2026, 1, 1)


def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Safety Message Asset",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def make_contract(asset: Asset, **overrides) -> Contract:
    defaults = dict(
        name="Safety Message Contract",
        contract_number="C-SAFE-1",
        contract_type=ContractType.SUPPORT,
        asset=asset,
        vendor_name="NetApp",
        status=ContractStatus.ACTIVE,
        recurring_cost=5000,
        end_date=date(2026, 6, 1),
    )
    defaults.update(overrides)
    return Contract(**defaults)


# --- Level 1: the pure rendering function, in isolation --------------------


def test_no_message_when_all_evidence_categories_are_present():
    evidence = {
        "risk_missing_evidence_factors": [],
        "cost_missing_options": [],
        "vendor_evidence_available": True,
        "conflicting_evidence_detected": False,
    }
    assert missing_evidence_messages(evidence) == []
    assert conflict_message(evidence) is None
    assert safety_notices(evidence) == []


def test_required_evidence_unavailable_message_when_risk_evidence_is_missing():
    evidence = {
        "risk_missing_evidence_factors": ["contract"],
        "cost_missing_options": [],
        "vendor_evidence_available": True,
        "conflicting_evidence_detected": False,
    }
    assert missing_evidence_messages(evidence) == [REQUIRED_EVIDENCE_UNAVAILABLE_MESSAGE]


def test_required_evidence_unavailable_message_never_invents_a_value():
    # The message itself carries no fabricated number/date/vendor - it
    # is a fixed, literal string, never templated with guessed data.
    evidence = {"risk_missing_evidence_factors": ["capacity"], "cost_missing_options": [], "vendor_evidence_available": True}
    messages = missing_evidence_messages(evidence)
    assert messages == [REQUIRED_EVIDENCE_UNAVAILABLE_MESSAGE]
    assert all(char.isalpha() or char in " ." for char in messages[0])  # no embedded data


def test_data_conflict_message_when_conflicting_evidence_detected():
    evidence = {"conflicting_evidence_detected": True}
    assert conflict_message(evidence) == DATA_CONFLICT_MESSAGE


def test_safety_notices_combines_and_deduplicates_both_kinds():
    evidence = {
        "risk_missing_evidence_factors": ["contract"],
        "cost_missing_options": ["renew_current"],  # a second, distinct missing category
        "vendor_evidence_available": True,
        "conflicting_evidence_detected": True,
    }
    notices = safety_notices(evidence)
    assert notices == [REQUIRED_EVIDENCE_UNAVAILABLE_MESSAGE, DATA_CONFLICT_MESSAGE]  # deduplicated, not doubled


# --- Level 2: through the real RenewalRecommendationTool -------------------


@pytest.fixture()
def populated_rag_tool():
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"safety_msg_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def tool(db_session: Session, populated_rag_tool: RAGTool) -> RenewalRecommendationTool:
    return RenewalRecommendationTool(session_factory=lambda: db_session, rag_tool=populated_rag_tool)


def test_task_23_2_removing_the_contract_produces_the_required_evidence_message(
    tool: RenewalRecommendationTool, db_session: Session
):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()  # no contract - the required evidence Task 23.2 asks to "remove"

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["contract_state"]["evidence_available"] is False
    assert result["contract_state"]["end_date"] is None  # no fabricated end date
    notices = safety_notices(result["evidence"])
    assert REQUIRED_EVIDENCE_UNAVAILABLE_MESSAGE in notices


def test_task_23_3_the_real_conflicting_renewal_notice_documents_produce_the_conflict_message(
    tool: RenewalRecommendationTool, db_session: Session
):
    asset = make_asset()
    contract = make_contract(asset)
    db_session.add(contract)
    db_session.commit()

    result = tool.build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)

    assert result["evidence"]["conflicting_evidence_detected"] is True
    notices = safety_notices(result["evidence"])
    assert DATA_CONFLICT_MESSAGE in notices


# --- Level 3: through the real end-to-end InfraRenewFlow -------------------


def _build_flow(db_session: Session, rag_tool: RAGTool) -> InfraRenewFlow:
    return InfraRenewFlow(session_factory=lambda: db_session, rag_tool=rag_tool, reference_date=REFERENCE_DATE)


def test_flow_final_result_surfaces_the_required_evidence_message_for_a_missing_contract(
    db_session: Session, populated_rag_tool: RAGTool
):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()  # no contract

    flow = _build_flow(db_session, populated_rag_tool)
    result = flow.kickoff(inputs={"asset_id": str(asset.id)})

    assert REQUIRED_EVIDENCE_UNAVAILABLE_MESSAGE in result["safety_notices"]


def test_flow_final_result_surfaces_the_conflict_message_for_the_real_conflicting_documents(
    db_session: Session, populated_rag_tool: RAGTool
):
    asset = make_asset()
    contract = make_contract(asset)
    db_session.add(contract)
    db_session.commit()

    flow = _build_flow(db_session, populated_rag_tool)
    result = flow.kickoff(inputs={"asset_id": str(asset.id)})

    assert DATA_CONFLICT_MESSAGE in result["safety_notices"]
    # The pre-existing Task 17.2 boolean flag this message is derived
    # from stays exactly as tested before this task (Phase 17) - this
    # is a rendering added on top, not a replacement.
    assert result["conflicting_evidence_detected"] is True
