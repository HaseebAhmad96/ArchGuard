# System architecture

Status is proposed and approved in principle. Implementation-specific decisions require the relevant phase approval.

## Component overview

```mermaid
flowchart TD
    UI[React and TypeScript] --> API[FastAPI]
    API --> VAL[Validation and usage limits]
    VAL --> AUD[Audit service]
    AUD --> BASE[Single-review baseline]
    AUD --> GRAPH[LangGraph workflow]
    GRAPH --> SEC[Security reviewer]
    GRAPH --> SCALE[Scalability and database reviewer]
    GRAPH --> REL[Reliability and cost reviewer]
    BASE --> RET[Retrieval service]
    SEC --> RET
    SCALE --> RET
    REL --> RET
    RET --> PG[(PostgreSQL and pgvector)]
    BASE --> LLM[LLM provider abstraction]
    SEC --> LLM
    SCALE --> LLM
    REL --> LLM
    BASE --> AGG[Finding aggregation]
    SEC --> AGG
    SCALE --> AGG
    REL --> AGG
    AGG --> VERIFY[Evidence verification]
    VERIFY --> REPORT[Structured report]
```

The backend is a modular monolith. The API handles transport and validation, audit services coordinate business logic, provider adapters isolate model APIs, and retrieval services manage evidence access. The frontend presents proposal forms, progress and reports.

## Phase 2 foundation

`backend/app/main.py` assembles FastAPI and registers API routers. `backend/app/api/routes/` owns HTTP endpoints and `backend/app/core/config.py` owns validated environment settings. The first route, `GET /api/v1/health`, returns a typed liveness response. It requires no database or provider and measures only the API's ability to respond. Tests exercise the HTTP contract and generated API documentation.

`frontend/src/` contains the React and TypeScript shell. The Vite development proxy forwards relative `/api` requests to `http://127.0.0.1:8000`. The health screen validates the response, handles failures and times out after five seconds. The production routing design will be finalized with deployment.

Backend dependencies are declared in `backend/pyproject.toml`, with Python 3.12 selected in `backend/.python-version`. The frontend uses Node 24 and npm. Each project has its own lockfile. New domain modules and their dependencies will be introduced during approved feature phases.

## Audit workflow

1. Validate input and capture incomplete requirements as unknowns. Enforce request and token budgets before reserving capacity for an audit.
2. For the baseline, use one reviewer with or without retrieval. For the multi-review workflow, dispatch three reviews within provider quotas and a shared deadline.
3. Use structured model outputs and validate each finding. Record per-review status and usage, including failed attempts.
4. Aggregate duplicates, prioritize severity using stated context and retain uncertainty or conflicting assessments.
5. Verify all references against supplied evidence. Semantic support checks will be evaluated in a subsequent phase.
6. Build a structured report with prioritized actions, citations, limitations and audit status. Return partial findings explicitly when permitted by the workflow.

### Reviewer responsibilities

Security covers authentication, authorization, trust boundaries and data protection. Scalability and database covers traffic, bottlenecks, caching and persistence. Reliability and cost covers failure modes, availability, operations and resource trade-offs. Routing, deduplication, reference validation and report formatting should use deterministic logic wherever it is adequate. Additional LLM calls require evidence of value.

## Retrieval and ingestion

Perform offline ingestion from a license-approved allowlist. Normalize content, split by document structure and record chunk IDs, source URLs, headings, versions and licenses. Store document chunks and embeddings in PostgreSQL with pgvector. Start with dense retrieval and compare against BM25 in the advanced retrieval phase.

Hybrid retrieval retrieves independent semantic and lexical candidate sets, combines rankings with RRF and optionally reranks a bounded shortlist. Metadata filters constrain results to relevant source categories or technologies. PostgreSQL text ranking is not assumed to be BM25. A small-corpus BM25 implementation or suitable licensed extension will be evaluated before selection.

Embedding providers require consistent query and corpus models, dimensions and preprocessing. Switching models requires a separate compatible index or re-indexing. Model artifacts and runtime dependencies will be measured against local and hosted constraints.

## Data and contracts

Planned schemas include `ArchitectureProposal`, `ArchitectureRequirements`, `Finding`, `EvidenceReference`, `AuditReport` and `AuditRunMetrics`. Evidence refers to stable chunk IDs and resolvable source metadata. A finding includes category, severity, rationale, impact, recommendation, trade-offs and evidence status. Audit runs capture model identity, mode, status, latency, token counts when available and request attempts.

PostgreSQL stores the corpus and evaluation metadata as needed. Live proposals should be transient initially. Revision comparison may store revisions only after its persistence and privacy design is approved.

## Deployment

React and Vite static frontend on Vercel Hobby, FastAPI on Vercel Hobby, Neon PostgreSQL with pgvector. Local Docker can provide reproducible database infrastructure. The design uses bounded request-scoped workflows, pooled database connections and external durable storage when needed. No long-lived background worker is assumed.

Keep the hosted bundle small by running ingestion offline. Benchmark local embeddings and hosted free embedding alternatives. If hosted inference is unavailable, maintain static example reports and explicit service-unavailable responses while diagnosing a compliant live deployment approach.
