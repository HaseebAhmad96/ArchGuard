# System architecture

The API, health screen and single-LLM baseline are implemented. The diagram includes planned retrieval, orchestration and verification components.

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
    BASE -. RAG mode only .-> RET[Retrieval service]
    SEC --> RET
    SCALE --> RET
    REL --> RET
    RET --> PG[(PostgreSQL and pgvector)]
    BASE --> LLM[LLM provider abstraction]
    SEC --> LLM
    SCALE --> LLM
    REL --> LLM
    BASE -->|No retrieval| REPORT[Structured report]
    BASE -. RAG mode only .-> AGG[Finding aggregation]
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

## Phase 3 single-LLM baseline

1. FastAPI routes `POST /api/v1/audits` to `api/routes/audits.py`. Pydantic rejects extra fields, invalid ranges and empty descriptions. The 6,000-character description limit and a separate 4,000-token estimate both apply. The estimate includes the prompt and schema. Non-ASCII text and large requirements may reach it earlier.
2. At startup `main.py` creates one shared async HTTPX client only when live reviews are enabled and a key is configured. The route injects the provider, so tests can supply a fake. `providers/base.py` defines the contract. `providers/groq.py` owns authentication, model parameters, strict JSON Schema requests and translation of upstream errors.
3. `services/audit_service.py` sends separate system instructions and untrusted proposal JSON. The model has no tools, retrieval or database access. One call normally produces a draft. A connection failure or upstream 500, 502, 503 or 504 permits one retry after 500 ms within a 30-second total deadline. A provider 429 starts a cooldown. Invalid reports and read timeouts end the audit.
4. `schemas/audit.py` validates the draft. Each observation must occur verbatim in the description. The service sorts up to five findings from critical to low and returns up to five open questions. The server sets empty citations and `unverified` evidence status. Exact text matching cannot verify the model's interpretation, arithmetic or severity.
5. The response includes provider, model, prompt version, elapsed service time, attempt count and reported token usage. Logs record the outcome and metrics without proposal bodies, credentials or model output. Failed requests can lack usage data. No audit history is persisted.

`core/rate_limits.py` allows one in-flight review, ten attempts per rolling minute and thirty per rolling 24 hours. Each retry consumes capacity. Output is capped at 2,500 tokens. The input estimate is a heuristic. Groq can still reject requests under its organization-wide token limits. Local counters reset on restart and are independent across processes. Public use requires shared quotas and abuse controls.

## Planned audit workflow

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

`ArchitectureProposal` accepts a description and optional `ArchitectureRequirements`. `AuditReport` contains a summary, prioritized `Finding` objects, open questions and `AuditRunMetrics`. Each finding includes category, severity, rationale, impact, recommendation, trade-offs and evidence status. The planned `EvidenceReference` will resolve stable chunk IDs to source metadata.

PostgreSQL stores the corpus and evaluation metadata as needed. Live proposals should be transient initially. Revision comparison may store revisions only after its persistence and privacy design is approved.

## Deployment

React and Vite static frontend on Vercel Hobby, FastAPI on Vercel Hobby, Neon PostgreSQL with pgvector. Local Docker can provide reproducible database infrastructure. The design uses bounded request-scoped workflows, pooled database connections and external durable storage when needed. No long-lived background worker is assumed.

Keep the hosted bundle small by running ingestion offline. Benchmark local embeddings and hosted free embedding alternatives. If hosted inference is unavailable, maintain static example reports and explicit service-unavailable responses while diagnosing a compliant live deployment approach.
