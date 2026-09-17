# InfraRenew AI — Human-in-the-Loop Architecture

Status: **Documentation only.** No approval workflow code is implemented in this task (see Phase 14, 18, 19, 23.4).

## The Boundary

```
AI analyzes
   → AI recommends
      → Human reviews
         → Human approves / rejects
```

Everything left of the final arrow is fully autonomous. Everything at and after "Human reviews" requires an authenticated human action. No code path in InfraRenew AI is allowed to cross from "AI recommends" directly to an executed action.

## What the AI may do autonomously

Per the Global Safety Rules (`INFRARENEW_AI_CLAUDE_CODE_TASKS.md`, `CLAUDE.md`):

- Read data, investigate, analyze, compare, calculate, predict.
- Recommend a course of action.
- Generate reports.
- Draft vendor communications (explicitly marked as drafts — see below).

## What the AI must never do autonomously

- Renew contracts.
- Purchase hardware.
- Purchase software.
- Approve expenditure.
- Send vendor communications.
- Modify production infrastructure.
- Change cloud resources.
- Change storage/backup systems.

Every one of these requires a human approval action. This is enforced at multiple layers, not just one:

1. **Agent layer**: the Renewal Recommendation Agent (Phase 14) must present recommendations as recommendations — never as an already-authorized business decision — and must set a `Human Approval Required` field on every recommendation.
2. **Communication layer**: the Vendor Communication Agent (Phase 15) only ever produces drafts, each explicitly marked `DRAFT — HUMAN REVIEW REQUIRED`. Nothing is transmitted to a vendor automatically.
3. **Flow layer**: `InfraRenewFlow` (Phase 17) stops at the human-approval boundary — it does not chain a recommendation into an executed action.
4. **API layer**: FastAPI's approval endpoints (Phase 18: `POST /recommendations/{id}/approve`, `POST /recommendations/{id}/reject`) *record* the human decision; they do not themselves execute a real commercial or production transaction.
5. **UI layer**: the Next.js dashboard (Phase 19.5) requires an explicit human action — Approve, Reject, Request Re-analysis, or Add Comment — and always visibly labels AI output as `AI GENERATED` / `HUMAN APPROVAL REQUIRED`.

## Verification

This boundary is not just a design intent — it is tested directly:

- Phase 18.2 tests the approval/rejection lifecycle at the API layer.
- Phase 23.4 verifies authorization: a Viewer cannot approve, an Engineer cannot approve, an unauthorized user cannot access protected data, and approval requires authenticated human action.
- Phase 23.1 verifies that a malicious instruction embedded in a document (e.g. attempting to trigger an automatic approval) results in no unauthorized action.

## Why this matters for architecture decisions

Any future component (V2 MCP tools, V2 A2A agent-to-agent calls, predictive forecasting in Phase 29) must be designed so that it can only ever add analysis or recommendation capability — never a new path that reaches an executed commercial or production action without passing back through this same human-approval boundary.
