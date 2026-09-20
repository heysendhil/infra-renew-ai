# InfraRenew AI — Specialized Agents (Planned)

Status: **Planning document only.** No agents are implemented as part of this task. Each agent below will be implemented in its own dedicated phase per `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`.

Every agent follows the same contract:

- Owns a narrow **goal** and a bounded set of deterministic **Tools**.
- Produces output only in the **Task**'s structured expected-output format.
- Must **cite evidence** from tool results; if evidence is unavailable, it must say so rather than infer or invent it.
- Is assembled into the sequential **Renewal Management Crew** (Phase 16) and invoked only via the **CrewAI Flow** (Phase 17).

| # | Agent | Implemented in | Role | Responsibility | Primary data source |
|---|---|---|---|---|---|
| 1 | **Asset Inventory Agent** | Phase 6 | Infrastructure Asset Specialist | Identify relevant infrastructure assets accurately (exact match, vendor/type filtering, expiry filtering). Never invents assets. | PostgreSQL (via `AssetInventoryTool`, Phase 5) |
| 2 | **Contract Intelligence Agent** | Phase 7 | Contract Analyst | Analyze contract expiry, notice period, auto-renewal, cost, SLA, and support level; ingest contract documents (PDF/Markdown/TXT) as untrusted text. | PostgreSQL + ingested contract documents |
| 3 | **Renewal Monitoring Agent** | Phase 8 | Renewal Timeline Monitor | Compute days-to-expiry, notice deadlines, and renewal windows against configurable risk bands (<30, 31–60, 61–120, >120 days). | Contract/renewal data |
| 4 | **Capacity & Utilization Agent** | Phase 9, extended Phase 27 | Capacity Analyst | Analyze current capacity, utilization, historical growth, and forecast future capacity requirement and risk. Never invents missing metrics. Also cross-checks (never replaces) its internal figure against a real, external, read-only storage-monitoring platform via MCP (`ExternalStoragePlatformTool`) — this project's first external-system evidence source. | PostgreSQL capacity metrics + an external storage platform (MCP, Phase 27) |
| 5 | **Vendor Intelligence Agent** | Phase 10 | Vendor Lifecycle Analyst | Analyze vendor EOL/EOS status, support availability, and upgrade paths, and their renewal implications. | PostgreSQL vendor/lifecycle data |
| 6 | **Knowledge/RAG Agent** | Phase 11 | Knowledge Retrieval Specialist | Retrieve relevant policy/procedure/vendor knowledge from ChromaDB; answer strictly from retrieved evidence; explicitly identify insufficient evidence; resist prompt injection embedded in documents. | ChromaDB |
| 7 | **Risk Assessment Agent** | Phase 12 | Risk Analyst | Combine Asset, Contract, Capacity, Lifecycle, Business Criticality, Renewal Timing, Vendor State, and Policy evidence into structured risk factors. Never invents evidence. | Outputs of agents 1–6 |
| 8 | **Cost Optimization Agent** | Phase 13, extended Phase 28 | Cost Analyst | Compare renew-current, renew+expansion, replace, and migration options using a deterministic cost engine; states assumptions and calculations; does not auto-select an option. Also consults (never lets it change a total_cost figure or select an option) a real, external, read-only FinOps Agent via A2A (`FinOpsAdvisoryTool`), which itself consults a Cloud Optimization Agent one hop further — this project's second and third external-system evidence sources. | Deterministic cost engine (Phase 13.1) + contract/capacity data + an external FinOps/cloud-optimization advisory chain (A2A, Phase 28) |
| 9 | **Renewal Recommendation Agent** | Phase 14 | Renewal Recommendation Specialist | Combine Asset, Contract, Capacity, Vendor, RAG, Risk, and Cost outputs into one structured recommendation (current state, contract state, risk, evidence, options, cost analysis, assumptions, recommended next action, human-approval flag). Never presents the recommendation as an authorized decision. | Outputs of agents 1–8 |
| 10 | **Vendor Communication Agent** | Phase 15 | Vendor Communication Drafter | Draft renewal pricing requests, support renewal requests, capacity expansion requests, and upgrade inquiries. Every draft is marked `DRAFT — HUMAN REVIEW REQUIRED` and is never sent automatically. | Outputs of agent 9 |
| 11 | **Predictive Intelligence Agent** | Phase 29 | Predictive Analyst | Forecast capacity, lifecycle, renewal timing, cost, and replacement risk, clearly separating real historical fact from explicit, caller-supplied assumption and the resulting forecast. Never presents a forecast as a guaranteed outcome; never auto-generates a recommendation. | Outputs of agents 4, 5, 2, 8 (Capacity/Vendor/Contract/Cost) |

## Evaluation

Each agent has a dedicated evaluation task (e.g. Phase 6.2, 7.4, 9.3, 11.5, 12.2, 13.3, 14.2, 15.2) covering exact matches, missing data, conflicting evidence, and — where applicable — adversarial/prompt-injection inputs. These evaluations are implemented alongside each agent, not in this documentation task.

## Non-goals of this document

This document does not define Agent/Task Python code, prompts, or CrewAI configuration — that is explicitly out of scope for Task 0.2 and belongs to Phases 6–15.
