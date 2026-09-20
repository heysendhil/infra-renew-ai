# Phase 28 — V2 A2A

_Status: **COMPLETE.** Implemented per the master file's literal text (see `understanding.md`), following the user's explicit resolution of a genuine scope conflict between that text and this round's initial "hardening" framing._

## Phase Objective

Per the master file's entire, literal text (see `understanding.md`): a real Agent-to-Agent (A2A) protocol chain - InfraRenew Agent -> A2A -> FinOps Agent -> Cloud Optimization Agent - gated on "MCP and V1 stable," with the single acceptance criterion "no autonomous financial or production actions." **IMPLEMENTED** - a real, two-hop chain, read-only/advisory-only, tested, wired into the existing Cost Optimization Agent.

## Prerequisites

Phase 27 (MCP Integration) - commit `5a63224` - stable (800/800 regression passing at completion). V1 approved by the user's explicit statement.

## Tasks (as defined in the master file)

**The master file defines no numbered sub-tasks for this phase** - a single, unnumbered prose block, same as Phase 27. No task breakdown is invented; this implementation is organized around the master's own two stated elements (the three-node A2A chain; the "no autonomous financial or production actions" constraint).

## Security Risk Analysis — Required Now / Required Later / Out of Scope, as Built

Mirrors Phase 27's own risk-table format, adapted to A2A's two-hop chain:

| Control | Timing | As built |
|---|---|---|
| Authentication to the external agents | **REQUIRED NOW** | The two representative servers (local stand-ins - no real FinOps/cloud-provider credentials exist) need no credential; a real provider would need one, added the same way `.env.example` already documents `OPENAI_API_KEY` |
| Authorization gating who can trigger the chain | **REQUIRED NOW** | **Done** - no new endpoint; runs only inside the existing, Phase-23-role-gated `POST /renewals/investigate` flow |
| TLS on the HTTP calls | **REQUIRED NOW** | N/A for two local, 127.0.0.1-only demo servers; would be required (and provider-enforced) for any real remote FinOps/cloud provider |
| Retry/backoff toward the external agents | **REQUIRED NOW** | **Done** - `app/a2a/client.py`'s `A2A_MAX_ATTEMPTS=3`/linear backoff, applied uniformly at both hops, retrying only genuinely transient failures (never a policy rejection or a deterministic protocol-level error) |
| Skill allowlisting | **REQUIRED NOW** | **Done** - `app/a2a/safety.py`'s `ALLOWED_SKILL_IDS`, checked before any HTTP request, at both hops; tested (`test_a2a_client.py`) |
| Denylist of financial/production-action-shaped skill ids | **REQUIRED NOW** | **Done** - independent of the allowlist, defense in depth, extended beyond Phase 27's infrastructure-mutation verbs with finance-specific ones (`purchase`, `charge`, `invoice`, `pay`, `transfer`) |
| Input validation | **REQUIRED NOW** | **Done** - `FinOpsAdvisoryToolInput`'s Pydantic schema |
| Output validation | **REQUIRED NOW** | **Done** - `FinOpsAdvisoryTool._run()` fails closed (never crashes) on a malformed/unexpected response shape, proactively applying Phase 27's own real, previously-found bug fix pattern from day one here rather than discovering it the same way twice |
| Audit logging of every A2A skill call | **REQUIRED NOW** | **Done** - every call wrapped in Phase 21's `traced_span`/`log_event`, at both hops, confirmed live |
| Secret redaction on returned (not only logged) errors | **REQUIRED NOW** | **Done** - `redact_message()` applied to `error` before it is returned, matching Phase 27's own hardening-pass fix, built in from the start here |
| Prompt-injection resistance | **REQUIRED NOW** | **Done** - Task 23.1's exact sentence, planted as a real field value on the real Cloud Optimization Agent server, confirmed returned inertly through the real two-hop chain (`test_a2a_client.py`) |
| Defense against a malicious/unreachable downstream agent | **REQUIRED NOW** | **Done** - the FinOps Agent server's own internal call uses the identical allowlist/retry/fail-closed policy as InfraRenew's own call, so a compromised or unreachable Cloud Optimization Agent cannot crash the chain or bypass policy |
| Server lifecycle (these are long-lived HTTP servers, unlike Phase 27's per-call stdio subprocess) | **REQUIRED NOW** | **Done, a real gap found and fixed** - `app/a2a/lifecycle.py`'s `ensure_a2a_servers_running()`, called from both `app/main.py` (the real application) and the test suite - see `understanding.md` |
| Any write/mutating A2A capability | **OUT OF SCOPE** | **Confirmed absent** - both real servers implement exactly one read-only skill each; the denylist additionally rejects any financial/mutation-sounding skill id even hypothetically |

## Exact First Phase 28 Step — What Was Actually Built First

**The master file defines no numbered first task** (see `understanding.md`) - none was invented. In practice, implementation proceeded: a manual smoke test proving the raw `a2a-sdk` round trip works at all (a throwaway echo server/client, deleted before any project file was written) -> the real Cloud Optimization Agent server -> the real FinOps Agent server (initially broken by the async/sync bug documented in `understanding.md`, fixed before any test was written) -> the safety/allowlist layer -> the CrewAI-facing Tool -> the Cost Optimization Agent wiring -> the advisory-evidence extension to `RenewalRecommendationTool` -> the shared server-lifecycle fix (a second real gap, found by reasoning about production behavior, not by a failing test) -> tests throughout -> the Dockerfile fix (a third real gap, found by an actual `docker build`, mirroring Phase 27's own Docker-validation rigor) -> documentation.

## Acceptance Criteria

Per the master file: **"No autonomous financial or production actions."** **Met** - both real servers are read-only/advisory-only; the advisory can never change a `total_cost` figure or select an option (proven by a dedicated test showing byte-identical cost figures with the advisory available vs. unavailable); `recommended_next_action`/`selected_option`/`human_approval_required` remain the same hard, code-enforced invariants Phase 13/14 already established, untouched by this phase. No additional criteria were invented.

## Definition of Done

- Master file's Phase 28 text read and quoted exactly. **Done.**
- The genuine scope conflict (master's A2A vs. this round's initial "hardening" framing) surfaced to the user, not guessed at; the user's explicit choice (master's literal A2A) implemented. **Done.**
- "MCP and V1 stable" dependency verified directly (Phase 27 committed and passing; V1 approved by explicit user statement). **Done.**
- A real, two-hop A2A chain, genuinely built as two separate, standalone server processes. **Done.**
- A real, deterministic A2A client, independently, live-verified (`test.md`). **Done.**
- A real, three-layer allowlist/denylist/structural enforcement of "no autonomous financial or production actions," tested. **Done.**
- Wired into the existing Cost Optimization Agent (both the deterministic and the live-LLM path). **Done.**
- Real, deterministic advisory evidence surfaced through `RenewalRecommendationTool`, proven never to alter the deterministic cost engine's own figures. **Done.**
- Prompt-injection resistance verified against real, planted adversarial content, through the real two-hop chain. **Done.**
- A real architectural bug (async/sync event-loop conflict) found and fixed before any test was written. **Done.**
- A real production-readiness gap (nothing started the long-lived A2A servers outside the test suite) found and fixed with a single, shared implementation used by both the app and the tests. **Done.**
- A real Docker-build gap (the new server scripts never copied into the image) found via an actual `docker build` and fixed. **Done.**
- A real secret-scanner allowlist gap, inherited from Phase 27's own commit (a synthetic-secret redaction test was never allowlisted, only caught by this phase's own full regression run), found and fixed - see `test.md`. **Done.**
- Full regression suite passing, 0 failures (exact count in `test.md`). **Done.**
- `pip check` and the repository's own secret scanner both clean. **Done.**
- All three Phase 28 documentation files updated with real evidence; `docs/agents.md` updated. **Done.**
- One commit, following this session's established convention. **Done** (see `test.md`/commit history).
- Phase 29 not started. **Confirmed.**

## Final Validation Follow-up — Status

- Live Docker validation of the full stack (health, authN/authZ, security headers, investigation, A2A failure isolation, secret absence, teardown). **Done** — see `test.md` for the LIVE VALIDATED / LOCALLY VALIDATED / IMPLEMENTED BUT NOT LIVE VALIDATED / BLOCKED BY ENVIRONMENT / NOT IMPLEMENTED classification.
- A2A retry classification: connection-refused was wrongly non-retryable (SDK wraps the transport error and the classifier ignored `__cause__`). Fixed in `app/a2a/client.py`; 3 regression tests added. **Done; locally validated and subsequently live validated** in a rebuilt Docker stack during the Phase 29 final validation.
- Final full regression: **898 passed, 0 failed.** **Done.**
- Live-LLM path and any real external MCP/FinOps endpoint: **not validated** (no API key, no such server exist). Not fabricated.
- Host disk headroom (~3.4 GB free, 85 % used) recorded as an environment constraint, not an application defect.

## Human Approval Points

The user's explicit statement - *"I approve V1 and authorize implementation of Phases 27-29"* - together with the user's explicit resolution of this phase's scope conflict in favor of the master's literal A2A requirement, is the human approval this entire phase rests on.

## Expected Deliverables — Delivered

Two real A2A servers (`a2a_servers/finops_agent_server.py`, `a2a_servers/cloud_optimization_agent_server.py`); a real, deterministic A2A client + safety layer (`app/a2a/`); a real CrewAI Tool (`app/tools/finops_advisory_tool.py`); a real Cost Optimization Agent extension; real, deterministic advisory evidence wired into `RenewalRecommendationTool`; a shared server-lifecycle module used by both the real app and the tests; a Dockerfile fix; a secret-scanner allowlist fix (covering a Phase 27 gap this phase's own regression run discovered); new passing tests (exact count in `test.md`); 3 updated Phase 28 documentation files plus `docs/agents.md`; one commit.
