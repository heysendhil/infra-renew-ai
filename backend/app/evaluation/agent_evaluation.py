"""Agent evaluation suite (Task 22.2): "For each agent track: test,
expected, actual, pass/fail, reason."

Every case here runs against the real, deterministic Tool each Agent
is built on (Phases 5-15) - never the untested live LLM reasoning
layer (no LLM API key exists in this environment; see the LLM
Validation Rule). `actual` is always a real, computed value, never
invented; `passed`/`reason` are derived directly from comparing it to
`expected`, never asserted independently of that comparison.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AgentEvaluationCase:
    agent: str
    test: str
    run: Callable[[], Any]
    expected: Any


@dataclass(frozen=True)
class AgentEvaluationResult:
    agent: str
    test: str
    expected: Any
    actual: Any
    passed: bool
    reason: str


def evaluate_case(case: AgentEvaluationCase) -> AgentEvaluationResult:
    try:
        actual = case.run()
    except Exception as exc:  # the case itself failed to even run - a real, reportable outcome
        return AgentEvaluationResult(
            agent=case.agent,
            test=case.test,
            expected=case.expected,
            actual=None,
            passed=False,
            reason=f"raised {type(exc).__name__}: {exc}",
        )
    passed = actual == case.expected
    reason = "actual matched expected" if passed else f"expected {case.expected!r}, got {actual!r}"
    return AgentEvaluationResult(
        agent=case.agent, test=case.test, expected=case.expected, actual=actual, passed=passed, reason=reason
    )


def evaluate_all(cases: list[AgentEvaluationCase]) -> list[AgentEvaluationResult]:
    return [evaluate_case(case) for case in cases]


def to_markdown_table(results: list[AgentEvaluationResult]) -> str:
    header = "| Agent | Test | Expected | Actual | Pass/Fail | Reason |\n|---|---|---|---|---|---|\n"
    rows = "\n".join(
        f"| {r.agent} | {r.test} | {r.expected!r} | {r.actual!r} | {'PASS' if r.passed else 'FAIL'} | {r.reason} |"
        for r in results
    )
    return header + rows + "\n"
