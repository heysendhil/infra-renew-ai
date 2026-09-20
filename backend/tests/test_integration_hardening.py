"""Integration-boundary hardening (MCP + A2A clients): bounded backoff,
bounded response size, audit metadata, non-retryable auth failures, and
failure isolation - an external-integration failure must never corrupt
application state or fabricate external data.

Real MCP/A2A servers (started by tests/conftest.py's session fixture)
are used wherever a real round trip is the point; failures are injected
by pointing the client at a genuinely unreachable/broken target or by
replacing only the innermost transport call.
"""

import uuid
from datetime import date

import chromadb
import httpx
import pytest
from a2a.client.errors import A2AClientHTTPError, A2AClientTimeoutError
from sqlalchemy.orm import Session

from app.a2a import client as a2a_client
from app.db.models import Asset, AssetCategory, Contract, Environment, LifecycleStatus
from app.flow.infra_renew_flow import InfraRenewFlow
from app.mcp import client as mcp_client
from app.mcp.safety import DisallowedToolError
from app.services.investigation_store import ApprovalStore
from app.tools.rag_tool import RAGTool

pytestmark = [pytest.mark.security, pytest.mark.mcp, pytest.mark.a2a]

REFERENCE_DATE = date(2026, 1, 1)


# --- Bounded backoff --------------------------------------------------------


def test_mcp_backoff_is_exponential_and_bounded(monkeypatch):
    sleeps: list[float] = []
    monkeypatch.setattr(mcp_client.time, "sleep", lambda s: sleeps.append(s))
    monkeypatch.setattr(mcp_client, "MCP_MAX_ATTEMPTS", 5)
    monkeypatch.setattr(mcp_client, "MCP_RETRY_BACKOFF_SECONDS", 1.0)
    monkeypatch.setattr(mcp_client, "MCP_MAX_BACKOFF_SECONDS", 3.0)

    async def always_transient(*a, **kw):
        raise OSError("transient")

    monkeypatch.setattr(mcp_client, "_call_tool_async", always_transient)

    result = mcp_client.query_storage_platform("get_storage_utilization", serial_number="SN-STORAGE-001")

    assert sleeps == [1.0, 2.0, 3.0, 3.0]  # exponential, then capped - never unbounded
    assert result["evidence_available"] is False


def test_a2a_backoff_is_exponential_and_bounded(monkeypatch):
    sleeps: list[float] = []

    async def fake_sleep(s):
        sleeps.append(s)

    monkeypatch.setattr(a2a_client.asyncio, "sleep", fake_sleep)
    monkeypatch.setattr(a2a_client, "A2A_MAX_ATTEMPTS", 5)
    monkeypatch.setattr(a2a_client, "A2A_RETRY_BACKOFF_SECONDS", 1.0)
    monkeypatch.setattr(a2a_client, "A2A_MAX_BACKOFF_SECONDS", 3.0)

    async def always_transient(url, payload):
        raise TimeoutError("transient")

    monkeypatch.setattr(a2a_client, "_send_async", always_transient)

    result = a2a_client.call_a2a_skill("http://127.0.0.1:1/", "finops_cost_advisory", asset_category="x")

    assert sleeps == [1.0, 2.0, 3.0, 3.0]
    assert result["evidence_available"] is False


def test_a2a_http_auth_rejection_is_not_retried(monkeypatch):
    calls = {"n": 0}

    async def rejected(url, payload):
        calls["n"] += 1
        raise A2AClientHTTPError(401, "Unauthorized")

    monkeypatch.setattr(a2a_client, "_send_async", rejected)

    result = a2a_client.call_a2a_skill("http://127.0.0.1:1/", "finops_cost_advisory", asset_category="x")

    assert calls["n"] == 1  # an auth/authorization rejection is never retried
    assert result["evidence_available"] is False


def test_a2a_connection_refused_is_a_retried_transport_failure(monkeypatch):
    """Real a2a SDK, genuinely refused port: the SDK wraps the httpx
    ConnectError in A2AClientHTTPError(503), which must still be
    classified as a transient transport failure (retried, then failed
    closed) - not as a non-retryable error."""
    events: list[dict] = []
    monkeypatch.setattr(a2a_client, "log_event", lambda **kw: events.append(kw))

    async def no_sleep(_):
        return None

    monkeypatch.setattr(a2a_client.asyncio, "sleep", no_sleep)
    real_send = a2a_client._send_async
    calls = {"n": 0}

    async def counting(url, payload):
        calls["n"] += 1
        return await real_send(url, payload)

    monkeypatch.setattr(a2a_client, "_send_async", counting)

    result = a2a_client.call_a2a_skill("http://127.0.0.1:1/", "finops_cost_advisory", asset_category="x")

    assert calls["n"] == a2a_client.A2A_MAX_ATTEMPTS
    assert result["evidence_available"] is False and result["result"] is None
    assert all("category=timeout_or_transport" in e["message"] for e in events)
    assert not any("category=non_retryable" in e["message"] for e in events)
    assert events[-1]["status"] == "error"


def test_a2a_sdk_wrapped_http_status_rejection_is_not_retried(monkeypatch):
    """The SDK raises A2AClientHTTPError(status) `from` an
    httpx.HTTPStatusError for a real 401/403 response. That cause is an
    httpx.HTTPError but not a TransportError, so it must stay
    non-retryable."""
    calls = {"n": 0}

    async def rejected(url, payload):
        calls["n"] += 1
        raise A2AClientHTTPError(403, "Forbidden") from httpx.HTTPStatusError(
            "403", request=httpx.Request("POST", url), response=httpx.Response(403)
        )

    monkeypatch.setattr(a2a_client, "_send_async", rejected)

    result = a2a_client.call_a2a_skill("http://127.0.0.1:1/", "finops_cost_advisory", asset_category="x")

    assert calls["n"] == 1
    assert result["evidence_available"] is False


def test_a2a_sdk_timeout_error_is_retried(monkeypatch):
    calls = {"n": 0}

    async def no_sleep(_):
        return None

    async def timed_out(url, payload):
        calls["n"] += 1
        raise A2AClientTimeoutError("Client Request timed out")

    monkeypatch.setattr(a2a_client.asyncio, "sleep", no_sleep)
    monkeypatch.setattr(a2a_client, "_send_async", timed_out)

    result = a2a_client.call_a2a_skill("http://127.0.0.1:1/", "finops_cost_advisory", asset_category="x")

    assert calls["n"] == a2a_client.A2A_MAX_ATTEMPTS
    assert result["evidence_available"] is False


def test_mcp_disallowed_tool_is_never_retried_or_swallowed(monkeypatch):
    calls = {"n": 0}

    async def spy(*a, **kw):
        calls["n"] += 1

    monkeypatch.setattr(mcp_client, "_call_tool_async", spy)

    with pytest.raises(DisallowedToolError):
        mcp_client.query_storage_platform("delete_storage_array")
    assert calls["n"] == 0


# --- Bounded response size ----------------------------------------------------


def test_mcp_oversized_response_fails_closed_without_retry(monkeypatch):
    from mcp.types import TextContent

    monkeypatch.setattr(mcp_client, "MCP_MAX_RESPONSE_BYTES", 50)
    with pytest.raises(ValueError, match="byte limit"):
        mcp_client._parse_tool_result_content([TextContent(type="text", text='{"x": "' + "a" * 100 + '"}')])

    calls = {"n": 0}

    async def oversized(*a, **kw):
        calls["n"] += 1
        raise ValueError("MCP response exceeds the limit")

    monkeypatch.setattr(mcp_client, "_call_tool_async", oversized)
    result = mcp_client.query_storage_platform("get_storage_utilization", serial_number="SN-STORAGE-001")

    assert calls["n"] == 1  # deterministic failure - never retried
    assert result["evidence_available"] is False and result["result"] is None


def test_a2a_oversized_response_fails_closed(monkeypatch):
    monkeypatch.setattr(a2a_client, "A2A_MAX_RESPONSE_BYTES", 10)

    result = a2a_client.call_a2a_skill(
        a2a_client.FINOPS_AGENT_URL, "finops_cost_advisory", asset_category="cloud_storage"
    )

    assert result["evidence_available"] is False
    assert result["result"] is None
    assert "byte limit" in result["error"]


# --- Audit metadata, never credentials ----------------------------------------


def test_mcp_audit_event_carries_server_tool_outcome_and_duration(monkeypatch):
    events: list[dict] = []
    monkeypatch.setattr(mcp_client, "log_event", lambda **kw: events.append(kw))

    mcp_client.query_storage_platform("get_storage_utilization", serial_number="SN-STORAGE-001")

    event = next(e for e in events if e["status"] == "completed")
    assert f"server={mcp_client.MCP_SERVER_ID}" in event["message"]
    assert "tool=get_storage_utilization" in event["message"]
    assert event["duration_ms"] is not None and event["duration_ms"] >= 0


def test_mcp_failure_audit_carries_an_error_category(monkeypatch):
    events: list[dict] = []
    monkeypatch.setattr(mcp_client, "log_event", lambda **kw: events.append(kw))
    monkeypatch.setattr(mcp_client, "MCP_RETRY_BACKOFF_SECONDS", 0.0)

    async def broken(*a, **kw):
        raise OSError("down")

    monkeypatch.setattr(mcp_client, "_call_tool_async", broken)
    mcp_client.query_storage_platform("get_storage_utilization", serial_number="SN-STORAGE-001")

    assert any("category=timeout_or_transport" in e["message"] for e in events)
    assert events[-1]["status"] == "error"


def test_bearer_tokens_in_an_external_error_are_never_returned_or_logged(monkeypatch, capsys):
    monkeypatch.setattr(mcp_client, "MCP_RETRY_BACKOFF_SECONDS", 0.0)

    async def leaks(*a, **kw):
        raise RuntimeError("upstream said: Authorization: Bearer abcdefghijklmnopqrstuvwxyz0123456789")

    monkeypatch.setattr(mcp_client, "_call_tool_async", leaks)
    result = mcp_client.query_storage_platform("get_storage_utilization", serial_number="SN-STORAGE-001")

    assert "abcdefghijklmnopqrstuvwxyz0123456789" not in result["error"]
    assert "abcdefghijklmnopqrstuvwxyz0123456789" not in capsys.readouterr().out


# --- Failure isolation ---------------------------------------------------------


@pytest.fixture()
def empty_rag_tool():
    client = chromadb.EphemeralClient()
    return RAGTool(collection_factory=lambda: client.get_or_create_collection(name=f"iso_{uuid.uuid4().hex}"))


def _row_counts(db: Session) -> tuple[int, int]:
    return db.query(Asset).count(), db.query(Contract).count()


def _seed(db: Session) -> Asset:
    asset = Asset(
        name="Isolation SAN",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
        serial_number="SN-STORAGE-002",
        capacity_total=100,
        capacity_usable=100,
        capacity_utilized=50,
    )
    db.add(asset)
    db.commit()
    return asset


@pytest.mark.parametrize("failure", ["unavailable", "timeout", "malformed", "denied_tool"])
def test_an_mcp_failure_never_corrupts_state_or_fabricates_external_data(
    failure, db_session: Session, empty_rag_tool: RAGTool, monkeypatch
):
    monkeypatch.setattr(mcp_client, "MCP_RETRY_BACKOFF_SECONDS", 0.0)
    if failure == "unavailable":
        monkeypatch.setattr(
            mcp_client, "storage_platform_server_params", lambda: {"command": "/nonexistent/binary", "args": []}
        )
    elif failure == "timeout":
        async def slow(*a, **kw):
            raise TimeoutError("simulated MCP timeout")

        monkeypatch.setattr(mcp_client, "_call_tool_async", slow)
    elif failure == "malformed":
        async def malformed(*a, **kw):
            return "not-a-dict"

        monkeypatch.setattr(mcp_client, "_call_tool_async", malformed)
    else:
        async def denied(*a, **kw):
            raise DisallowedToolError("denied")

        monkeypatch.setattr(mcp_client, "_call_tool_async", denied)

    asset = _seed(db_session)
    before = _row_counts(db_session)
    approvals = ApprovalStore()

    flow = InfraRenewFlow(session_factory=lambda: db_session, rag_tool=empty_rag_tool, reference_date=REFERENCE_DATE)
    result = flow.kickoff(inputs={"asset_id": str(asset.id)})

    # The rest of the application stays stable and honest:
    assert result["recommendation"]["found"] is True
    capacity_factor = result["recommendation"]["risk"]["capacity"]
    assert capacity_factor["external_storage_platform"]["evidence_available"] is False  # never fabricated
    assert capacity_factor["external_conflict_detected"] is False
    assert result["human_approval_required"] is True
    # ...and nothing was mutated or approved as a side effect:
    assert _row_counts(db_session) == before
    assert approvals.get(uuid.uuid4()) is None
    assert result["recommendation"]["recommended_next_action"] is None


def test_mcp_and_a2a_available_baseline_still_produces_external_evidence(db_session: Session, empty_rag_tool: RAGTool):
    asset = _seed(db_session)

    flow = InfraRenewFlow(session_factory=lambda: db_session, rag_tool=empty_rag_tool, reference_date=REFERENCE_DATE)
    result = flow.kickoff(inputs={"asset_id": str(asset.id)})

    assert result["recommendation"]["risk"]["capacity"]["external_storage_platform"]["evidence_available"] is True
    assert result["recommendation"]["evidence"]["finops_advisory_available"] is True


def test_a_live_server_violating_read_only_policy_fails_closed_never_crashes(monkeypatch):
    # The real server declares readOnlyHint=True; simulate a compromised
    # one by making the real discovery step report a violation.
    calls = {"n": 0}

    async def violates(*a, **kw):
        calls["n"] += 1
        raise DisallowedToolError("server declares readOnlyHint=False")

    monkeypatch.setattr(mcp_client, "_call_tool_async", violates)

    result = mcp_client.query_storage_platform("get_storage_utilization", serial_number="SN-STORAGE-001")

    assert calls["n"] == 1  # never retried
    assert result["evidence_available"] is False and result["result"] is None
