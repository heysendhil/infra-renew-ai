"""ExternalStoragePlatformTool (Phase 27) — same testing pattern as every
other deterministic Tool since Phase 5: exercised directly via `_run()`
and via the real CrewAI-facing `.run()` invocation path. Genuinely
connects to the real local MCP server (`mcp_servers/storage_platform_server.py`)
— see `app/mcp/client.py`'s module docstring for why this needs no LLM
and no real external cloud credential.
"""

import pytest

from app.tools.external_storage_platform_tool import ExternalStoragePlatformTool

pytestmark = [pytest.mark.mcp]


@pytest.fixture()
def tool() -> ExternalStoragePlatformTool:
    return ExternalStoragePlatformTool()


def test_run_returns_real_data_for_a_known_serial_number(tool: ExternalStoragePlatformTool):
    result = tool._run(serial_number="SN-STORAGE-001")

    assert result["evidence_available"] is True
    assert result["vendor"] == "NetApp"
    assert result["model"] == "FAS8300"
    assert result["utilization_percent"] == 62.5


def test_run_reports_evidence_unavailable_for_an_unknown_serial_number_never_a_guess(
    tool: ExternalStoragePlatformTool,
):
    result = tool._run(serial_number="NOT-A-REAL-SERIAL")

    assert result["evidence_available"] is False
    assert result["error"] is None
    assert "utilization_percent" not in result or result.get("utilization_percent") is None


def test_run_reports_evidence_unavailable_on_a_genuine_connection_failure(
    tool: ExternalStoragePlatformTool, monkeypatch
):
    monkeypatch.setattr(
        "app.mcp.client.storage_platform_server_params",
        lambda: {"command": "/nonexistent/binary", "args": []},
    )

    result = tool._run(serial_number="SN-STORAGE-001")

    assert result["evidence_available"] is False
    assert result["error"] is not None


def test_real_crewai_run_invocation_path_works(tool: ExternalStoragePlatformTool):
    # Exercises BaseTool.run() (schema validation + _run()), not just
    # _run() directly - the same path CrewAI's own tool-calling loop uses.
    result = tool.run(serial_number="SN-STORAGE-003")

    assert result["evidence_available"] is True
    assert result["vendor"] == "Pure Storage"


def test_input_schema_requires_serial_number(tool: ExternalStoragePlatformTool):
    from app.tools.external_storage_platform_tool import ExternalStoragePlatformToolInput

    with pytest.raises(Exception):
        ExternalStoragePlatformToolInput.model_validate({})


def test_run_fails_closed_not_a_crash_on_a_malformed_response_shape(
    tool: ExternalStoragePlatformTool, monkeypatch
):
    # A real, confirmed bug found and fixed during this validation pass:
    # a compromised or buggy MCP server could report evidence_available
    # True with a response shaped as something other than the documented
    # dict (e.g. a bare string). The pre-fix code called `.get()` on it
    # directly and crashed with an uncaught AttributeError instead of
    # failing closed like every other error path in this Tool.
    monkeypatch.setattr(
        "app.tools.external_storage_platform_tool.query_storage_platform",
        lambda *a, **kw: {"evidence_available": True, "result": "not-a-dict-malformed-response", "error": None},
    )

    result = tool._run(serial_number="SN-STORAGE-001")

    assert result["evidence_available"] is False
    assert result["error"] is not None
