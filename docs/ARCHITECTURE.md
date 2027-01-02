# System architecture

The portfolio workspace connects to the audit and revision APIs. Advanced modes offer hybrid retrieval and optional advisory verification.

## Component overview

```mermaid
flowchart TD
    UI[React and TypeScript] --> API[FastAPI]
    UI --> EX[Bundled examples and evaluation]
    API --> COMP[Stateless revision comparison]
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
    RET -. Advanced .-> LEX[Local BM25 index]
    PG --> RRF[Rank fusion]
    LEX --> RRF
    RRF --> RANK[Local reranker and relevance threshold]
    BASE --> LLM[LLM provider abstraction]
    SEC --> LLM
    SCALE --> LLM
    REL --> LLM
    BASE -->|No retrieval| REPORT[Structured report]
    BASE -. RAG mode only .-> AGG[Finding aggregation]
    SEC --> AGG
    SCALE --> AGG
    REL --> AGG
    AGG --> VERIFY[Citation provenance checks]
    VERIFY --> REPORT[Structured report]
    VERIFY -. Advanced opt-in .-> SHADOW[Batch support check]
    SHADOW --> REPORT
```

The backend is a modular monolith. The API handles transport and validation, audit services coordinate business logic, provider adapters isolate model APIs, and retrieval services manage evidence access. Both the workspace and Swagger use the same API.

## Phase 2 foundation

`backend/app/main.py` assembles FastAPI and registers API routers. `backend/app/api/routes/` owns HTTP endpoints and `backend/app/core/config.py` owns validated environment settings. The first route, `GET /api/v1/health`, returns a typed liveness response. It requires no database or provider and measures only the API's ability to respond. Tests exercise the HTTP contract and generated API documentation.

`frontend/src/` contains the React and TypeScript workspace. The Vite development proxy forwards relative `/api` requests to `http://127.0.0.1:8000`. Production API routing remains a deployment decision.

Backend dependencies are declared in `backend/pyproject.toml`, with Python 3.12 selected in `backend/.python-version`. The frontend uses Node 24 and npm. Each project has its own lockfile. New domain modules and their dependencies will be introduced during approved feature phases.

## Phase 8 workspace

- `App.tsx` owns hash routing, theme and tab-memory reports. The audit page holds the draft. Only local identifiers enter routes. The dashboard loads its chart library on demand. A static deployment needs the generated assets and dependency notices.
- `api.ts` reads `GET /api/v1/capabilities` with a five-second deadline. The server checks the configured provider, database setting and model files. It does not open a database connection, load weights, disclose credentials or probe quotas. The server remains responsible for enforcing all limits.
- Audit and comparison POSTs use native fetch, elapsed time, a 90-second client deadline and cancellation. There is no automatic browser retry. Aborting the wait cannot guarantee that server work or quota consumption stops.
- `contracts.ts` validates responses and imports with Zod. Citations must match the versioned source catalog including their exact URL. This checks source metadata only. The app renders plain text and separates advisory support from attribution. Imported content and claims remain untrusted.
- The browser only submits a comparison on explicit action. MiniLM classification and optional excerpt advice follow the Phase 7 contract. A bundled response shows a comparison when the API is unavailable.

## Phase 3 single-LLM baseline

1. FastAPI routes `POST /api/v1/audits` to `api/routes/audits.py`. Pydantic rejects extra fields, invalid ranges and empty descriptions. The 6,000-character description limit and a separate 4,000-token estimate both apply. The estimate includes the prompt and schema. Non-ASCII text and large requirements may reach it earlier.
2. At startup `main.py` creates one shared async HTTPX client only when live reviews are enabled and a key is configured. The route injects the provider, so tests can supply a fake. `providers/base.py` defines the contract. `providers/groq.py` owns authentication, model parameters, strict JSON Schema requests and translation of upstream errors.
3. `services/audit_service.py` sends separate system instructions and untrusted proposal JSON. The model has no tools, retrieval or database access. One call normally produces a draft. A connection failure or upstream 500, 502, 503 or 504 permits one retry after 500 ms within a 30-second total deadline. A provider 429 starts a cooldown. Invalid reports and read timeouts end the audit.
4. `schemas/audit.py` validates the draft. Each observation must occur verbatim in the description. The service sorts up to five findings from critical to low and returns up to five open questions. The server sets empty citations and `unverified` evidence status. Exact text matching cannot verify the model's interpretation, arithmetic or severity.
5. The response includes provider, model, prompt version, elapsed service time, attempt count and reported token usage. Logs record the outcome and metrics without proposal bodies, credentials or model output. Failed requests can lack usage data. No audit history is persisted.

`core/rate_limits.py` allows one in-flight review, ten attempts per rolling minute and thirty per rolling 24 hours. Each retry consumes capacity. Output is capped at 2,500 tokens. The input estimate is a heuristic. Groq can still reject requests under its organization-wide token limits. Local counters reset on restart and are independent across processes. Public use requires shared quotas and abuse controls.

## Phase 4 dense retrieval

The offline pipeline reads the reviewed JSON manifest and verifies the content hashes. PostgreSQL HTML and upstream Markdown are converted to prose by heading. Inline links become labels and fenced examples are excluded. Chunks stay within one heading. Long paragraphs use overlapping windows with a 40-token overlap. Short paragraphs share a chunk up to 240 tokens using the MiniLM tokenizer. Both encoders reject inputs beyond their own limits. A stable ID combines the source identifier with a hash of the heading and text.

The ingestion command runs the versioned SQL, upserts source metadata, removes obsolete chunks within each refreshed document and inserts missing model vectors in one transaction. Foreign keys remove corresponding obsolete embeddings. Removing a source from the manifest alone does not purge its stored records. Review retirements separately. The three tables live in the `archguard` schema. Each embedding is keyed by chunk, model and revision.

The optional `single_llm_rag` mode performs local embedding and database access on a worker thread within the audit deadline. Query text combines the proposal and supplied requirements. BGE uses a query instruction and CLS pooling. MiniLM uses mean pooling over one unpadded sequence. Both normalize 384-dimensional vectors. PostgreSQL ranks by exact cosine distance with a stable ID tie break. The baseline path skips retrieval entirely.

The five nearest chunks compete for three evidence slots under a 900-token evidence estimate and the existing 4,000-token overall estimate. Oversized candidates are skipped. The API reports retrieved and included counts. A request without any fitting evidence fails explicitly. No similarity threshold is assumed to establish relevance.

The model receives ephemeral IDs such as E1 and returns an array per finding. The server rejects duplicates and IDs outside that request's context. It resolves valid IDs to stored URLs, chunk IDs, source versions, hashes, headings and licenses. Empty lists produce `unverified`. The status `citation_validated` only confirms provenance. Without an approved semantic verifier, a plausible but unsupported claim can still pass. The model has no tools or database access.

## Phase 5 specialist workflow

The audit service routes only `multi_agent_rag` to the compiled LangGraph graph. Three independent nodes start from the same proposal. A request-local runtime carries the provider, deadline and capacity controls. The graph state accumulates reviewer results through a list reducer. No checkpointer, conversation memory, remote tracing or supervisor generation call is used.

The role definition supplies both the prompt and retrieval focus. Security searches OWASP. Scalability/database and reliability/cost use separate queries over PostgreSQL and Kubernetes. Each branch ranks five passages, tries to fit context into 1,200 estimated input tokens, then permits up to 1,600 if nothing fits. The shared embedding runtime is accessed serially per audit to avoid concurrent cold loads. At most two branches hold execution slots. Calls may overlap while awaiting Groq.

Each reviewer can return up to two findings and two questions. Each observation and citation is checked against that branch's own proposal and included passages. The aggregator processes successful branches in configured role order and sorts by severity. It merges findings only when all review fields match after whitespace normalization, unions citations by chunk ID and retains contributor names. Distinct impacts, recommendations and disagreements stay visible. No extra model call rewrites the report.

The shared 60-second deadline reserves up to half a second for branch cleanup and aggregation. Each branch handles expected retrieval, validation and provider failures independently. A provider cooldown prevents new dispatches. Already dispatched calls may finish. Zero successful branches raises a controlled error. A hard graph timeout returns 504. Native database or embedding work already running in a worker thread can finish after cancellation.

All modes share process-local rolling request and token reservations. A synchronous reservation on the event loop charges estimated input and maximum completion before dispatch. Provider-reported totals replace this charge when known. Failed attempts without usage retain their reservation. One specialist workflow can use one shared transient retry, four calls maximum. Retry accounting reports unknown token totals if a failed attempt lacks usage. Retrieval time in the report sums per-role measurements. End-to-end service latency is elapsed wall time, including concurrent work only once.

After a transient failure the reviewer releases its generation slot, waits at least 500 ms and waits for all first reviews to finish or be skipped. Only then can it compete for the retry. This protects initial coverage when capacity is tight. A slow peer can use up the remaining retry window.

## Phase 6 advanced modes

The original modes retain their prompts and dense retrieval behavior. The two new modes use the proposal and requirements as the query. They omit the specialist focus prefix to avoid retrieving generic guidance solely because a reviewer mentioned a topic. Specialist source allowlists still apply to both rankings. A single reviewer searches all sources. A missing dense index remains an operational failure.

1. Search exact pgvector neighbors and the local BM25 index for ten candidates each. BM25 case-folds words, preserves underscores, uses unique query terms and scores headings plus content with k1 = 1.2 and b = 0.75. The index caches one corpus revision per process. Its change detector scans sorted chunk IDs, source hashes and versions. Run ingestion separately between service runs.
2. Add reciprocal ranks with constant 60 and break ties by chunk ID. Run up to ten query-passage pairs sequentially on two ONNX CPU threads. The pair limit is 512 tokens, with query text shortened for reranking if it exceeds 256 tokens. The existing embedding limit still applies. Rank by raw logit and retain up to five above or equal to -6. Pack up to three passages within the existing prompt budget.
3. If all scores fall below the cutoff, send an empty evidence array. Resolve only in-scope IDs. A passage that exceeds the prompt budget can still cause a 422. The multi-review workflow uses the existing graph with stricter instructions to avoid unsupported risks.
4. Merge exact duplicates and union provenance. Advanced reviewers may also merge titles with cosine similarity at least 0.90 when observation, severity, category, recommendation, rationale, impact and trade-offs agree exactly. For the same severity and observation, flag remaining title/action similarities of at least 0.90/0.65 for human review. These exploratory cutoffs can miss paraphrases. Conflicting recommendations stay separate.
5. When requested, batch at most six findings in report order. Use only previously resolved passages. One 25-second verification attempt has a 4,000 estimated input limit and 1,000 completion limit. This stage follows generation and can extend total service time. It shares the process's daily and rolling token/request limits. No additional retry. A missing citation forces unverified support. A failed or misaligned batch returns an unverified check with no judgments. When the report contains no findings, verification makes no call.

The verifier uses the same model as generation. It distinguishes the design premise, technical support and action consistency. Provenance remains separate. Report metrics include verification, reviewer metrics exclude it. Optional calls may exhaust remaining capacity after a successful review. Live requests stay off by default.

## Target audit workflow

1. Validate input and capture incomplete requirements as unknowns. Enforce request and token budgets before reserving capacity for an audit.
2. For the baseline, use one reviewer with or without retrieval. For the multi-review workflow, dispatch three reviews within provider quotas and a shared deadline.
3. Use structured model outputs and validate each finding. Record per-review status and usage, including failed attempts.
4. Aggregate duplicates, prioritize severity using stated context and retain uncertainty or conflicting assessments.
5. Verify all references against supplied evidence. Advanced modes can request an advisory semantic check.
6. Build a structured report with prioritized actions, citations, limitations and audit status. Return partial findings explicitly when permitted by the workflow.

### Reviewer responsibilities

Security covers authentication, authorization, trust boundaries and data protection. Scalability and database covers traffic, bottlenecks, caching and persistence. Reliability and cost covers failure modes, availability, operations and resource trade-offs. Routing, deduplication, reference validation and report formatting should use deterministic logic wherever it is adequate. Additional LLM calls require evidence of value.

## Retrieval and ingestion

Perform offline ingestion from a license-approved allowlist. Normalize content, split by document structure and record chunk IDs, source URLs, headings, versions and licenses. Store document chunks and embeddings in PostgreSQL with pgvector. Start with dense retrieval and compare against BM25 in the advanced retrieval phase.

Hybrid retrieval retrieves independent semantic and lexical candidate sets, combines rankings with RRF and optionally reranks a bounded shortlist. Metadata filters constrain results to relevant source categories or technologies. PostgreSQL text ranking is not assumed to be BM25. The current small corpus uses an in-process Python BM25 index.

Embedding providers require consistent query and corpus models, dimensions and preprocessing. Switching models requires a separate compatible index or re-indexing. Model artifacts and runtime dependencies will be measured against local and hosted constraints.

## Data and contracts

`ArchitectureProposal` accepts a description and optional `ArchitectureRequirements`. `AuditReport` contains a summary, prioritized `Finding` objects, open questions and `AuditRunMetrics`. Each finding includes category, severity, rationale, impact, recommendation, trade-offs and evidence status. Each `Citation` resolves a stable chunk ID to server-owned source metadata.

PostgreSQL stores the corpus and evaluation metadata as needed. Live proposals should be transient initially. Revision comparison runs entirely within a request. Any future persistence requires approval.

## Phase 7 revision comparison

`POST /api/v1/comparisons` accepts two snapshots. Each carries its own proposal and submitted audit report. Validation bounds the report to six findings and 128,000 serialized bytes, checks duplicate references, reviewer attribution, matching modes and verbatim observations. These are structural checks. Treat all submitted metadata as untrusted, including HTTPS citation links. No URL is fetched. The response embeds the original findings including citations and reviewer roles, plus a deterministic reference derived from the finding and its index. IDs are local to an ordered report.

1. Run CPU work on a worker thread under the existing single-audit slot. MiniLM embeds the normalized title, observation, recommendation and impact. Long findings use mean pooling over windows. Empty sides skip encoding. The service returns 503 when required weights are unavailable.
2. Compare normalized vectors with cosine similarity. For compatible categories add 0.05 each for an identical observation or action, capped at 1. Database and scalability categories can match each other. Block conflicting underscored identifiers and near-identical titles that swap a subject repeated in the observation and recommendation. Hold out declared duplicates and competing candidates within 0.04 of the best score.
3. Maximize eligible weight with memoized dynamic programming over the previous index and the set of used current positions. Each side can remain unmatched. Six findings per side bound the search to at most seven rows of 64 masks. Scores never appear as confidence estimates.
4. Matched concerns default to unresolved. Compare severity separately. Category-related requirement differences and changed durations or machine counts can indicate changed risk. These are heuristics. A changed constraint does not prove that impact increased. A severity disagreement without a measured change requires review.
5. Require an explicit pair of English risk and safeguard statements for resolved or new. Current rules cover selected password, cookie, backup, persistence, API redundancy and column-index cases. Unsupported wording, missing text, partial reviews and configuration mismatches block definitive one-sided labels. Ambiguous splits or merges remain separate. More complex contradictions and cross-component scope require human review.
6. Optional verification selects at most two overlapping current sentences per unmatched old concern. Use one batch under the shared quotas with 4,000 estimated input tokens, 1,000 maximum output tokens and a 25-second timeout. Check every returned index and excerpt against its supplied sentences. Unclear responses require an empty excerpt. Reject an invalid batch as a whole. Failure or missing credentials preserve local results. No automatic retries.

## Deployment

React and Vite static frontend on Vercel Hobby, FastAPI on Vercel Hobby, Neon PostgreSQL with pgvector. Local Docker can provide reproducible database infrastructure. The design uses bounded request-scoped workflows, pooled database connections and external durable storage when needed. No long-lived background worker is assumed.

Keep the hosted bundle small by running ingestion offline. Benchmark local embeddings and hosted free embedding alternatives. If hosted inference is unavailable, maintain static example reports and explicit service-unavailable responses while diagnosing a compliant live deployment approach.
