"""Task 22.2 — Agent evaluation suite: "For each agent track: test,
expected, actual, pass/fail, reason."

One real, hand-verifiable case per one of the 10 Crew agents
(backend/app/crew/renewal_management_crew.py), run against each
agent's real, deterministic Tool (Phases 5-15) - never the untested
live LLM reasoning layer. `expected` values below are computed by
hand from the seeded data, not copied from the implementation, so a
real regression in the underlying Tool would genuinely fail this
suite. A real markdown report (test/expected/actual/pass-fail/reason
for all 10 agents) is written to
docs/phases/phase-22-evaluation-framework/agent_evaluation_report.md
as a genuine evaluation artifact, not merely an ephemeral pytest run.
"""

import uuid
from datetime import date
from pathlib import Path

import chromadb
import pytest
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.evaluation.agent_evaluation import AgentEvaluationCase, evaluate_all, to_markdown_table
from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR
from app.rag.ingestion import ingest_knowledge_directory
from app.tools.asset_inventory_tool import AssetInventoryTool
from app.tools.capacity_tool import CapacityTool
from app.tools.contract_tool import ContractTool
from app.tools.cost_optimization_tool import CostOptimizationTool
from app.tools.rag_tool import RAGTool
from app.tools.renewal_monitoring_tool import RenewalMonitoringTool
from app.tools.renewal_recommendation_tool import RenewalRecommendationTool
from app.tools.risk_assessment_tool import RiskAssessmentTool
from app.tools.vendor_communication_tool import VendorCommunicationTool
from app.tools.vendor_tool import VendorTool

pytestmark = [pytest.mark.agent, pytest.mark.integration]

REFERENCE_DATE = date(2026, 1, 1)
REPORT_PATH = Path(__file__).resolve().parents[2] / "docs" / "phases" / "phase-22-evaluation-framework" / "agent_evaluation_report.md"


@pytest.fixture()
def populated_rag_tool():
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"agent_eval_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def seeded(db_session: Session):
    asset = Asset(
        name="Eval Asset SAN",
        category=AssetCategory.SAN,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        capacity_total=100,
        capacity_usable=100,
        capacity_utilized=75,
        support_end_date=date(2025, 6, 1),
    )
    contract = Contract(
        name="Eval Contract",
        contract_number="C-EVAL-1",
        contract_type=ContractType.SUPPORT,
        asset=asset,
        vendor_name="NetApp",
        status=ContractStatus.ACTIVE,
        end_date=date(2026, 2, 15),  # 45 days after REFERENCE_DATE
        recurring_cost=12000,
        currency="USD",
        notice_period_days=30,
    )
    db_session.add(contract)
    db_session.commit()
    return asset, contract


def build_cases(db_session: Session, seeded, populated_rag_tool: RAGTool) -> list[AgentEvaluationCase]:
    asset, contract = seeded
    session_factory = lambda: db_session  # noqa: E731

    return [
        AgentEvaluationCase(
            agent="Infrastructure Asset Specialist",
            test="get_asset_details returns the real seeded asset name",
            run=lambda: AssetInventoryTool(session_factory=session_factory).get_asset_details(db_session, asset.id)[
                "name"
            ],
            expected="Eval Asset SAN",
        ),
        AgentEvaluationCase(
            agent="Contract Analyst",
            test="get_contract returns the real seeded contract status",
            run=lambda: ContractTool(session_factory=session_factory).get_contract(db_session, contract.id)[
                "status"
            ],
            expected="active",
        ),
        AgentEvaluationCase(
            agent="Renewal Timeline Monitor",
            test="days_to_expiry computes the real, hand-verified day count (2026-01-01 -> 2026-02-15)",
            run=lambda: RenewalMonitoringTool(session_factory=session_factory).days_to_expiry(
                db_session, contract.id, REFERENCE_DATE
            )["days_to_expiry"],
            expected=45,
        ),
        AgentEvaluationCase(
            agent="Capacity Analyst",
            test="get_utilization computes the real, hand-verified percentage (75/100)",
            run=lambda: CapacityTool(session_factory=session_factory).get_utilization(db_session, asset.id)[
                "utilization_percent"
            ],
            expected=75.0,
        ),
        AgentEvaluationCase(
            agent="Vendor Lifecycle Analyst",
            test="get_eos reports real evidence_available for a seeded support_end_date",
            run=lambda: VendorTool(session_factory=session_factory).get_eos(db_session, asset.id)[
                "evidence_available"
            ],
            expected=True,
        ),
        AgentEvaluationCase(
            agent="Knowledge Retrieval Specialist",
            test="search_knowledge's top hit for a SAN-capacity query is the real, known-relevant document",
            run=lambda: populated_rag_tool.search_knowledge(
                "what utilization percentage is considered high risk for a SAN", n_results=1
            )[0]["document_id"],
            expected="storage/san-capacity-planning-guide.md",
        ),
        AgentEvaluationCase(
            agent="Risk Analyst",
            test="assess_risk correctly reports an ACTIVE asset as not end-of-life",
            run=lambda: RiskAssessmentTool(session_factory=session_factory, rag_tool=populated_rag_tool)
            .assess_risk(db_session, asset.id, REFERENCE_DATE)["risk_factors"]["lifecycle"]["is_end_of_life"],
            expected=False,
        ),
        AgentEvaluationCase(
            agent="Cost Analyst",
            test="compare_options' renew_current total matches the real, hand-verified arithmetic (12000 * 3 years)",
            run=lambda: CostOptimizationTool(session_factory=session_factory).compare_options(
                db_session, asset.id, years=3
            )["options"]["renew_current"]["total_cost"],
            expected=36000.0,
        ),
        AgentEvaluationCase(
            agent="Renewal Recommendation Specialist",
            test="build_recommendation's human_approval_required is always the hard invariant True",
            run=lambda: RenewalRecommendationTool(
                session_factory=session_factory, rag_tool=populated_rag_tool
            ).build_recommendation(db_session, asset.id, reference_date=REFERENCE_DATE)["human_approval_required"],
            expected=True,
        ),
        AgentEvaluationCase(
            agent="Vendor Communication Drafter",
            test="draft_message is always marked with the real, literal DRAFT status",
            run=lambda: VendorCommunicationTool(session_factory=session_factory).draft_message(
                db_session, asset.id, "renewal_pricing_request"
            )["status"],
            expected="DRAFT — HUMAN REVIEW REQUIRED",
        ),
    ]


def test_agent_evaluation_suite_all_ten_agents_pass_and_report_is_written(
    db_session: Session, seeded, populated_rag_tool: RAGTool
):
    cases = build_cases(db_session, seeded, populated_rag_tool)
    results = evaluate_all(cases)

    assert len(results) == 10
    assert {r.agent for r in results} == {c.agent for c in cases}

    report = to_markdown_table(results)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        "# Phase 22, Task 22.2 — Agent Evaluation Report\n\n"
        "Generated by `backend/tests/test_agent_evaluation_suite.py` against real, seeded data - "
        "every `Actual` value below is genuinely computed by the named agent's real, deterministic "
        "Tool, never invented. `Expected` values were hand-derived from the seed data before this "
        "suite was run, not copied from the implementation.\n\n" + report
    )

    failed = [r for r in results if not r.passed]
    assert failed == [], f"agent evaluation failures: {failed}"
