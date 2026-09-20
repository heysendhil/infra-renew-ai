"""RiskAssessmentTool (Task 12.1) - deterministic CrewAI tool.

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 12, Task 12.1: "Combine
Asset, Contract, Capacity, Lifecycle, Business Criticality, Renewal
Timing, Vendor State and Policy into structured risk factors. Do not
invent evidence."

Design decision: rather than re-implement database access, this Tool
COMPOSES the already-tested plain methods of Phases 5-11's Tools
(AssetInventoryTool, ContractTool, CapacityTool, RenewalMonitoringTool,
VendorTool, RAGTool), each opened against the same database session.
This mirrors `docs/architecture.md`'s Data Flow, where the Risk
Assessment Agent's step "combines 4-9" (the outputs of the
Contract/Renewal/Capacity/Vendor/Knowledge agents) - the Tool layer
performs that same combination deterministically, so the eventual
Agent (Task 12.1's Risk Analyst) reasons over one consolidated,
evidence-flagged payload instead of making six separate tool calls
itself.

IMPORTANT - a real, deliberately-handled dependency gap: there is no
`business_criticality` field anywhere in the schema (Master Task 2.2
never added one). `Asset.environment` (production / non_production /
staging / development / test / disaster_recovery) is used as the
real, honest proxy - "is this a production asset?" is a genuine,
stored fact, not an invented criticality score. This is documented
here exactly as the same kind of gap Phase 10 documented for Vendor.

"Policy" evidence queries RAGTool for renewal notice-period guidance -
the policy question most directly relevant to renewal risk timing,
and the one topic this knowledge base has a deliberately-conflicting
document pair for (Phase 11). A future phase could parameterize the
policy query by asset category/risk topic if broader retrieval is
needed; this phase does not invent that scope.

Phase 27 addition: the "capacity" factor also deterministically calls
`ExternalStoragePlatformTool` (a real MCP client connection - see that
module and `backend/mcp_servers/storage_platform_server.py`) for any
asset with a `serial_number` the external platform recognizes, and
flags `external_conflict_detected=True` when the external platform's
reported utilization disagrees with this project's own internal
figure by more than `EXTERNAL_UTILIZATION_CONFLICT_THRESHOLD_PERCENT`.
This is this project's first external-system evidence source - never
trusted over the internal figure, only cross-checked against it, and
surfaced through the exact same `conflicting_evidence_detected` /
"Data conflict detected. Human validation required." path Phase 23.3
already established for the (internal) conflicting-policy-document
case - no new message format invented.
"""

import uuid
from collections.abc import Callable
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, PrivateAttr
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.tools.asset_inventory_tool import AssetInventoryTool
from app.tools.capacity_tool import CapacityTool
from app.tools.contract_tool import ContractTool
from app.tools.external_storage_platform_tool import ExternalStoragePlatformTool
from app.tools.rag_tool import RAGTool
from app.tools.renewal_monitoring_tool import RenewalMonitoringTool
from app.tools.vendor_tool import VendorTool

try:
    from crewai.tools import BaseTool
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to use RiskAssessmentTool (Phase 12, Task 12.1).") from exc

# A design decision, not a master-file requirement: the utilization
# percentage above which capacity is treated as a high-risk factor.
HIGH_UTILIZATION_THRESHOLD_PERCENT = 85.0

# A design decision, not a master-file requirement: how far the external
# storage platform's reported utilization must diverge from this
# project's own internal figure before it is flagged as a genuine
# conflict (vs. ordinary measurement/timing noise between two real,
# independent sources).
EXTERNAL_UTILIZATION_CONFLICT_THRESHOLD_PERCENT = 10.0

POLICY_QUERY = "minimum notice period required before contract renewal deadline"


class RiskAssessmentToolInput(BaseModel):
    operation: Literal["assess_risk"] = "assess_risk"
    asset_id: str = Field(description="Asset UUID to assess risk for.")
    reference_date: str | None = Field(
        default=None, description="ISO date to compute renewal timing against; defaults to today if omitted."
    )


def _parse_uuid(raw: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(raw))
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError(f"invalid asset_id: {raw!r} is not a valid UUID") from exc


class RiskAssessmentTool(BaseTool):
    """Deterministic CrewAI tool combining Asset/Contract/Capacity/Lifecycle/
    Business-Criticality/Renewal-Timing/Vendor-State/Policy evidence into
    one structured, evidence-flagged risk-factor payload. Never invents
    evidence - each factor honestly reports evidence_available."""

    name: str = "RiskAssessmentTool"
    description: str = (
        "Combine Asset, Contract, Capacity, Lifecycle, Business Criticality, Renewal Timing, "
        "Vendor State and Policy evidence for one asset into structured risk factors. "
        "Operation: assess_risk(asset_id). Never fabricates a missing factor - each is "
        "explicitly flagged evidence_available=False when the underlying data doesn't exist."
    )
    args_schema: type[BaseModel] = RiskAssessmentToolInput

    _session_factory: Callable[[], Session] = PrivateAttr()
    _asset_tool: AssetInventoryTool = PrivateAttr()
    _contract_tool: ContractTool = PrivateAttr()
    _capacity_tool: CapacityTool = PrivateAttr()
    _renewal_tool: RenewalMonitoringTool = PrivateAttr()
    _vendor_tool: VendorTool = PrivateAttr()
    _rag_tool: RAGTool = PrivateAttr()
    _external_storage_tool: ExternalStoragePlatformTool = PrivateAttr()

    def __init__(
        self,
        session_factory: Callable[[], Session] = SessionLocal,
        rag_tool: RAGTool | None = None,
        external_storage_tool: ExternalStoragePlatformTool | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self._session_factory = session_factory
        self._asset_tool = AssetInventoryTool(session_factory=session_factory)
        self._contract_tool = ContractTool(session_factory=session_factory)
        self._capacity_tool = CapacityTool(session_factory=session_factory)
        self._renewal_tool = RenewalMonitoringTool(session_factory=session_factory)
        self._vendor_tool = VendorTool(session_factory=session_factory)
        self._rag_tool = rag_tool if rag_tool is not None else RAGTool()
        self._external_storage_tool = external_storage_tool if external_storage_tool is not None else ExternalStoragePlatformTool()

    def assess_risk(self, db: Session, asset_id: uuid.UUID, reference_date: date | None = None) -> dict | None:
        asset = self._asset_tool.get_asset_details(db, asset_id)
        if asset is None:
            return None

        factors = {
            "asset_context": self._asset_context_factor(asset),
            "business_criticality": self._business_criticality_factor(asset),
            "lifecycle": self._lifecycle_factor(db, asset_id, asset),
            "capacity": self._capacity_factor(db, asset_id, asset.get("serial_number")),
            "contract": self._contract_factor(db, asset_id),
            "renewal_timing": self._renewal_timing_factor(db, asset_id, reference_date or date.today()),
            "vendor_state": self._vendor_state_factor(db, asset["vendor"]),
            "policy": self._policy_factor(),
        }
        missing_evidence_factors = sorted(
            name for name, factor in factors.items() if factor.get("evidence_available") is False
        )

        return {
            "asset_id": str(asset_id),
            "found": True,
            "risk_factors": factors,
            "missing_evidence_factors": missing_evidence_factors,
        }

    # --- Individual factor builders (each honestly evidence-flagged) ---

    def _asset_context_factor(self, asset: dict) -> dict:
        return {
            "category": asset["category"],
            "vendor": asset["vendor"],
            "environment": asset["environment"],
            "evidence_available": True,
        }

    def _business_criticality_factor(self, asset: dict) -> dict:
        return {
            "environment": asset["environment"],
            "is_production": asset["environment"] == "production",
            "evidence_available": True,
            "note": (
                "No dedicated business_criticality field exists in the schema; "
                "Asset.environment is used as the real, honest proxy."
            ),
        }

    def _lifecycle_factor(self, db: Session, asset_id: uuid.UUID, asset: dict) -> dict:
        eol = self._vendor_tool.get_eol(db, asset_id)
        return {
            "lifecycle_status": asset["lifecycle_status"],
            "is_end_of_life": eol["is_end_of_life"] if eol else None,
            "eol_date_evidence_available": eol["eol_date_evidence_available"] if eol else False,
            "evidence_available": True,
        }

    def _capacity_factor(self, db: Session, asset_id: uuid.UUID, serial_number: str | None) -> dict:
        utilization = self._capacity_tool.get_utilization(db, asset_id)
        internal_evidence_available = utilization is not None and utilization["evidence_available"]
        internal_pct = utilization["utilization_percent"] if internal_evidence_available else None

        external = self._external_storage_platform_factor(serial_number)
        external_conflict_detected = (
            internal_pct is not None
            and external["evidence_available"]
            and abs(internal_pct - external["utilization_percent"]) > EXTERNAL_UTILIZATION_CONFLICT_THRESHOLD_PERCENT
        )

        if not internal_evidence_available:
            return {
                "utilization_percent": None,
                "is_high_utilization": None,
                "evidence_available": False,
                "external_storage_platform": external,
                "external_conflict_detected": external_conflict_detected,
            }
        return {
            "utilization_percent": internal_pct,
            "is_high_utilization": internal_pct >= HIGH_UTILIZATION_THRESHOLD_PERCENT,
            "evidence_available": True,
            "external_storage_platform": external,
            "external_conflict_detected": external_conflict_detected,
        }

    def _external_storage_platform_factor(self, serial_number: str | None) -> dict:
        """Phase 27: a real, deterministic MCP client call - see
        `app/tools/external_storage_platform_tool.py`. Never invents a
        value: no serial number, no platform record, or a genuine
        connection failure all honestly report `evidence_available:
        False`, exactly like every other factor in this Tool."""
        if not serial_number:
            return {"evidence_available": False, "utilization_percent": None}
        result = self._external_storage_tool._run(serial_number=serial_number)
        if not result.get("evidence_available"):
            return {"evidence_available": False, "utilization_percent": None}
        return {
            "evidence_available": True,
            "vendor": result.get("vendor"),
            "utilization_percent": result.get("utilization_percent"),
        }

    def _contract_factor(self, db: Session, asset_id: uuid.UUID) -> dict:
        contracts = self._contract_tool.search_contracts(db, asset_id=asset_id)
        if not contracts:
            return {"contract_count": 0, "primary_contract": None, "evidence_available": False}
        primary = contracts[0]
        return {
            "contract_count": len(contracts),
            "primary_contract": {
                "contract_id": primary["id"],
                "status": primary["status"],
                "end_date": primary["end_date"],
                "auto_renewal": primary["auto_renewal"],
            },
            "evidence_available": True,
        }

    def _renewal_timing_factor(self, db: Session, asset_id: uuid.UUID, reference_date: date) -> dict:
        contracts = self._contract_tool.search_contracts(db, asset_id=asset_id)
        if not contracts:
            return {"renewal_window": None, "days_to_expiry": None, "evidence_available": False}
        contract_id = _parse_uuid(contracts[0]["id"])
        window = self._renewal_tool.renewal_window(db, contract_id, reference_date)
        if window is None or not window["evidence_available"]:
            return {"renewal_window": None, "days_to_expiry": None, "evidence_available": False}
        return {
            "renewal_window": window["renewal_window"],
            "days_to_expiry": window["days_to_expiry"],
            "evidence_available": True,
        }

    def _vendor_state_factor(self, db: Session, vendor_name: str) -> dict:
        lifecycle = self._vendor_tool.get_vendor_lifecycle(db, vendor_name)
        return {
            "vendor_name": vendor_name,
            "lifecycle_status_breakdown": lifecycle["lifecycle_status_breakdown"],
            "evidence_available": lifecycle["evidence_available"],
        }

    def _policy_factor(self) -> dict:
        hits = self._rag_tool.search_knowledge(POLICY_QUERY, n_results=3)
        document_ids = sorted({hit["document_id"] for hit in hits})
        return {
            "query": POLICY_QUERY,
            "sources": document_ids,
            "evidence_available": len(hits) > 0,
            "multiple_sources_conflict_possible": len(document_ids) > 1,
        }

    # --- CrewAI invocation entrypoint ---

    def _run(self, **kwargs) -> dict:
        try:
            parsed = RiskAssessmentToolInput.model_validate(kwargs)
        except Exception as exc:
            return {"error": f"invalid input: {exc}"}

        try:
            asset_id = _parse_uuid(parsed.asset_id)
        except ValueError as exc:
            return {"error": str(exc)}

        reference_date = date.fromisoformat(parsed.reference_date) if parsed.reference_date else None

        db = self._session_factory()
        try:
            result = self.assess_risk(db, asset_id, reference_date)
            if result is None:
                return {"found": False, "asset_id": parsed.asset_id}
            return result
        except Exception as exc:  # controlled error, never fabricated data
            return {"error": f"unexpected error: {exc}"}
        finally:
            db.close()
