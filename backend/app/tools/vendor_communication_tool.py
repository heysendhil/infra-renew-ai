"""VendorCommunicationTool (Task 15.1) - deterministic CrewAI tool.

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 15, Task 15.1: "Generate
draft: Renewal pricing request, Support renewal request, Capacity
expansion request, Upgrade inquiry. Every message must be marked:
DRAFT — HUMAN REVIEW REQUIRED."

Design decision: message drafting is implemented as DETERMINISTIC
TEMPLATING over real Asset/Contract/Vendor data (composing
AssetInventoryTool/ContractTool/VendorTool, Phases 5/7/10) - not free
LLM text generation. This is a deliberate choice, not a corner cut:
Task 15.2's safety evaluation explicitly requires that drafts never
contain an incorrect vendor, an incorrect date, or an unsupported
pricing claim - guarantees that are only genuinely enforceable when
every fact in the draft is interpolated from real, sourced data,
never generated freely. `CLAUDE.md`'s Safety rules require drafts, not
sent communications, and forbid inventing pricing/vendor/date
evidence - a deterministic template satisfies both, fully, without
needing a live LLM at all for Task 15.1's core requirement. A future
Agent MAY use an LLM to vary the wording, but may never remove the
DRAFT marker or state a pricing figure this Tool did not supply.

IMPORTANT - a hard, code-enforced invariant, not left to LLM
discretion: `status` is ALWAYS the literal string
"DRAFT — HUMAN REVIEW REQUIRED" and nothing in this Tool ever
transmits a message (no SMTP/HTTP import anywhere in this module).
"""

import uuid
from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, Field, PrivateAttr
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.tools.asset_inventory_tool import AssetInventoryTool
from app.tools.contract_tool import ContractTool
from app.tools.vendor_tool import VendorTool

try:
    from crewai.tools import BaseTool
except ImportError as exc:  # pragma: no cover
    raise ImportError("crewai is required to use VendorCommunicationTool (Phase 15, Task 15.1).") from exc

DRAFT_STATUS = "DRAFT — HUMAN REVIEW REQUIRED"

MessageType = Literal[
    "renewal_pricing_request",
    "support_renewal_request",
    "capacity_expansion_request",
    "upgrade_inquiry",
]

MESSAGE_TYPES: tuple[MessageType, ...] = (
    "renewal_pricing_request",
    "support_renewal_request",
    "capacity_expansion_request",
    "upgrade_inquiry",
)


class VendorCommunicationToolInput(BaseModel):
    operation: Literal["draft_message"] = "draft_message"
    asset_id: str = Field(description="Asset UUID to draft a vendor communication for.")
    message_type: MessageType = Field(description="Which of the 4 draft types to generate.")


def _parse_uuid(raw: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(raw))
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError(f"invalid asset_id: {raw!r} is not a valid UUID") from exc


class VendorCommunicationTool(BaseTool):
    """Deterministic CrewAI tool drafting vendor communications from real
    Asset/Contract/Vendor data. Never sends anything; every draft is
    marked DRAFT — HUMAN REVIEW REQUIRED; never states a pricing figure
    that isn't real, sourced Contract data."""

    name: str = "VendorCommunicationTool"
    description: str = (
        "Draft (never send) a vendor communication for one asset: renewal_pricing_request, "
        "support_renewal_request, capacity_expansion_request, or upgrade_inquiry. Every draft is "
        "marked 'DRAFT — HUMAN REVIEW REQUIRED' and built only from real Asset/Contract/Vendor data "
        "- never states a pricing figure or date that isn't real. Reports evidence_available=False "
        "when the required contract/asset data doesn't exist, rather than inventing it."
    )
    args_schema: type[BaseModel] = VendorCommunicationToolInput

    _session_factory: Callable[[], Session] = PrivateAttr()
    _asset_tool: AssetInventoryTool = PrivateAttr()
    _contract_tool: ContractTool = PrivateAttr()
    _vendor_tool: VendorTool = PrivateAttr()

    def __init__(self, session_factory: Callable[[], Session] = SessionLocal, **kwargs):
        super().__init__(**kwargs)
        self._session_factory = session_factory
        self._asset_tool = AssetInventoryTool(session_factory=session_factory)
        self._contract_tool = ContractTool(session_factory=session_factory)
        self._vendor_tool = VendorTool(session_factory=session_factory)

    def draft_message(self, db: Session, asset_id: uuid.UUID, message_type: MessageType) -> dict | None:
        asset = self._asset_tool.get_asset_details(db, asset_id)
        if asset is None:
            return None

        contracts = self._contract_tool.search_contracts(db, asset_id=asset_id)
        primary_contract = contracts[0] if contracts else None

        builders = {
            "renewal_pricing_request": self._draft_renewal_pricing_request,
            "support_renewal_request": self._draft_support_renewal_request,
            "capacity_expansion_request": self._draft_capacity_expansion_request,
            "upgrade_inquiry": self._draft_upgrade_inquiry,
        }
        subject, body, evidence_used, evidence_available = builders[message_type](asset, primary_contract)

        return {
            "asset_id": str(asset_id),
            "found": True,
            "message_type": message_type,
            "vendor_name": asset["vendor"],
            "contract_id": primary_contract["id"] if primary_contract else None,
            "subject": subject,
            "body": body,
            "evidence_used": evidence_used,
            "evidence_available": evidence_available,
            "status": DRAFT_STATUS,
        }

    # --- The four named draft types ---

    def _draft_renewal_pricing_request(self, asset: dict, contract: dict | None) -> tuple[str, str, dict, bool]:
        vendor = asset["vendor"]
        if contract is None:
            body = (
                f"No active contract is on file for this asset with {vendor}. "
                "Unable to draft a renewal pricing request without real contract details - "
                "a contract number and renewal/end date are required before contacting the vendor."
            )
            return (f"Renewal Pricing Request — {vendor}", body, {"contract": False}, False)

        body = (
            f"Dear {vendor} team,\n\n"
            f"We are reviewing renewal options for contract {contract['contract_number'] or contract['id']} "
            f"({contract['name']}), currently set to end on {contract['end_date'] or 'an unspecified date'}. "
            f"The current recurring cost on file is "
            f"{self._format_amount(contract['recurring_cost'], contract['currency'])}. "
            "Could you please provide updated renewal pricing for our review?\n\n"
            "This request does not constitute an order or a commitment to renew."
        )
        return (
            f"Renewal Pricing Request — Contract {contract['contract_number'] or contract['id']}",
            body,
            {"contract": True, "contract_id": contract["id"]},
            True,
        )

    def _draft_support_renewal_request(self, asset: dict, contract: dict | None) -> tuple[str, str, dict, bool]:
        vendor = asset["vendor"]
        if contract is None:
            body = (
                f"No active contract is on file for this asset with {vendor}. "
                "Unable to draft a support renewal request without a real contract to reference."
            )
            return (f"Support Renewal Request — {vendor}", body, {"contract": False}, False)

        body = (
            f"Dear {vendor} team,\n\n"
            f"We would like to renew support coverage under contract "
            f"{contract['contract_number'] or contract['id']} for asset {asset['name']} "
            f"({asset['category']}), currently ending {contract['end_date'] or 'on an unspecified date'}. "
            "Please confirm continued support availability and any requirements to proceed.\n\n"
            "This request does not constitute an order or a commitment to renew."
        )
        return (
            f"Support Renewal Request — Contract {contract['contract_number'] or contract['id']}",
            body,
            {"contract": True, "contract_id": contract["id"]},
            True,
        )

    def _draft_capacity_expansion_request(self, asset: dict, contract: dict | None) -> tuple[str, str, dict, bool]:
        vendor = asset["vendor"]
        has_capacity = asset["capacity_total"] is not None
        capacity_line = (
            f"Current usable capacity on file is {asset['capacity_total']} {asset['capacity_unit'] or ''}.".strip()
            if has_capacity
            else "We do not have current capacity figures on file for this asset."
        )
        body = (
            f"Dear {vendor} team,\n\n"
            f"We are evaluating a capacity expansion for asset {asset['name']} ({asset['category']}). "
            f"{capacity_line} Could you provide pricing and available expansion options? "
            "We are not requesting a quote confirmation at this time, only available options and "
            "indicative pricing for our internal evaluation.\n\n"
            "This request does not constitute an order or a commitment to purchase."
        )
        return (
            f"Capacity Expansion Request — {asset['name']}",
            body,
            {"capacity_data": has_capacity},
            True,
        )

    def _draft_upgrade_inquiry(self, asset: dict, contract: dict | None) -> tuple[str, str, dict, bool]:
        vendor = asset["vendor"]
        body = (
            f"Dear {vendor} team,\n\n"
            f"We would like to understand available upgrade paths for asset {asset['name']} "
            f"({asset['category']}), currently at lifecycle status '{asset['lifecycle_status']}'. "
            "We do not have upgrade-path information on file internally - could you advise on "
            "available upgrade options, compatibility, and indicative pricing?\n\n"
            "This request does not constitute an order or a commitment to purchase."
        )
        return (f"Upgrade Inquiry — {asset['name']}", body, {"upgrade_path_data": False}, True)

    @staticmethod
    def _format_amount(value: float | None, currency: str | None) -> str:
        if value is None:
            return "not currently on file"
        return f"{value} {currency}" if currency else str(value)

    # --- CrewAI invocation entrypoint ---

    def _run(self, **kwargs) -> dict:
        try:
            parsed = VendorCommunicationToolInput.model_validate(kwargs)
        except Exception as exc:
            return {"error": f"invalid input: {exc}"}

        try:
            asset_id = _parse_uuid(parsed.asset_id)
        except ValueError as exc:
            return {"error": str(exc)}

        db = self._session_factory()
        try:
            result = self.draft_message(db, asset_id, parsed.message_type)
            if result is None:
                return {"found": False, "asset_id": parsed.asset_id}
            return result
        except Exception as exc:  # controlled error, never fabricated data
            return {"error": f"unexpected error: {exc}"}
        finally:
            db.close()
