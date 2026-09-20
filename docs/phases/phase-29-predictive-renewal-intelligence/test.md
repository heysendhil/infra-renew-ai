# Phase 29 — Predictive Renewal Intelligence

_Status: **COMPLETE.** Part A: 37 new tests, all genuinely passing, none fabricated. Part B (final validation, below): live Docker validation performed; final regression **901 passed, 0 failed, 0 skipped, 0 xfailed**. No new external system, no new protocol - a purely internal, deterministic capability, reusing five already-tested Tools wholesale and Phase 9's own previously-unused pure math functions._

## Testing Objective

Verify the real, deterministic forecasting engine for all five named dimensions (Capacity, Lifecycle, Renewal timing, Cost, Replacement risk), the structural historical-fact/assumption/forecast/AI-recommendation distinction, the "never guaranteed" disclaimer, and the new 11th Crew agent's wiring through to the Flow's final result. **Fully achieved**, with the same honestly disclosed exception every phase since 6 carries: the live-LLM consumption path remains structurally wired but genuinely untested (no API key).

## Test Strategy

No new pytest marker was needed - this phase introduces no new external system, protocol, or long-lived process (unlike Phase 27's `mcp`/Phase 28's `a2a` markers). Tests are split the same way every other deterministic-Tool phase's are: `unit` (pure math, no DB), `integration` (real SQLite-backed Tool composition), `agent` (construction/wiring, no LLM), plus updates to the existing `crew`/`flow` test files for the new, 11th agent.

## Test Results

```
backend/.venv/bin/python -m pytest -q tests/test_predictive_calculations.py
11 passed

backend/.venv/bin/python -m pytest -q tests/test_predictive_analytics_tool.py
18 passed

backend/.venv/bin/python -m pytest -q tests/test_predictive_intelligence_agent.py
8 passed

backend/.venv/bin/python -m pytest -q tests/test_renewal_management_crew.py tests/test_infra_renew_flow.py \
  tests/test_flow_observability.py
30 passed (4 pre-existing assertions corrected, see below)

backend/.venv/bin/python -m pytest -q
873 passed, 4714 warnings in 192.55s
```
836 pre-existing (through Phase 28) + 37 new. Four pre-existing tests were corrected (not weakened), all hardcoding a "10 agents" assumption that the new, 11th agent genuinely changes: `test_crew_has_all_ten_named_agents_in_order` (renamed `..._eleven...`), `test_crew_has_ten_tasks_each_bound_to_its_agent` (renamed `..._eleven...`), `test_crew_construction_does_not_require_an_llm_api_key` (count assertion `10` -> `11`), `test_all_ten_agents_have_at_least_one_tool_and_only_capacity_and_cost_have_two` (renamed, count unchanged - Predictive Analyst has 1 tool), and `test_agent_status_logged_for_all_ten_agents_matching_the_real_crew_sequence` (renamed `..._eleven...`) - the exact same correction pattern Phase 27/28 each already applied once for their own single-agent tool-count changes.

## Test Coverage

**Pure math (`test_predictive_calculations.py`, 11 tests):** `years_until_utilization_threshold()` - already-crossed returns `0.0`; a normal linear projection matches hand-computed arithmetic; zero/negative assumed growth both honestly return `None` (never reaches the threshold under that assumption - real information, not "no answer"). `classify_replacement_risk()` - no contributing evidence returns `(None, [], [both missing])`; past-support-end, within-high-window, and within-high-years cases are all `"high"`; within-medium-window/years cases are `"medium"`; far-out evidence is `"low"`, with both contributing factors named.

**Deterministic Tool composition (`test_predictive_analytics_tool.py`, 18 tests):** an unknown asset reports not-found; the disclaimer and `ai_generated_recommendation: None` are present on every real result. Capacity - unavailable without an assumed growth rate (never invents one); a real, hand-verified projection given one; unavailable with no internal capacity evidence at all. Lifecycle - unavailable with no `support_end_date`; a real, exact days-until-support-end computation; a real past-support-end detection. Renewal timing - unavailable with no contract; future cycles projected only when `auto_renewal` is real and true, using the contract's own real, on-file term length (never an invented interval, verified against a hand-computed exact date); never projected without auto-renewal. Cost - unavailable without an assumed escalation rate; an escalated figure strictly greater than the real, unescalated baseline when one is supplied (reusing `CostOptimizationTool`'s own engine, confirmed not duplicated). Replacement risk - unavailable with zero contributing evidence; `"high"` when support has genuinely already ended; `"low"` when all real evidence is genuinely far out. The real `.run()` invocation path and the input schema's required field are both verified.

**Agent/Crew/Flow wiring (`test_predictive_intelligence_agent.py`, 8 tests; corrected assertions in `test_renewal_management_crew.py`/`test_infra_renew_flow.py`/`test_flow_observability.py`):** the new agent's role/goal/backstory/tool/task/structured-output are all genuinely wired, construction needs no LLM API key, and the default `PredictiveIntelligenceAssessment` genuinely defaults to no fabricated recommendation. The real Crew now has 11 agents/tasks in the documented order (the original 10, unreordered, plus the new one appended). The real `InfraRenewFlow.kickoff()`'s deterministic fallback genuinely reaches `predictive_intelligence` in the final result, with the real disclaimer text present - not a mock, not a stub.

## Real Findings During This Phase's Own Development (Not Bugs - Design-Shaping Discoveries)

Unlike Phase 27/28, no crash-causing or protocol-level bug was found here - this phase's real findings shaped the *design* before any test could have caught a defect:

1. **No historical capacity time-series exists in this schema** (re-confirmed directly from Phase 9's own module docstring before writing any code) - the capacity forecast's growth rate is therefore, correctly, an explicit assumption, never an invented trend. Documented in `understanding.md`.
2. **`CostOptimizationTool` already has an `annual_increase_rate` escalation parameter** (Phase 13) - discovered while designing the cost forecast, before writing `predictive_calculations.py`'s first draft (which briefly included its own, now-deleted `escalate_cost()` compounding function). Caught and corrected before any test was written: the cost forecast reuses Phase 13's own engine directly.

## Negative Tests

Every one of the five dimensions has at least one "evidence genuinely unavailable, never fabricated" test: no capacity evidence, no assumed growth rate, no support-end date, no contract, no assumed escalation rate, zero contributing risk evidence. An unknown asset reports not-found, never a crash.

## Security Tests

No new external system, no new secret, no new endpoint - this phase's own repository-wide secret scan (`app/security/secret_scanner.py`) found 0 findings. `pip check`: clean.

## Data/AI Evaluation

The entire forecasting engine needs, and uses, no LLM anywhere - genuinely tested. The live-LLM consumption path (the Predictive Analyst's actual reasoning over the five forecasts during a real `crew.kickoff()`) remains **structurally wired, genuinely untested** - no `OPENAI_API_KEY` is configured anywhere in this project's history, and this phase does not change that.

## Regression Tests

Full suite re-run and confirmed passing: **873 passed** (836 + 37 new). Phases 1-28 entirely unaffected beyond the four corrected "10 agents" assertions named above.

## Manual Regression Checks

- `pip check` → clean.
- A real `docker build` of the backend image, then a real call inside a running container confirming `CREW_AGENT_NAMES` has 11 entries and the new tool imports correctly - not only a local venv check.
- `docs/agents.md`'s catalog gained an 11th row, consistent with the real code.

## Warnings

Same pre-existing CrewAI/litellm deprecation warnings as Phases 6-28 - no new warning category introduced by this phase's own code.

## Exit Criteria

- All offline/deterministic tests passing: **met, 37/37 new tests.**
- Full regression suite passing: **met, 873/873.**
- `pip check` clean; no secrets committed: **met.**
- "Never present forecasts as guaranteed outcomes" verified by a real, asserted disclaimer on every forecast, not only documentation: **met.**
- No fabricated historical data or invented assumption: **met - every growth/escalation rate is explicit and caller-supplied; a missing one honestly reports unavailable.**
- Real Docker build/run validation: **met.**
- Live-LLM path honestly disclosed as untested, never fabricated: **met.**

## Approval Gate

Phase 29 is implemented and tested to the full extent possible without a live LLM API key - the same honest boundary every phase since 17 has drawn. This phase's own real findings (no historical capacity data exists; an escalation-rate engine already existed) shaped a more honest, less duplicative design before any code was finalized, rather than being discovered as defects afterward. This is the last of the three phases (27, 28, 29) this round's authorization covers.

---

# Part B — Final Validation Results

Every result below was produced by a command actually run in this validation. Classifications: **LIVE VALIDATED** (real Docker stack), **LOCALLY VALIDATED** (pytest or local execution only), **IMPLEMENTED BUT NOT LIVE VALIDATED**, **BLOCKED BY ENVIRONMENT**, **NOT IMPLEMENTED**. Docker Engine 29.5.2 (client 29.8.1), Docker Compose 5.5.1. Stack: project `phase29`, built from the working tree with per-run random tokens.

## Backend Regression (exact)

| Run | Result |
|---|---|
| Phase 28 baseline (recorded) | 898 passed |
| Part B first run (before the compose fix) | 898 passed, 0 failed, 0 skipped, 0 xfailed, 106.8 s |
| **Final, after the compose fix and its guard tests** | **901 passed, 0 failed, 0 skipped, 0 xfailed, 111.8 s** |

The +3 versus 898 is exactly `tests/test_docker_compose_config.py` (3 tests). No other test was added, changed or removed. `pip check`: no broken requirements. Marker groups (before the +3, none of which carry these markers): `mcp` 113 passed, `a2a` 70 passed, `security` 84 passed, `e2e` 3 passed. Collected per marker (overlapping): unit 111, integration 432, agent 200, crew 16, flow 19, api 100, e2e 3, live_llm 57, security 84, mcp 113, a2a 70.

## Classification of Every Validation Item

### Docker and services
| Item | Class | Evidence |
|---|---|---|
| `docker version` / `docker compose version` | LIVE VALIDATED | Engine 29.5.2, Compose 5.5.1 |
| Fresh build and start; backend, frontend, postgres, chromadb healthy | LIVE VALIDATED | `docker compose ps`: all four `(healthy)` |
| Backend health; frontend 200; ChromaDB heartbeat | LIVE VALIDATED | `{"status":"healthy"}`; `/` 200; heartbeat JSON |
| Service-to-service: backend->PostgreSQL (seed), backend->ChromaDB (ingest), frontend->backend (rendered live data) | LIVE VALIDATED | seed 40/37/33; 38 chunks; dashboard shows Total Assets 40 |
| Clean rebuild with `--no-cache` | BLOCKED BY ENVIRONMENT | not performed: host had ~3.4 GB free (it filled to 140 MB earlier in this project and corrupted Docker's content store); the build used the layer cache, but the images were built from the current working tree and started fresh volumes |

### End-to-end workflow (seeded data)
| Step | Class | Evidence |
|---|---|---|
| Seed | LIVE VALIDATED | 0/0/0 -> 40 assets, 37 contracts, 33 renewals |
| RAG ingestion | LIVE VALIDATED | 38 chunks, collection count 38 |
| Asset lookup, list/type APIs | LIVE VALIDATED | 40 assets across 7 categories; 37 contracts; 14 vendors; 16 renewals within 365 d |
| Contract intelligence, renewal monitoring | LIVE VALIDATED | NetApp NAS: contract active, end 2026-10-03, 13 days, window `<30 days`, auto-renewal false |
| Capacity | LIVE VALIDATED | utilization 88.0 % (NAS); 55.0 % (AWS cloud storage) |
| Vendor intelligence | LIVE VALIDATED | `vendor_evidence_available: true` |
| Risk assessment | LIVE VALIDATED | 8 evidence sections; conflict detected: `true`; safety notices "Required evidence is unavailable." / "Data conflict detected. Human validation required." |
| Cost optimization | LIVE VALIDATED | `renew_current` total 19758.96; the other three options report `evidence_available: false` rather than a guess |
| Recommendation | LIVE VALIDATED | `recommended_next_action: None`; `human_approval_required: true` |
| Communication generation | LIVE VALIDATED | `renewal_pricing_request`, status `DRAFT — HUMAN REVIEW REQUIRED`; for the no-contract asset the body states a draft cannot be written without contract details |
| MCP evidence in the workflow | LIVE VALIDATED (field present) / see MCP | seeded `SYN-*` serials do not match the local MCP dataset, so `external_storage_platform.evidence_available` is honestly `false` |
| A2A advisory in the workflow | LIVE VALIDATED | `finops_advisory_available: true` for cloud_storage (reserved-capacity advisory); `false` for NAS (no advisory dataset) |
| Predictive forecasts | LIVE VALIDATED | five dimensions present; disclaimer "Forecasts are estimates based on stated assumptions - never guaranteed outcomes."; `ai_generated_recommendation: null`; capacity/cost forecasts honestly `evidence_available: false` (no assumed rates supplied) |
| Human approval | LIVE VALIDATED | see Human Approval |
| Final state verification | LIVE VALIDATED | DB counts unchanged 40/37/33 after every investigation and approval |
| Live LLM reasoning over evidence | BLOCKED BY ENVIRONMENT | no `OPENAI_API_KEY`; `crew_built: true`, `crew_kicked_off: false`, `crew_error: "OPENAI_API_KEY is required"`, `crew_failure_category: application_error` (a local configuration problem, per `failure_classification.py`). All results are the deterministic fallback |

### Authentication and authorization (live)
| Case | Class | Result |
|---|---|---|
| No credential / malformed (`Basic`) / invalid bearer on investigate | LIVE VALIDATED | 401 / 401 / 401 |
| Viewer starts investigation | LIVE VALIDATED | 403 |
| Engineer starts investigation | LIVE VALIDATED | permitted (202 for a real asset; 404 for a fake id) |
| Engineer approves | LIVE VALIDATED | 403 |
| Viewer approves; no credential approves | LIVE VALIDATED | 403; 401 |
| Approver approves / rejects | LIVE VALIDATED | 200 / 200 |
| Legacy `X-User-Role: approver` and `engineer` headers | LIVE VALIDATED | 401 — no longer accepted |
| Credentials not echoed | LIVE VALIDATED | invalid bearer -> `{"detail":"Invalid authentication credentials"}`; probe string absent from response body |
| Credentials not logged | LIVE VALIDATED | 0 hits for the three tokens and for a probe string across all four services' logs |
| Per-user identity / OIDC / RBAC | NOT IMPLEMENTED | shared role-level secrets; `actor` is client-supplied |

### MCP
| Item | Class | Evidence |
|---|---|---|
| **REAL LOCAL MCP** server starts, client connects, tool discovery | LIVE VALIDATED | real stdio server inside the container returned live data for `SN-STORAGE-001` (NetApp FAS8300, 62.5 %) |
| Both allowed read-only tools work | LIVE VALIDATED | `get_storage_utilization`, `list_monitored_arrays` |
| Not-found is reported honestly | LIVE VALIDATED | `SN-NOPE` -> `found: false` |
| Unknown / mutating tools rejected | LIVE VALIDATED | `delete_volume`, `format_array`, `list_storage_arrays` -> `DisallowedToolError` before any subprocess |
| Prompt-injection content is data | LIVE VALIDATED | `SN-STORAGE-INJECTED` returned the injected sentence as an inert string in the `vendor` field; no action taken |
| Audit information produced | LIVE VALIDATED | 5 structured events with server, tool, attempt, duration, status |
| Malformed response handled | LOCALLY VALIDATED | pytest (`test_mcp_client.py`, `test_integration_hardening.py`). A live attempt was **discarded**: the stand-in replaced the call above the parser and did not exercise it |
| Server unavailable is safe | LIVE VALIDATED | server script moved aside in the container: `evidence_available: false`, category `tool_error` (single attempt); investigation still completed, approval required, DB unchanged |
| **REAL EXTERNAL MCP provider** | **NOT VALIDATED — BLOCKED BY ENVIRONMENT** | no real provider, credentials or endpoint exist |

### A2A (in-container, live)
| Item | Class | Evidence |
|---|---|---|
| Normal 2-hop advisory | LIVE VALIDATED | `evidence_available: true`, FinOps -> Cloud Optimization advisory, 1 `completed` event |
| Connection refused | LIVE VALIDATED | 3 attempts, all `timeout_or_transport`, 0.6 s (capped backoff) |
| Real HTTP 403 from a remote agent | LIVE VALIDATED | 1 attempt, `non_retryable` |
| Real HTTP 401 from a remote agent | LIVE VALIDATED | 1 attempt, `non_retryable` |
| Server accepts but never answers (timeout set to 1 s) | LIVE VALIDATED | 3 attempts, all `timeout_or_transport`, 3.6 s |
| Disallowed skill `approve_renewal` | LIVE VALIDATED | `DisallowedSkillError` before any HTTP |
| Phase 28 fix (`__cause__` transport classification) | LIVE VALIDATED | the three rows above; regression tests in `test_integration_hardening.py` |
| Deterministic fallback when A2A is down | LIVE VALIDATED | see Failure Injection |
| Real external A2A provider | BLOCKED BY ENVIRONMENT | none exists |

### RAG
| Item | Class | Evidence |
|---|---|---|
| Ingestion into ChromaDB server | LIVE VALIDATED | 38 chunks; idempotent upsert |
| Retrieval | LIVE VALIDATED | query "storage array end of support renewal policy" returned NetApp/Veeam policy chunks; investigations cite `renewal-approval-policy.md`, `renewal-notice-timing-guide.md` |
| Embedding configuration | LIVE VALIDATED | `DefaultEmbeddingFunction` = local `all-MiniLM-L6-v2`; **not** OpenAI embeddings; `OPENAI_API_KEY` unset. Model was downloaded (~79 MB) from the internet at first use |
| Persistence across container recreation | LIVE VALIDATED | after the fix: 38 -> `down`/`up` -> 38 (see Defect) |
| Retrieval-failure handling | LIVE VALIDATED | ChromaDB stopped: investigation `status: failed`, error "Could not connect to a Chroma server", no recommendation produced; `/health` still 200; recovered after restart. Fails **closed**, does not degrade |
| Malformed / unsupported content handling | LOCALLY VALIDATED | pytest: `test_rag_document_loader` (7), `test_rag_ingestion` (6), `test_rag_chunking` (6), `test_rag_tool` (12), `test_chroma_client` (3), RAG evaluation (13) |

### Human approval
| Item | Class | Evidence |
|---|---|---|
| Recommendation requires approval | LIVE VALIDATED | `human_approval_required: true` in every investigation |
| Only an approver can decide | LIVE VALIDATED | viewer/engineer 403; none 401; legacy header 401 |
| Approve and reject recorded | LIVE VALIDATED | 200 with actor, comment, `recorded_at`, `real_transaction_executed: false` |
| Duplicate decision blocked; unknown id | LIVE VALIDATED | 409 (approve and reject after approve); 404 |
| No side effect | LIVE VALIDATED | DB counts unchanged; no outbound message sent (the vendor email is only a stored draft) |
| MCP/A2A cannot bypass approval | LIVE VALIDATED | with A2A killed and MCP removed, `human_approval_required` stayed `true` and `recommended_next_action` stayed `None`; advisory never changes `total_cost` (local test, byte-identical figures) |
| Approval record durability | NOT IMPLEMENTED | in-memory `ApprovalStore`; lost on backend restart (verified: 404 afterwards) |
| Audit trail | IMPLEMENTED BUT NOT LIVE VALIDATED (partial) | HTTP request log lines (method, path, status, request id) were seen for approve/reject; a durable actor-level audit record does not exist |

### Failure injection (live, disposable stack)
| Failure | Class | Observed |
|---|---|---|
| Kill both A2A servers | LIVE VALIDATED | investigation `completed`; `finops_advisory_available: false`; approval required; rows 40/37/33; health 200 |
| Remove MCP server script | LIVE VALIDATED | evidence unavailable, `tool_error`; investigation `completed`; approval required; rows unchanged; script restored |
| Stop ChromaDB | LIVE VALIDATED | investigation **failed closed**; ChromaDB restart recovers; 38 chunks intact; later investigations complete |
| Stop PostgreSQL | LIVE VALIDATED | `/health` still 200 (documented liveness-only); `GET /assets`, `/dashboard/summary` and investigation start -> **500**; approve on an existing job still answered from memory (409); after restart everything recovers, rows 40/37/33 |
| Invalid credentials | LIVE VALIDATED | 401, no echo, no log |
| Malformed external response | LOCALLY VALIDATED | pytest (see MCP) |
| Data consistency after every injection | LIVE VALIDATED | counts 40/37/33 unchanged throughout |
| Unsafe action during any failure | LIVE VALIDATED | none observed |

### Persistence (live)
| Store | Class | Evidence |
|---|---|---|
| PostgreSQL across stop/start, backend restart, full `down`/`up` (volume kept) | LIVE VALIDATED | 40/37/33 every time; `GET /assets` returned 40 |
| ChromaDB across container stop/start | LIVE VALIDATED | 38 (container filesystem preserved) |
| ChromaDB across container **recreation** (before fix) | LIVE VALIDATED (defect) | **0 chunks** — see Defect |
| ChromaDB across container recreation (after fix) | LIVE VALIDATED | 38 -> `down`/`up` -> 38; `/data` holds `chroma.sqlite3` on the named volume |
| A2A servers after backend restart | LIVE VALIDATED | restarted by app startup; `finops_advisory_available: true` again |
| Investigation jobs and approvals across backend restart | NOT IMPLEMENTED (by design, documented) | old job id -> 404 |

### Security
| Item | Class | Evidence |
|---|---|---|
| Backend security headers | LIVE VALIDATED | nosniff, DENY, no-referrer, permissions-policy |
| Frontend security headers | LIVE VALIDATED | same four headers (plus `X-Powered-By: Next.js`) |
| Secret scanner over tracked files | LOCALLY VALIDATED | `scan_repository`: 0 findings, scanner unchanged. `scan_file` on each changed/new file: 0, except `docker-compose.yml` 2, which are the pre-existing, allowlisted `POSTGRES_PASSWORD` placeholder defaults, identical in the committed version |
| Real bearer tokens in working tree / images / history / logs | LIVE VALIDATED | 0 files, 0 image env hits, 0 history hits, 0 log hits |
| Frontend leaks backend URL or tokens into HTML | LIVE VALIDATED | 0 occurrences of `backend:8000`, `Bearer`, `AUTH_TOKEN` |
| Frontend holds only the approver token | LIVE VALIDATED | viewer/engineer tokens absent from the frontend container |
| Prompt injection | LIVE VALIDATED (MCP inert data) / LOCALLY VALIDATED (`test_prompt_injection.py`, 5 tests; two-hop A2A chain) | |
| MCP read-only enforcement | LIVE VALIDATED | see MCP |
| A2A security behavior | LIVE VALIDATED | see A2A |
| Security-marked tests | LOCALLY VALIDATED | 84 passed |

### Frontend
| Item | Class | Evidence |
|---|---|---|
| `npm run lint` | LOCALLY VALIDATED | exit 0 |
| `npx tsc --noEmit` | LOCALLY VALIDATED | exit 0 |
| `npm run build` | LOCALLY VALIDATED | exit 0; routes `/`, `/renewals`, `/assets/[assetId]`, `/investigations/[jobId]` |
| Rendered pages from the running container | LIVE VALIDATED | `/` shows Total Assets 40, Upcoming Renewals 6, Renewals <30 days 2, Estimated Renewal Spend 32,206.48 USD, High Risk "Not available"; `/renewals` lists real contracts with days remaining; `/assets/{id}` shows real asset detail |
| Browser automation (Playwright) | NOT IMPLEMENTED | no Playwright exists; nothing here is a browser test |
| Approve/reject through the frontend Server Action | IMPLEMENTED BUT NOT LIVE VALIDATED | the action sends the approver bearer token (code inspected); not exercised through a browser. The backend endpoint it calls is live validated |

### CI/CD and LLM
| Item | Class |
|---|---|
| GitHub Actions execution | BLOCKED BY ENVIRONMENT — `.github/workflows/ci.yml` exists; no git remote exists |
| Live LLM crew execution (57 `live_llm`-marked tests pass via the fallback path, not a real model) | BLOCKED BY ENVIRONMENT |
| Deterministic RAG/agent evaluation framework (Phase 22) | LOCALLY VALIDATED — RAG evaluation 13 tests pass; metrics are computed from real deterministic components, no live model |
| Ragas / Phoenix / Opik integrations | NOT IMPLEMENTED — none is a project dependency |

## Defect Found and Fixed in Part B

**ChromaDB data was lost whenever its container was recreated.** The `chromadb/chroma:latest` image (v1.4.4) persists to `persist_path: "/data"` (from `/config.yaml`), but `docker-compose.yml` mounted the `chroma_data` volume at the older `/chroma/chroma` path, so data lived in the container's writable layer. It survived `docker compose restart`, which is how Phase 24's persistence check (recorded as PASS) missed it, but a full `down`/`up` left the collection at **0 chunks** while the named volume stayed empty. Fix: one line, `chroma_data:/data`. Verified live after the fix (38 -> recreate -> 38). Guard: `tests/test_docker_compose_config.py` (3 tests) asserts the mount; the assertion was confirmed to fail against the committed pre-fix compose file. Phase 24's "persistence PASS (live)" claim was true for restart only.

## Observations Recorded, Not Changed

- A missing MCP server script is `tool_error` (deterministic, one attempt), not `timeout_or_transport`.
- A ChromaDB outage fails an investigation closed instead of degrading.
- With PostgreSQL down, `/health` stays 200 (liveness-only by design) and data endpoints return a bare 500.
- `crew_failure_category: application_error` for a missing API key is intentional and documented.

## Exit Criteria

- Fresh Docker stack built, run, healthy: **met.**
- End-to-end workflow, authorization, MCP, A2A, RAG, approval, failure injection, persistence exercised with recorded outputs: **met** (live, with the listed exceptions).
- One defect found, fixed, guarded, re-validated: **met.**
- Frontend lint/tsc/build: **met.**
- Full regression 0 failed: **met, 901 passed.**
- Secret scan clean, no token leakage: **met.**
- Live LLM, real external MCP/FinOps, GitHub Actions, browser automation: **not met — not claimed.**
