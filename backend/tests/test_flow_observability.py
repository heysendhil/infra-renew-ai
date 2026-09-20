"""Tests for InfraRenewFlow's observability instrumentation (Phase 21).

Confirms `investigation_id` flows through to the final result, one
structured log line is emitted per Crew agent using the same real,
CrewAI-execution-order-grounded inference Phase 20's frontend
visualization already established, and the real crew.kickoff() span
genuinely records ERROR status with the real exception - never a
fabricated LLM trace.
"""

import io
import json
import uuid
from datetime import date

import chromadb
import pytest
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode
from sqlalchemy.orm import Session

from app.db.models import Asset, AssetCategory, Contract, ContractStatus, ContractType, Environment, LifecycleStatus
from app.flow.infra_renew_flow import CREW_AGENT_ROLES, InfraRenewFlow
from app.observability.logging_config import configure_logging
from app.observability.tracing import configure_tracing
from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR
from app.rag.ingestion import ingest_knowledge_directory
from app.tools.rag_tool import RAGTool

# Phase 22, Task 22.1: module-level test-category marker(s), one of
# unit/integration/agent/crew/flow/api/e2e/live_llm/security (see
# pyproject.toml's [tool.pytest.ini_options] markers list and
# docs/phases/phase-22-evaluation-framework/understanding.md for what
# each category means and why this file was classified this way).
pytestmark = [pytest.mark.flow, pytest.mark.live_llm]


REFERENCE_DATE = date(2026, 1, 1)


def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Observed Asset",
        category=AssetCategory.SAN,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


def make_contract(asset: Asset, **overrides) -> Contract:
    defaults = dict(
        name="Observed Contract",
        contract_type=ContractType.SUPPORT,
        asset=asset,
        vendor_name="NetApp",
        status=ContractStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Contract(**defaults)


def seed(db_session: Session, *objs) -> None:
    db_session.add_all(objs)
    db_session.commit()


@pytest.fixture()
def populated_rag_tool():
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"flow_obs_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def log_stream():
    stream = io.StringIO()
    configure_logging(stream=stream)
    yield stream


@pytest.fixture()
def span_exporter():
    exporter = InMemorySpanExporter()
    configure_tracing(exporter=exporter)
    yield exporter


def _log_records(stream: io.StringIO) -> list[dict]:
    return [json.loads(line) for line in stream.getvalue().splitlines() if line.strip()]


def test_investigation_id_flows_through_to_the_final_result(
    db_session: Session, populated_rag_tool: RAGTool
):
    asset = make_asset()
    seed(db_session, asset)
    investigation_id = str(uuid.uuid4())

    flow = InfraRenewFlow(session_factory=lambda: db_session, rag_tool=populated_rag_tool, reference_date=REFERENCE_DATE)
    result = flow.kickoff(inputs={"investigation_id": investigation_id, "asset_id": str(asset.id)})

    assert result["investigation_id"] == investigation_id


def test_every_flow_step_emits_a_structured_log_line_with_the_investigation_id(
    db_session: Session, populated_rag_tool: RAGTool, log_stream: io.StringIO
):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 6, 1), recurring_cost=5000)
    seed(db_session, contract)
    investigation_id = str(uuid.uuid4())

    flow = InfraRenewFlow(session_factory=lambda: db_session, rag_tool=populated_rag_tool, reference_date=REFERENCE_DATE)
    flow.kickoff(inputs={"investigation_id": investigation_id, "asset_id": str(asset.id)})

    records = _log_records(log_stream)
    step_records = [r for r in records if r["message"].startswith("flow step:")]
    step_names = {r["task"] for r in step_records}
    assert step_names == {
        "receive_request",
        "validate_input",
        "load_data",
        "run_crew",
        "validate_evidence",
        "generate_final_result",
        "human_approval_boundary",
    }
    assert all(r["investigation_id"] == investigation_id for r in step_records)
    assert all(r["status"] == "completed" for r in step_records)  # the Flow itself never raises


def test_agent_status_logged_for_all_eleven_agents_matching_the_real_crew_sequence(
    db_session: Session, populated_rag_tool: RAGTool, log_stream: io.StringIO
):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 6, 1), recurring_cost=5000)
    seed(db_session, contract)
    investigation_id = str(uuid.uuid4())

    flow = InfraRenewFlow(session_factory=lambda: db_session, rag_tool=populated_rag_tool, reference_date=REFERENCE_DATE)
    result = flow.kickoff(inputs={"investigation_id": investigation_id, "asset_id": str(asset.id)})

    records = _log_records(log_stream)
    agent_records = [r for r in records if r["task"] == "crew_execution"]
    # Phase 29: an 11th agent, the Predictive Analyst, appended at the
    # end of the real Crew sequence - the original 10 are unchanged.
    assert len(agent_records) == len(CREW_AGENT_ROLES) == 11
    assert [r["agent"] for r in agent_records] == list(CREW_AGENT_ROLES)

    # In this environment the real Crew always fails (no LLM API key) -
    # exactly agent 1 "failed" (with the real error), agents 2-11
    # "pending" (never reached) - the same honest inference Phase 20's
    # frontend visualization already established.
    assert result["crew_execution_failed"] is True
    assert agent_records[0]["status"] == "failed"
    assert agent_records[0]["error"] == result["crew_error"]
    assert all(r["status"] == "pending" for r in agent_records[1:])


def test_tool_execution_logged_for_the_deterministic_fallback_tools(
    db_session: Session, populated_rag_tool: RAGTool, log_stream: io.StringIO
):
    asset = make_asset()
    contract = make_contract(asset, end_date=date(2026, 6, 1), recurring_cost=5000)
    seed(db_session, contract)

    flow = InfraRenewFlow(session_factory=lambda: db_session, rag_tool=populated_rag_tool, reference_date=REFERENCE_DATE)
    flow.kickoff(inputs={"investigation_id": str(uuid.uuid4()), "asset_id": str(asset.id)})

    records = _log_records(log_stream)
    tool_records = {r["task"]: r for r in records if r["message"].startswith("tool execution:")}
    assert "build_recommendation" in tool_records
    assert "draft_message" in tool_records
    assert tool_records["build_recommendation"]["agent"] == "Renewal Recommendation Specialist"
    assert tool_records["build_recommendation"]["status"] == "completed"
    assert tool_records["build_recommendation"]["duration_ms"] >= 0


def test_crew_kickoff_span_genuinely_records_error_status_not_fabricated_success(
    db_session: Session, populated_rag_tool: RAGTool, span_exporter: InMemorySpanExporter
):
    asset = make_asset()
    seed(db_session, asset)

    flow = InfraRenewFlow(session_factory=lambda: db_session, rag_tool=populated_rag_tool, reference_date=REFERENCE_DATE)
    result = flow.kickoff(inputs={"investigation_id": str(uuid.uuid4()), "asset_id": str(asset.id)})

    spans = {span.name: span for span in span_exporter.get_finished_spans()}
    assert "crew.kickoff" in spans
    assert spans["crew.kickoff"].status.status_code == StatusCode.ERROR
    assert "OPENAI_API_KEY" in spans["crew.kickoff"].status.description
    assert result["crew_execution_failed"] is True
    # Task 22.1: the real, reproducible failure in this environment (no
    # LLM API key configured at all) is a local, pre-network-call
    # problem - correctly classified "application_error", never
    # "external_quota_error" (that classification is reserved for a
    # real openai.RateLimitError, which requires an actual configured-
    # but-exhausted key - never observed in this environment).
    assert result["crew_failure_category"] == "application_error"


def test_flow_step_spans_cover_all_seven_named_steps(
    db_session: Session, populated_rag_tool: RAGTool, span_exporter: InMemorySpanExporter
):
    asset = make_asset()
    seed(db_session, asset)

    flow = InfraRenewFlow(session_factory=lambda: db_session, rag_tool=populated_rag_tool, reference_date=REFERENCE_DATE)
    flow.kickoff(inputs={"investigation_id": str(uuid.uuid4()), "asset_id": str(asset.id)})

    span_names = {span.name for span in span_exporter.get_finished_spans()}
    for step in (
        "flow.receive_request",
        "flow.validate_input",
        "flow.load_data",
        "flow.run_crew",
        "flow.validate_evidence",
        "flow.generate_final_result",
        "flow.human_approval_boundary",
    ):
        assert step in span_names


def test_early_stop_never_logs_per_agent_status(
    db_session: Session, populated_rag_tool: RAGTool, log_stream: io.StringIO
):
    # An asset that doesn't exist halts at load_data before the Crew is
    # ever built - confirms no fabricated per-agent status is logged
    # for work that never happened.
    flow = InfraRenewFlow(session_factory=lambda: db_session, rag_tool=populated_rag_tool, reference_date=REFERENCE_DATE)
    flow.kickoff(inputs={"investigation_id": str(uuid.uuid4()), "asset_id": str(uuid.uuid4())})

    records = _log_records(log_stream)
    agent_records = [r for r in records if r["task"] == "crew_execution"]
    assert agent_records == []
