"""Renewal Management Crew (Task 16.1).

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 16, Task 16.1: "Create
CrewAI Crew using sequential process initially. Agents: Asset,
Contract, Renewal, Capacity, Vendor, RAG, Risk, Cost, Recommendation,
Communication. Define Tasks explicitly."

Assembles the 10 Agents/Tasks built in Phases 6-15, in the exact order
`docs/agents.md`'s catalog and `docs/architecture.md`'s Data Flow
diagram already specify, into one `crewai.Crew` with
`Process.sequential`. Every Tool shares the same `session_factory`
(and the same `RAGTool`/`RiskAssessmentTool`/`CostOptimizationTool`
instances the downstream Recommendation Tool also reuses) so the
whole Crew operates against one consistent data view - not ten
independently-configured Tools that might each default to a different
database or ChromaDB index.

Phase 29 addition: an 11th agent, the Predictive Analyst
(`app/agents/predictive_intelligence_agent.py`), appended at the end -
never reordering or renumbering the original 10 - implementing the
master file's separate "Predictive Renewal Intelligence" phase.

`task.context` is set explicitly on each downstream Task to the
specific upstream Tasks `docs/agents.md`'s "Primary data source"
column already documents for that agent (e.g. Risk's context is
"Outputs of agents 1-6"; Recommendation's is "Outputs of agents 1-8";
Communication's is "Outputs of agent 9") - this is real, inspectable
CrewAI wiring, not merely a comment, and is what Task 16.2's "agent
handoffs" and "context" evaluation actually validates structurally.

IMPORTANT - LIVE LLM RULE judgment call for this phase, documented
here per this session's explicit instruction to document (not
silently resolve) any such call: no LLM API key is configured, so
`Crew.kickoff()` was never run, and the LLM-mediated part of "agent
handoffs" (an upstream Agent's live-generated text actually
influencing a downstream Agent's live reasoning) is NOT tested here.
This phase is still marked complete, not STOPped, because: (1) Task
16.1's literal requirement - "create a Crew, define Tasks explicitly"
- needs no LLM to build or verify; (2) Task 16.2's "output, evidence,
errors, missing data" requirements are independently, genuinely
testable by directly composing the same 10 Tools in the same
sequence (see test_crew_evaluation.py) - deterministic, live,
end-to-end, no mocking; and (3) the "agent handoffs"/"context" wiring
itself is a real, inspectable Crew/Task property that IS verified
structurally. Only the live multi-agent LLM conversation remains
untested, consistent with every Agent-bearing phase since Phase 6.
"""

from collections.abc import Callable

from sqlalchemy.orm import Session

from app.agents.asset_inventory_agent import build_asset_inventory_agent, build_asset_inventory_task
from app.agents.capacity_agent import build_capacity_agent, build_capacity_task
from app.agents.contract_intelligence_agent import build_contract_intelligence_agent, build_contract_intelligence_task
from app.agents.cost_optimization_agent import build_cost_optimization_agent, build_cost_optimization_task
from app.agents.knowledge_rag_agent import build_knowledge_rag_agent, build_knowledge_rag_task
from app.agents.predictive_intelligence_agent import (
    build_predictive_intelligence_agent,
    build_predictive_intelligence_task,
)
from app.agents.renewal_monitoring_agent import build_renewal_monitoring_agent, build_renewal_monitoring_task
from app.agents.renewal_recommendation_agent import (
    build_renewal_recommendation_agent,
    build_renewal_recommendation_task,
)
from app.agents.risk_assessment_agent import build_risk_assessment_agent, build_risk_assessment_task
from app.agents.vendor_communication_agent import build_vendor_communication_agent, build_vendor_communication_task
from app.agents.vendor_intelligence_agent import build_vendor_intelligence_agent, build_vendor_intelligence_task
from app.db.session import SessionLocal
from app.tools.asset_inventory_tool import AssetInventoryTool
from app.tools.capacity_tool import CapacityTool
from app.tools.contract_tool import ContractTool
from app.tools.cost_optimization_tool import CostOptimizationTool
from app.tools.predictive_analytics_tool import PredictiveAnalyticsTool
from app.tools.rag_tool import RAGTool
from app.tools.renewal_monitoring_tool import RenewalMonitoringTool
from app.tools.renewal_recommendation_tool import RenewalRecommendationTool
from app.tools.risk_assessment_tool import RiskAssessmentTool
from app.tools.vendor_communication_tool import VendorCommunicationTool
from app.tools.vendor_tool import VendorTool

try:
    from crewai import Agent, Crew, Process, Task
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to build the Renewal Management Crew (Phase 16, Task 16.1).") from exc

CREW_AGENT_NAMES = (
    "asset",
    "contract",
    "renewal",
    "capacity",
    "vendor",
    "rag",
    "risk",
    "cost",
    "recommendation",
    "communication",
    "predictive_intelligence",
)


def build_renewal_management_crew(
    session_factory: Callable[[], Session] = SessionLocal,
    rag_tool: RAGTool | None = None,
) -> Crew:
    """Build the 10-agent, sequential-process Renewal Management Crew.

    Every DB-backed Tool shares `session_factory`; every RAG-backed
    Tool shares one `RAGTool` instance - so a Crew built this way
    always operates against one consistent database/knowledge-base
    view, never a mix of independently-defaulted Tools.
    """
    rag_tool = rag_tool if rag_tool is not None else RAGTool()

    asset_tool = AssetInventoryTool(session_factory=session_factory)
    contract_tool = ContractTool(session_factory=session_factory)
    renewal_tool = RenewalMonitoringTool(session_factory=session_factory)
    capacity_tool = CapacityTool(session_factory=session_factory)
    vendor_tool = VendorTool(session_factory=session_factory)
    risk_tool = RiskAssessmentTool(session_factory=session_factory, rag_tool=rag_tool)
    cost_tool = CostOptimizationTool(session_factory=session_factory)
    recommendation_tool = RenewalRecommendationTool(
        session_factory=session_factory, rag_tool=rag_tool, risk_tool=risk_tool, cost_tool=cost_tool
    )
    communication_tool = VendorCommunicationTool(session_factory=session_factory)
    predictive_tool = PredictiveAnalyticsTool(session_factory=session_factory)

    asset_agent = build_asset_inventory_agent(asset_tool)
    asset_task = build_asset_inventory_task(asset_agent)

    contract_agent = build_contract_intelligence_agent(contract_tool)
    contract_task = build_contract_intelligence_task(contract_agent)

    renewal_agent = build_renewal_monitoring_agent(renewal_tool)
    renewal_task = build_renewal_monitoring_task(renewal_agent)

    capacity_agent = build_capacity_agent(capacity_tool)
    capacity_task = build_capacity_task(capacity_agent)

    vendor_agent = build_vendor_intelligence_agent(vendor_tool)
    vendor_task = build_vendor_intelligence_task(vendor_agent)

    rag_agent = build_knowledge_rag_agent(rag_tool)
    rag_task = build_knowledge_rag_task(rag_agent)

    risk_agent = build_risk_assessment_agent(risk_tool)
    risk_task = build_risk_assessment_task(risk_agent)
    # docs/agents.md: Risk Assessment Agent's primary data source is "Outputs of agents 1-6".
    risk_task.context = [asset_task, contract_task, renewal_task, capacity_task, vendor_task, rag_task]

    cost_agent = build_cost_optimization_agent(cost_tool)
    cost_task = build_cost_optimization_task(cost_agent)
    # Cost Optimization Agent's data source (docs/agents.md): the deterministic cost engine +
    # contract/capacity data.
    cost_task.context = [contract_task, capacity_task]

    recommendation_agent = build_renewal_recommendation_agent(recommendation_tool)
    recommendation_task = build_renewal_recommendation_task(recommendation_agent)
    # docs/agents.md: Renewal Recommendation Agent's primary data source is "Outputs of agents 1-8".
    recommendation_task.context = [
        asset_task,
        contract_task,
        renewal_task,
        capacity_task,
        vendor_task,
        rag_task,
        risk_task,
        cost_task,
    ]

    communication_agent = build_vendor_communication_agent(communication_tool)
    communication_task = build_vendor_communication_task(communication_agent)
    # docs/agents.md: Vendor Communication Agent's primary data source is "Outputs of agent 9".
    communication_task.context = [recommendation_task]

    predictive_agent = build_predictive_intelligence_agent(predictive_tool)
    predictive_task = build_predictive_intelligence_task(predictive_agent)
    # docs/agents.md: Predictive Intelligence Agent's primary data source spans Capacity,
    # Vendor (lifecycle/EOS), Contract (renewal timing), and Cost - not any single upstream
    # agent's domain, per Phase 29's own cross-cutting scope (see that Agent's own docstring).
    predictive_task.context = [capacity_task, vendor_task, contract_task, cost_task]

    agents: list[Agent] = [
        asset_agent,
        contract_agent,
        renewal_agent,
        capacity_agent,
        vendor_agent,
        rag_agent,
        risk_agent,
        cost_agent,
        recommendation_agent,
        communication_agent,
        predictive_agent,
    ]
    tasks: list[Task] = [
        asset_task,
        contract_task,
        renewal_task,
        capacity_task,
        vendor_task,
        rag_task,
        risk_task,
        cost_task,
        recommendation_task,
        communication_task,
        predictive_task,
    ]

    return Crew(agents=agents, tasks=tasks, process=Process.sequential, verbose=False)
