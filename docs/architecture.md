# InfraRenew AI — System Architecture

Status: **Documentation only.** No application code exists yet. This document describes the target architecture that later phases will implement incrementally, one task at a time, per `CLAUDE.md`.

## 1. Overall System Architecture

```
User
  │
  ▼
Next.js (TypeScript, Tailwind CSS)        — frontend / dashboard / approval UI
  │  HTTP (JSON)
  ▼
FastAPI                                    — API boundary, request validation, auth
  │
  ▼
CrewAI Flow                                — orchestrates the end-to-end investigation
  │
  ▼
CrewAI Crew (Renewal Management Crew)      — sequences specialized agents
  │
  ▼
Specialized Agents                         — one responsibility each (see agents.md)
  │
  ▼
Tools  ──────────────┬──────────────
  │                   │
  ▼                   ▼
PostgreSQL          ChromaDB           — structured data / unstructured knowledge
  │
  ▼
Evidence Validation                        — reject/flag unsupported or conflicting claims
  │
  ▼
Human Approval                             — required for any commercial/production action
  │
  ▼
Final Report
```

Each layer has a single responsibility and depends only on the layer(s) directly below it. No layer is skipped: the frontend never talks to CrewAI or the database directly, and agents never talk to Postgres/ChromaDB except through deterministic Tools.

## 2. CrewAI Architecture

CrewAI concepts are used explicitly and map to distinct responsibilities:

| Layer | Responsibility |
|---|---|
| **Agent** | A single specialized role (e.g. Asset Inventory Agent). Owns a goal, a backstory, and a bounded set of Tools. Does not know about other agents. |
| **Task** | A concrete unit of work assigned to an Agent, with a defined expected output format (e.g. "identify all assets matching X, citing tool evidence"). A Task is what makes an Agent's output structured and checkable. |
| **Crew** | An ordered collection of Agents and Tasks. V1 uses a **sequential** process: each agent's output becomes context for the next agent in the Renewal Management Crew. A hierarchical process (manager-agent-delegated) is a possible later enhancement, not part of V1. |
| **Flow** | The outermost orchestrator (`InfraRenewFlow`, Phase 17). Owns the request lifecycle: receive request → validate input → load data → run the Renewal Crew → validate evidence → generate final result → enforce the human-approval boundary. The Flow is the only layer allowed to call the Crew. |

This gives a strict chain of custody for a request:

```
Flow receives request
  → Flow validates input
  → Flow invokes Crew
    → Crew runs Tasks in sequence
      → each Task is executed by its Agent
        → each Agent calls only its own deterministic Tools
  → Flow validates evidence in the Crew's output
  → Flow stops at the human-approval boundary
```

## 3. Specialized Agents

See [agents.md](./agents.md) for the full catalog of planned agents (role, goal, tools, evidence rules). No agents are implemented in this task — this is a planning document only.

## 4. Data Architecture

See [data-architecture.md](./data-architecture.md) for the PostgreSQL vs. ChromaDB split.

## 5. Frontend/Backend Architecture

```
Next.js  →  FastAPI  →  CrewAI Flow
```

- **Next.js** is the only client-facing surface. It never calls CrewAI, PostgreSQL, or ChromaDB directly.
- **FastAPI** is the sole API boundary (Phase 18 endpoints: `/assets`, `/contracts`, `/renewals/upcoming`, `/vendors`, `/renewals/investigate`, `/investigations/{job_id}`, `/recommendations/{id}/approve`, `/recommendations/{id}/reject`). It performs request validation (Pydantic), authentication/authorization checks, and translates HTTP requests into Flow invocations.
- **CrewAI Flow** is invoked only by FastAPI, never directly by the frontend. The Flow's output (recommendation, evidence, risk, cost) is returned through FastAPI as structured JSON.
- Approval/rejection endpoints record the human decision; they do not themselves execute any commercial or production-changing action (see [human-in-the-loop.md](./human-in-the-loop.md)).

This keeps a single, auditable entry point into the system: every AI action is reachable only via a FastAPI request that can be logged, validated, and authorized.

## 6. Security Architecture

See [security-architecture.md](./security-architecture.md).

## 7. Human-in-the-Loop Architecture

See [human-in-the-loop.md](./human-in-the-loop.md).

## 8. Technology Architecture

Technologies are strictly scoped by version. Later-phase technologies are not introduced early (see `CLAUDE.md` → Technology boundaries).

### V1 (current phase)
Python 3.11 · FastAPI · Pydantic · SQLAlchemy · PostgreSQL · CrewAI · CrewAI Flow · OpenAI API + embeddings · ChromaDB · Next.js · TypeScript · Tailwind CSS · Pytest · Git/GitHub.

### V1.5 (not yet implemented)
Docker · Docker Compose · GitHub Actions · Playwright · OpenTelemetry · Ragas · Phoenix or Opik · RBAC/OIDC.

### V2 (not yet implemented)
MCP · A2A · ServiceNow/CMDB integration · AWS/Azure APIs · VMware APIs · Cloud FinOps · Predictive analytics · LLMOps.

No V1.5 or V2 technology is installed, configured, or referenced by working code at this stage.

## 9. Data Flow — Example: Complete Renewal Investigation

```
1. User requests investigation (asset_id or scope) via Next.js
2.   → FastAPI validates the request, invokes CrewAI Flow
3.     → Flow runs the Renewal Management Crew, sequentially:
4.       → Asset Inventory Agent:        asset lookup
5.       → Contract Intelligence Agent:  contract lookup
6.       → Renewal Monitoring Agent:     renewal window / notice-deadline analysis
7.       → Capacity & Utilization Agent: capacity analysis
8.       → Vendor Intelligence Agent:    vendor lifecycle analysis
9.       → Knowledge/RAG Agent:          knowledge retrieval (ChromaDB)
10.      → Risk Assessment Agent:        risk analysis (combines 4–9)
11.      → Cost Optimization Agent:      cost analysis
12.      → Renewal Recommendation Agent: structured recommendation
13.      → (if requested) Vendor Communication Agent: DRAFT-only communication
14.   → Flow validates evidence (rejects/flags unsupported or conflicting claims)
15.   → Flow returns the final result to FastAPI
16. → FastAPI returns the investigation result to Next.js
17. → Human reviews the recommendation in the dashboard
18. → Human approves or rejects (Phase 18/19) — no step above executes
     a commercial or production-changing action on its own
```

Every step from 4–13 produces evidence-cited output; step 14 is a hard gate that can halt delivery of a recommendation if evidence is missing or conflicting (see Phase 23 security/safety tests).

## 10. Architecture Principles

- **Evidence over assumptions.** Every claim in a recommendation must be traceable to tool output or retrieved knowledge. If evidence is unavailable, the system reports that explicitly rather than guessing.
- **Deterministic tools for deterministic calculations.** Filtering, date math, cost math, and growth-rate calculations are implemented as plain code (Tools), not delegated to an LLM.
- **LLM only where reasoning/generation is useful.** Synthesis, evidence-weighing, and draft communication generation are the LLM's job; arithmetic and lookups are not.
- **No hallucinated infrastructure data.** Asset IDs, contract dates, prices, capacity, vendor information, EOL/EOS dates, utilization, and risk evidence are never invented.
- **No autonomous production/commercial actions.** The system recommends; a human approves or rejects (see [human-in-the-loop.md](./human-in-the-loop.md)).
- **Small, testable components.** Each Tool, Agent, and Task has one responsibility and is independently testable.
- **One phase/task at a time.** Implementation proceeds task-by-task per `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`, each gated by explicit human approval.
- **Build → Test → Evaluate → Approve → Next Task.** No task is considered complete until this cycle has run and been approved.

## Related documents

- [agents.md](./agents.md) — planned specialized agents
- [data-architecture.md](./data-architecture.md) — PostgreSQL vs. ChromaDB
- [security-architecture.md](./security-architecture.md) — security boundaries
- [human-in-the-loop.md](./human-in-the-loop.md) — human approval boundary
