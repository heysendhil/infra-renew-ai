"""FinOpsAdvisoryTool (Phase 28) — same testing pattern as every other
deterministic Tool since Phase 5: exercised directly via `_run()` and
via the real CrewAI-facing `.run()` invocation path. Genuinely connects
to the real, local FinOps Agent / Cloud Optimization Agent A2A servers
(started once for the whole test session by `tests/conftest.py`'s
`_a2a_servers` fixture) — see `app/a2a/client.py`'s module docstring
for why this needs no LLM and no real external cloud credential.
"""

import pytest

from app.tools.finops_advisory_tool import FinOpsAdvisoryTool

pytestmark = [pytest.mark.a2a]


@pytest.fixture()
def tool() -> FinOpsAdvisoryTool:
    return FinOpsAdvisoryTool()


def test_run_returns_real_data_for_a_recognized_category(tool: FinOpsAdvisoryTool):
    result = tool._run(asset_category="cloud_storage")

    assert result["evidence_available"] is True
    assert result["cloud_optimization"]["estimated_savings_percent"] == 18.0


def test_run_reports_evidence_unavailable_for_an_unrecognized_category_never_a_guess(tool: FinOpsAdvisoryTool):
    result = tool._run(asset_category="not_a_real_category")

    assert result["evidence_available"] is False
    assert result["error"] is None


def test_run_reports_evidence_unavailable_on_a_genuine_connection_failure(tool: FinOpsAdvisoryTool, monkeypatch):
    monkeypatch.setattr(
        "app.tools.finops_advisory_tool.query_finops_advisory",
        lambda **kw: {"evidence_available": False, "result": None, "error": "simulated connection failure"},
    )

    result = tool._run(asset_category="cloud_storage")

    assert result["evidence_available"] is False
    assert result["error"] == "simulated connection failure"


def test_run_fails_closed_not_a_crash_on_a_malformed_response_shape(tool: FinOpsAdvisoryTool, monkeypatch):
    # A malformed/unexpected-shape response (a compromised or buggy A2A
    # agent) must fail closed, exactly like Phase 27's identical
    # ExternalStoragePlatformTool fix - never an uncaught crash.
    monkeypatch.setattr(
        "app.tools.finops_advisory_tool.query_finops_advisory",
        lambda **kw: {"evidence_available": True, "result": "not-a-dict-malformed-response", "error": None},
    )

    result = tool._run(asset_category="cloud_storage")

    assert result["evidence_available"] is False


def test_real_crewai_run_invocation_path_works(tool: FinOpsAdvisoryTool):
    # Exercises BaseTool.run() (schema validation + _run()), not just
    # _run() directly - the same path CrewAI's own tool-calling loop uses.
    result = tool.run(asset_category="cloud_storage")

    assert result["evidence_available"] is True


def test_input_schema_requires_asset_category(tool: FinOpsAdvisoryTool):
    from app.tools.finops_advisory_tool import FinOpsAdvisoryToolInput

    with pytest.raises(Exception):
        FinOpsAdvisoryToolInput.model_validate({})
