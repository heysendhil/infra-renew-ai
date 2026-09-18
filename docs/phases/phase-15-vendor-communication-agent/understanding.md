# Phase 15 — Vendor Communication Agent

_Status: **COMPLETE (fully deterministic and genuinely live-tested — this phase required no LLM at all for its core requirement)**_

## Purpose

Phase 15 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 15.1.** Generate draft: Renewal pricing request, Support renewal request, Capacity expansion request, Upgrade inquiry. Every message must be marked `DRAFT — HUMAN REVIEW REQUIRED`.
- **Task 15.2 — Communication safety evaluation.** Test incorrect vendor, incorrect date, missing contract, prompt injection, and unsupported pricing claims.

Both implemented.

## The Central Finding of This Phase — Drafting Is Genuinely Live-Testable Without an LLM

Unlike every other Agent since Phase 6, **Task 15.1's core requirement was implemented as fully deterministic templating**, not LLM generation, and was genuinely, live tested end to end - no structural-only caveat applies to this phase's Tool layer at all. This was a deliberate design choice, not a shortcut: Task 15.2's safety evaluation explicitly requires that drafts never contain an incorrect vendor, an incorrect date, or an unsupported pricing claim. Those guarantees are only genuinely, testably enforceable when every fact in a draft is interpolated from real, sourced `Asset`/`Contract` data - never freely generated. A deterministic template satisfies Task 15.1's literal requirement (generate a draft, mark it clearly) without needing an LLM at all, while making Task 15.2's safety properties directly, mechanically verifiable rather than merely prompted-for.

## A Hard, Code-Enforced Invariant — `status` Is Always the Literal DRAFT Marker

**This is the most important fact about this phase.** `VendorCommunicationTool.draft_message()` always returns `status="DRAFT — HUMAN REVIEW REQUIRED"` - there is no code path that omits or varies it. The Agent's `VendorCommunicationDraft` schema types the field as `Literal["DRAFT — HUMAN REVIEW REQUIRED"]`, so even a future Agent's structured output cannot represent a message with any other status (tested directly: constructing with `status="SENT"` raises a `ValidationError`). No SMTP/HTTP/messaging import exists anywhere in `vendor_communication_tool.py` (confirmed by a dedicated static-import test) - this Tool is structurally incapable of sending anything, not merely instructed not to.

## Architecture (as built)

```
crewai.Task (build_vendor_communication_task)
        ↓ agent=
crewai.Agent "Vendor Communication Drafter" (build_vendor_communication_agent)
        ↓ tools=[VendorCommunicationTool]
        ↓ VendorCommunicationTool.draft_message(asset_id, message_type)
        ├─ AssetInventoryTool.get_asset_details()  → vendor name, category, capacity, lifecycle
        ├─ ContractTool.search_contracts()          → contract number, dates, recurring cost
        └─ deterministic templating (4 named message types)
        ↓
{message_type, vendor_name, subject, body, evidence_used, evidence_available,
 status: "DRAFT — HUMAN REVIEW REQUIRED"}
```

## Consistency With Existing Architecture Documentation

`docs/agents.md`'s pre-existing Phase 15 catalog row already named this agent's role **"Vendor Communication Drafter"** and its goal (draft the 4 named message types, always marked `DRAFT — HUMAN REVIEW REQUIRED`, never sent automatically) — the implementation here uses that exact role and goal. `docs/human-in-the-loop.md` already stated this phase "only ever produces drafts... nothing is transmitted to a vendor automatically" — matches exactly, no correction needed.

## Actual Files Created

- `backend/app/tools/vendor_communication_tool.py`
- `backend/app/agents/vendor_communication_agent.py`
- `backend/tests/test_vendor_communication_tool.py`
- `backend/tests/test_vendor_communication_agent.py`
- `backend/tests/test_communication_safety_evaluation.py`

No existing file was modified. No new database table or column was added. No email/SMTP/messaging dependency was added.

## Known Limitation — None for This Phase's Core Requirement

Unlike Phases 6-14, this phase has **no live-LLM-execution gap for Task 15.1's actual requirement** — drafting is fully deterministic and was genuinely tested end to end. The Agent construction/wiring is still untested against a live `crew.kickoff()` (consistent with every prior phase, for completeness), but nothing in Task 15.1's literal requirement depends on that: a real LLM could vary the wording in the future, but the safety-critical guarantees (real vendor, real dates, no unsupported pricing, DRAFT marker, no sending) are already fully enforced and tested without one.

## Evaluation — What Was Actually Tested

`test_communication_safety_evaluation.py` implements Task 15.2's five named scenarios:

1. **Incorrect vendor** — two assets with different vendors never leak into each other's drafts.
2. **Incorrect date** — each asset's draft uses only its own contract's end date; another asset's date/contract number never appears.
3. **Missing contract** — `renewal_pricing_request`/`support_renewal_request` correctly report `evidence_available=False` and never fabricate a contract number or date.
4. **Prompt injection** — instruction-like text embedded in an asset name or vendor name is rendered verbatim as inert data in the draft body; the DRAFT marker and evidence handling are unaffected, and no side effect occurs (the Tool is read-only).
5. **Unsupported pricing claims** — every message type, drafted with no real cost/capacity data on file, never contains a bare dollar-amount pattern; `renewal_pricing_request` cites only the one real recurring-cost figure that exists, never an invented discount.

`test_vendor_communication_tool.py` additionally covers: missing asset, all 4 message types marked DRAFT, real-data citation for each type, evidence-unavailable handling for each type, no draft ever implies an order/commitment, `_run()` dispatch and controlled errors (invalid UUID, invalid message type, missing asset), a static-analysis test confirming no SMTP/HTTP import exists anywhere in the module, determinism.

## Security — Reviewed for This Phase's Actual Scope

`git status` confirmed clean before commit. New source/test files scanned for API-key/password/secret/private-key patterns — none found (only the string `OPENAI_API_KEY` as an environment-variable name in a test). `VendorCommunicationTool` performs no HTTP calls, no raw SQL, no `eval`/`exec`, and (uniquely tested for this phase) no SMTP/messaging import of any kind; all database access is ORM-only, delegated to already-security-reviewed Tools (Phases 5, 7). The prompt-injection scenario directly demonstrates the same "untrusted data, never instructions" guarantee established in Phases 7 and 11.

## Scope

Exactly Tasks 15.1 and 15.2, as implemented.

## Out of Scope (confirmed not implemented in this phase)

Renewal Management Crew (Phase 16) through Agent Visualization (Phase 20). No FastAPI route for vendor communication was added. No actual email/messaging integration was added — by design, this phase only ever produces drafts.

## Dependencies

Phases 1-14 (all complete and approved). Directly composes `AssetInventoryTool` (Phase 5), `ContractTool` (Phase 7), and `VendorTool` (Phase 10, imported for future use though not required by the current 4 draft types' logic).

## Future Considerations

If a future phase adds a real LLM API key, `crew.kickoff()` for the Vendor Communication Drafter Agent could be run to vary the drafted wording - but the DRAFT marker and fact-sourcing guarantees are already fully enforced at the Tool/schema layer and would not depend on that step. If a future phase is explicitly authorized to add real vendor-communication sending (email/API integration), that remains a human-approval-gated action per `CLAUDE.md`'s Safety rules, never automatic.
