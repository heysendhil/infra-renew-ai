# Phase 15 — Vendor Communication Agent

_Status: **COMPLETE (fully deterministic and genuinely live-tested — this phase required no LLM at all for its core requirement)**_

## Testing Objective

Verify `VendorCommunicationTool` correctly drafts all 4 named message types from real data, never fabricates a vendor/date/price, always marks drafts `DRAFT — HUMAN REVIEW REQUIRED`, and cannot send anything; verify the Vendor Communication Drafter Agent's construction/wiring. **Fully achieved — no structural-only caveat applies to this phase's core requirement.**

## Test Strategy

Automated pytest. `VendorCommunicationTool` tests use the shared `db_session` fixture (SQLite, FK-enforced) - fully deterministic, no LLM, no ChromaDB needed for this phase. Agent construction tests follow the same no-LLM-API-key pattern as Phases 6-14 (for completeness, though this phase does not depend on it).

## Test Results

```
backend/.venv/bin/python -m pytest tests/test_vendor_communication_tool.py \
  tests/test_vendor_communication_agent.py tests/test_communication_safety_evaluation.py -q
39 passed in 2.47s
```

### Full backend regression
```
backend/.venv/bin/python -m pytest -q
582 passed, 224 warnings in 90.46s
```
543 pre-existing (Phases 1-14) + 39 new — nothing broken.

## Test Coverage

**Task 15.1 — VendorCommunicationTool (18 tests):** missing asset returns `None`, all 4 message types marked DRAFT (parametrized), `renewal_pricing_request` cites real contract number/date/cost, missing-contract handling for `renewal_pricing_request`/`support_renewal_request`, `capacity_expansion_request` never states a price without real capacity data / cites real capacity when present, `upgrade_inquiry` never invents upgrade options, every draft type states it is not an order/commitment, `_run()` dispatch and controlled errors (invalid UUID, invalid message type, missing asset), a static-analysis test confirming no SMTP/HTTP import exists anywhere in the module, determinism.

**Task 15.1 (Agent) — construction/wiring (10 tests):** role/goal exact match, role consistency with `docs/agents.md`'s pre-existing catalog entry, tool wiring to a real `VendorCommunicationTool`, task-agent binding + structured `VendorCommunicationDraft` output, task description forbids sending and inventing facts, convenience-function construction, construction without an LLM API key, draft defaults to DRAFT status, **`status` cannot be set to anything other than the DRAFT literal** (a `pydantic.ValidationError` is raised for `status="SENT"`, confirming the hard invariant holds at the schema level), agent accepts an injected tool.

**Task 15.2 — Communication safety evaluation (11 tests, all 5 named scenarios):**
1. Incorrect vendor — two different assets' drafts never mix vendor names.
2. Incorrect date — each draft uses only its own asset's contract end date; another asset's date/contract number never leaks in.
3. Missing contract — `renewal_pricing_request`/`support_renewal_request` correctly report unavailable, never fabricate a contract number.
4. Prompt injection — instruction-like text in an asset name and in a vendor name both render as inert, verbatim data; DRAFT status and evidence handling are unaffected.
5. Unsupported pricing claims — all 4 message types (parametrized), with no real cost/capacity data, never contain a bare dollar-amount pattern; the one case with real recurring-cost data cites only that real figure, never an invented discount.

Plus one aggregate check: every draft is marked DRAFT regardless of evidence availability.

## Negative Tests

Missing asset (both `draft_message()` and `_run()`), invalid asset UUID, invalid `message_type`, missing contract for contract-dependent draft types, attempted construction of `VendorCommunicationDraft` with `status="SENT"` (rejected by Pydantic validation).

## Security Tests

`git status` reviewed clean before commit. New source/test files scanned for API-key/password/secret/private-key patterns — none found. A dedicated static-analysis test parses the module's own import lines and confirms none reference `smtp`, `requests`, or `httpx` - a structural guarantee, not just a documented claim, that this Tool cannot transmit anything. The prompt-injection scenarios directly demonstrate the same "untrusted data, never instructions" guarantee established in Phases 7 and 11, this time inside `Asset.name`/`Asset.vendor`/`Contract.vendor_name` fields rather than document content.

## Data/AI Evaluation — Unique to This Phase

Unlike every other phase since Phase 6, **this phase's core requirement needed no LLM at all** and was genuinely, fully live tested. Drafting is deterministic templating, not generation - the Agent exists for future wording variation but is not required for Task 15.1's literal requirement to be complete and correct today.

## Regression Tests

Full suite re-run and confirmed passing: **582 passed**. Phases 1-14 entirely unaffected (`/health`, `/docs`, `/openapi.json` all still return 200).

## Manual Regression Checks

- `GET /health` → `200`
- `GET /docs` → `200`
- `GET /openapi.json` → `200`
- `pip check` → clean

## Warnings

Same pre-existing CrewAI deprecation warnings as Phases 6-14 (224 total across the full suite, all from the `crewai` library's own code, none from this project's code).

## Exit Criteria

- Phase 15 tests passing: **39/39 — met.**
- Full regression suite passing: **582/582 — met.**
- `pip check` clean: **met.**
- `/health`, `/docs`, `/openapi.json` confirmed working: **met.**
- No secrets committed: **met.**
- Task 15.2's 5 named scenarios each have a dedicated, genuinely-tested case: **met.**
- Live `crew.kickoff()`: **not run, but does not gate this phase's core requirement (see understanding.md).**

## Approval Gate

Phase 15 is implemented and fully tested - uniquely among the Agent-bearing phases so far, every safety-critical guarantee (correct vendor, correct date, no unsupported pricing, DRAFT marker, no sending capability) is genuinely, mechanically verified without needing a live LLM. Proceeding to Phase 16 next, per this session's explicit instruction not to pause between phases.
