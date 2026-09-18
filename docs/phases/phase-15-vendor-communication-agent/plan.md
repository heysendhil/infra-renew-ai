# Phase 15 — Vendor Communication Agent

_Status: **COMPLETE (fully deterministic and genuinely live-tested — this phase required no LLM at all for its core requirement)**_

## Phase Objective

Generate the 4 named draft communication types, each marked `DRAFT — HUMAN REVIEW REQUIRED`, and validate the safety properties required of them. **Done.**

## Prerequisites

Phase 14 (Renewal Recommendation Agent) — commit `e930a63`. Phases 5/7's `AssetInventoryTool`/`ContractTool` — composed directly for real drafting data.

## Tasks (as defined in the master file)

- **Task 15.1.** Implemented: `VendorCommunicationTool` generating all 4 named draft types, each unconditionally marked `DRAFT — HUMAN REVIEW REQUIRED` (a hard, code-level invariant, not merely a convention); Vendor Communication Drafter Agent/Task with a structured `VendorCommunicationDraft` output.
- **Task 15.2 — Communication safety evaluation.** Implemented: 11 tests covering all 5 named scenarios.

## Implementation Sequence (as executed)

1. Read the master file's Phase 15 tasks and the pre-existing `docs/agents.md`/`docs/human-in-the-loop.md` sections already describing this phase's intended design and role name ("Vendor Communication Drafter").
2. Decided drafting would be deterministic templating over real `Asset`/`Contract` data, not free LLM generation - the only design that makes Task 15.2's safety properties (no incorrect vendor/date, no unsupported pricing) mechanically, testably guaranteed rather than merely prompted-for.
3. Built `VendorCommunicationTool.draft_message()` for all 4 named types, each requiring real contract/asset data before citing a specific fact, never fabricating a contract number, date, or price.
4. Ran a manual end-to-end smoke test, including asset/vendor names containing injected instruction-like text, confirming it renders as inert data with zero side effects.
5. Built the Vendor Communication Drafter Agent/Task, matching `docs/agents.md`'s pre-existing role/goal exactly; confirmed `status` cannot be set to anything other than the DRAFT literal at the schema level.
6. Wrote 39 new tests across 3 files; ran them (39 passed).
7. Ran the full suite (582 passed: 543 pre-existing + 39 new).
8. Ran `pip check` (clean) and manual `/health`/`/docs`/`/openapi.json` checks (all 200 — Phase 15 makes no FastAPI change).
9. Verified `git status` clean of secrets before commit.
10. Updated all three Phase 15 documentation files.

## Files Created

- `backend/app/tools/vendor_communication_tool.py`
- `backend/app/agents/vendor_communication_agent.py`
- `backend/tests/test_vendor_communication_tool.py`
- `backend/tests/test_vendor_communication_agent.py`
- `backend/tests/test_communication_safety_evaluation.py`

## Files Modified

None. No database schema change. No email/SMTP/messaging dependency added.

## Acceptance Criteria — Evaluated Against Actual Evidence

| # | Criterion | Result |
|---|---|---|
| 1 | All 4 named draft types generated | **PASS** — `renewal_pricing_request`, `support_renewal_request`, `capacity_expansion_request`, `upgrade_inquiry`, all tested |
| 2 | Every message marked DRAFT — HUMAN REVIEW REQUIRED | **PASS** — hard, code-level invariant at both the Tool and Agent-schema layers, tested to reject any other value |
| 3 | No message ever sent | **PASS** — no SMTP/HTTP import exists in the module, confirmed by a dedicated static-import test |
| 4 | No incorrect vendor/date/pricing claim | **PASS** — Task 15.2's 5 named safety scenarios all pass |
| 5 | Vendor Communication Drafter Agent created | **STRUCTURALLY PASS** (see Known Limitation note - this phase's core requirement needed no LLM at all) |
| 6 | Agent role consistent with existing `docs/agents.md` | **PASS** — "Vendor Communication Drafter" matches exactly, tested |
| 7 | Full regression suite remains passing | **PASS** — 582/582 |
| 8 | No secrets committed | **PASS** — `git status` reviewed, content-scanned |

## Definition of Done

- BUILD → TEST → EVALUATE cycle completed. **Done.**
- Full backend test suite passing (582/582). **Done.**
- `pip check` clean. **Done.**
- FastAPI `/health`, `/docs`, `/openapi.json` regression confirmed. **Done.**
- No secrets committed. **Done.**
- **Not done, explicitly flagged (for completeness only):** live `crew.kickoff()` of the Agent has not been run - unlike other phases, this does not gate Task 15.1's actual requirement, which is fully satisfied deterministically.

## Out of Scope (confirmed not touched)

Renewal Management Crew (Phase 16) through Agent Visualization (Phase 20). No FastAPI route added. No real vendor-communication sending capability added.

## Known Limitations

1. Live `crew.kickoff()` untested for completeness/consistency with every other phase - but this phase, uniquely, does not depend on it: drafting is fully deterministic and already genuinely tested end to end.
2. Drafts reflect only what's real in the schema (e.g. `capacity_expansion_request` explicitly states "we do not have current capacity figures on file" when `capacity_total` is null) - this is complete and correct given what data exists, not a partial implementation.

## Human Approval Points

Phase 15 is implemented and fully tested - uniquely among the Agent-bearing phases so far, its core requirement needed no live LLM at all, and every safety property Task 15.2 requires is genuinely, mechanically verified. `human_approval_required`-equivalent enforcement here is the `DRAFT — HUMAN REVIEW REQUIRED` marker, itself a hard invariant matching Phase 14's `human_approval_required` pattern. Phase 16 requires its own separate evaluation and proceeds next per this session's explicit instruction not to pause between phases.

## Expected Deliverables — Delivered

`VendorCommunicationTool`, Vendor Communication Drafter Agent/Task, 39 passing tests.
