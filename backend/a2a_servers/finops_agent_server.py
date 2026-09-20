"""Phase 28 — a real, standalone A2A server: the master file's "FinOps
Agent" in its own worked example:

    InfraRenew Agent -> A2A -> FinOps Agent -> Cloud Optimization Agent

This server is BOTH an A2A server (to InfraRenew's own deterministic
client, `app/a2a/client.py`'s `query_finops_advisory()`) AND a real A2A
client itself, one hop further, to
`cloud_optimization_agent_server.py` - the exact chain the master file
names, genuinely, over two real, separate HTTP round trips, never
simulated as a single hop.

Deterministic, no LLM anywhere - see
`cloud_optimization_agent_server.py`'s module docstring for why an A2A
"agent" need not be LLM-backed. This server's own outbound call reuses
`app/a2a/client.py`'s `call_a2a_skill()` - the exact same allowlist/
retry/timeout/redaction/audit-logging policy InfraRenew's own call
into this server is held to, applied a second time at this internal
hop, so a failure or a malicious/malformed response from the Cloud
Optimization Agent is handled exactly as safely as one from this
server would be.
"""

from __future__ import annotations

import json
import sys

import uvicorn
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.apps import A2AStarletteApplication
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentSkill
from a2a.utils import get_message_text, new_agent_text_message

from app.a2a.client import call_a2a_skill_async
from app.a2a.config import CLOUD_OPTIMIZATION_AGENT_URL

SKILL_ID = "finops_cost_advisory"
DOWNSTREAM_SKILL_ID = "cloud_cost_optimization_advisory"


class FinOpsAdvisoryExecutor(AgentExecutor):
    """On every request, genuinely calls the real, local Cloud
    Optimization Agent server one hop further (never fabricates the
    downstream opinion), then wraps it in a FinOps-level commentary.
    Read-only throughout - never executes a change, purchase, renewal,
    or migration, per Phase 28's own constraint.

    Uses `call_a2a_skill_async()` directly, never the synchronous
    `call_a2a_skill()` - this executor runs *inside* uvicorn's own
    running event loop, and a real bug (`RuntimeError: asyncio.run()
    cannot be called from a running event loop`) was found live the
    first time this called the synchronous wrapper instead - see
    `app/a2a/client.py`'s module docstring."""

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        request = json.loads(get_message_text(context.message))
        asset_category = request.get("asset_category")

        downstream = await call_a2a_skill_async(
            CLOUD_OPTIMIZATION_AGENT_URL, DOWNSTREAM_SKILL_ID, asset_category=asset_category
        )

        if not downstream["evidence_available"]:
            response = {
                "found": False,
                "asset_category": asset_category,
                "error": downstream["error"],
            }
        else:
            cloud_optimization = downstream["result"]
            response = {
                "found": bool(cloud_optimization.get("found")),
                "asset_category": asset_category,
                "finops_commentary": (
                    "Cost visibility check complete via downstream cloud-optimization analysis - "
                    "advisory only, never an executed action."
                ),
                "cloud_optimization": cloud_optimization,
            }

        await event_queue.enqueue_event(new_agent_text_message(json.dumps(response)))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        return None


def build_agent_card(url: str) -> AgentCard:
    return AgentCard(
        name="infrarenew-finops-agent-demo",
        description=(
            "Read-only FinOps cost advisory (Phase 28 A2A demo, simulated data) - delegates to a "
            "Cloud Optimization Agent one hop further via a real A2A call."
        ),
        url=url,
        version="1.0.0",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(streaming=False),
        skills=[
            AgentSkill(
                id=SKILL_ID,
                name="FinOps cost advisory",
                description="Read-only advisory only - never executes a change, purchase, or migration.",
                tags=["read-only", "advisory", "finops"],
            )
        ],
    )


def build_app(port: int):
    url = f"http://127.0.0.1:{port}/"
    handler = DefaultRequestHandler(agent_executor=FinOpsAdvisoryExecutor(), task_store=InMemoryTaskStore())
    return A2AStarletteApplication(agent_card=build_agent_card(url), http_handler=handler).build()


if __name__ == "__main__":
    port = int(sys.argv[1])
    uvicorn.run(build_app(port), host="127.0.0.1", port=port, log_level="warning")
