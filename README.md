# InfraRenew AI

InfraRenew AI is an enterprise Agentic AI platform for infrastructure lifecycle and renewal intelligence.

The system analyzes infrastructure assets, contracts, capacity, vendor lifecycle, operational risk, renewal timing, and cost, then produces evidence-based recommendations and draft communications.

The system recommends — it does not autonomously execute commercial or production-changing actions. All renewal, purchase, expenditure, and vendor-communication actions require explicit human approval.

## Architecture

```
User
→ Next.js + TypeScript
→ FastAPI
→ CrewAI Flow
→ Renewal Management Crew
→ Specialized Agents
→ Tools / PostgreSQL / ChromaDB
→ Evidence Validation
→ Human Approval
→ Final Report
```

## Project Structure

```
infra-renew-ai/
├── backend/    # FastAPI application, CrewAI agents/crew/flow, tools
├── frontend/   # Next.js + TypeScript dashboard
├── data/       # Simulated enterprise data (assets, contracts, capacity)
├── knowledge/  # Documents ingested into the RAG knowledge base
├── tests/      # Unit, integration, agent, crew, flow, API, E2E, security tests
├── docs/       # Architecture and operational documentation
├── scripts/    # Developer and operational scripts
└── docker/     # Dockerfiles and Docker Compose configuration
```

## Status

V1 is under active development. See [INFRARENEW_AI_CLAUDE_CODE_TASKS.md](./INFRARENEW_AI_CLAUDE_CODE_TASKS.md) for the master task plan and [CLAUDE.md](./CLAUDE.md) for development operating rules.

V1 uses simulated infrastructure data only. No production credentials or real vendor systems are used.
