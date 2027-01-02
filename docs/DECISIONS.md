# Technical decisions

## Accepted initial decisions

| ID | Decision | Rationale and trade-offs |
| --- | --- | --- |
| D-001 | Start with web applications and REST APIs. Add AI/ML architecture later. | A narrower domain makes the corpus, benchmarks and severity criteria achievable. The extension requires additional evidence and cases. |
| D-002 | Develop a modular monolith with FastAPI and React. | Clear responsibilities, straightforward local testing and a small deployment surface. Independent services can be extracted when justified. |
| D-003 | Use Python 3.12 with uv. | Mature dependency compatibility and Vercel support. The installed Python 3.15 remains usable for other projects. |
| D-004 | Use three primary reviewers in LangGraph after the single-LLM baseline. | Distinct review responsibilities and lower call count than an agent per task. Use deterministic routing, validation and formatting wherever sufficient. |
| D-005 | Evaluate dense retrieval followed by BM25, RRF and reranking. | A staged approach enables ablation experiments and identifies the quality/latency contribution of each technique. |
| D-006 | Use PostgreSQL with pgvector as the planned store. | Relational and vector data in one database, fewer services. SQLAlchemy and Alembic are planned subject to the database design and integration needs. |
| D-007 | Use a card-free, free-only service policy. | Avoids financial exposure. Enforce hard usage limits and show unavailable or example reports when quotas run out. |
| D-008 | Offer sample and quota-limited custom audits publicly. | Recruiters can experience the app even during quota exhaustion. Persistent user accounts and audit history require further justification. |
| D-009 | Maintain supervised development and meaningful Git history. | Major features and critical decisions need approval; review, test, document and commit substantial work. The authorized GitHub remote is `HaseebAhmad96/ArchGuard`. |
| D-010 | Keep separate backend and frontend project roots within one repository. | Each uses its native package manager and lockfile. Independent builds simplify deployment and CI, while interface changes remain in the same Git history. |
| D-011 | Version REST routes under `/api/v1` and use a same-origin development proxy. | The browser can use relative API paths with minimal local setup. The health endpoint is process liveness; service readiness and production routing will be defined later. |
| D-012 | Use Pydantic Settings for backend environment configuration and Ruff/Pytest plus ESLint/TypeScript for quality checks. | Typed settings and repeatable checks catch common configuration and code errors early. Provider-specific settings and dependencies are added only with their features. |

## Phase 2 dependency verification

The locally installed runtime is Python 3.12.14 and Node.js 24.22.1. The backend and frontend lockfiles record the resolved versions and package sources. Verified license metadata for the direct dependencies includes MIT (FastAPI, Pydantic, Pydantic Settings, Pytest, Ruff, React, Vite, ESLint and associated frontend tooling), BSD-3-Clause (Uvicorn and HTTPX) and Apache-2.0 (TypeScript). These are freely usable dependencies with applicable notice obligations. No account or paid API is needed for the scaffold. Dependency installation reported zero npm audit vulnerabilities at the time of installation.

ESLint was changed to the active v10 release during scaffolding after the first install warned that v9 had reached end of life. See [ESLint version support](https://eslint.org/version-support/) and [TypeScript ESLint compatibility](https://typescript-eslint.io/users/dependency-versions/). npm warned about an esbuild installation script pending an explicit allow-list entry; the Vite build succeeded using the installed native package, without granting further script permissions.

## Phase 3 decisions

**D-013. Use Groq Free with `openai/gpt-oss-120b` for the baseline.** The project owner confirmed Free access and supplied a private API key. Live requests succeeded. The [model release](https://openai.com/index/introducing-gpt-oss/) identifies the Apache 2.0 license and usage policy. Hosted use also follows the [Groq agreement](https://console.groq.com/docs/legal/services-agreement), including account eligibility and minimum age. ArchGuard runs hosted inference and distributes no weights.

At adoption the [published Free limits](https://console.groq.com/docs/rate-limits) were 10 requests/minute, 100 requests/day, 8,000 tokens/minute and 200,000 tokens/day. Check the organization console for actual limits. Keep the account on [Free](https://console.groq.com/docs/billing-faqs) with no payment method. The client cannot detect a billing plan change. There is no secondary provider, paid fallback or automatic upgrade. Use non-sensitive inputs only. [Groq data controls](https://console.groq.com/docs/your-data) describe possible temporary retention for abuse monitoring and reliability, including exceptions up to 30 days. Zero data retention is not assumed.

**D-014. Keep a small provider contract and validate model output twice.** HTTPX (BSD-3-Clause) moved from development to runtime with the same locked version. Groq [structured outputs](https://console.groq.com/docs/structured-outputs) constrain JSON shape. Local Pydantic checks and exact excerpt matching catch additional failures. A rejected draft costs an attempt and yields no report. No repair call, fabricated citations or automatic model switching. A second adapter requires separate approval and free-tier verification.

**D-015. Use process-local limits during development.** This avoids a database dependency for one local process. Restarting or scaling out resets or duplicates the allowance. Revisit shared enforcement before deployment.

## Phase 4 decisions

**D-016. Keep retrieval local.** Use the [pgvector image](https://github.com/pgvector/pgvector) 0.8.1 with PostgreSQL 17 in Docker Compose, bound to loopback. Local [Docker Desktop](https://docs.docker.com/subscription/desktop-license/) is free for education and personal use. No Neon project, remote database or hosted embedding service was provisioned. Require a fresh review before hosted deployment. Exact cosine ranking avoids approximate-index tuning for the initial corpus.

**D-017. Compare on shared text.** Use the same heading-aware chunks for both 384-dimensional models. The original 300-token target would exceed MiniLM's standard 256-token window. Target 240 tokens and reserve room for special tokens. Use 40 tokens of overlap only within oversized paragraphs. A JSON manifest supports structured source metadata without a YAML loader. See [attribution](../knowledge/ATTRIBUTION.md) for notices and changes.

**D-018. Bound evidence and preserve a control.** The default request keeps the original prompt, model, generation settings and schema supplied to Groq. The RAG variant uses one additional local query embedding and exact database lookup. It restricts citations to the subset of retrieved passages actually sent. The input budget is heuristic. Long query representations fail visibly instead of discarding the end. A later evaluation can test multi-query retrieval and relevance filtering.

**D-019. Keep the runtime small enough to measure.** Use Psycopg and one versioned SQL migration, with explicit connections for this single-audit process. The locked direct additions include Psycopg with binary support (LGPL-3.0-only), NumPy and psutil (BSD-3-Clause), Beautiful Soup and ONNX Runtime (MIT), and Hugging Face Tokenizers (Apache-2.0). No binaries or weights are vendored. Keep upstream notices with any redistributed binaries. Recheck runtime size and memory on the final deployment platform.

**D-020. Select MiniLM as the initial RAG default.** On the [development queries](EVALUATION.md#phase-4-retrieval-experiment), MiniLM retained more labeled material under the evidence budget and used less memory and time. Its 256-token window limits longer proposals. BGE remains explicitly selectable with 512 tokens. Neither model automatically falls back to another model. Revisit the choice on a larger, independently labeled dataset with realistic long proposals.

## Phase 5 decisions

**D-021. Use three specialist nodes with a deterministic supervisor.** [LangGraph](https://github.com/langchain-ai/langgraph) 1.3.6 runs locally under MIT. We use its state graph and list reducer. The installed LangSmith client (MIT) is used only to disable tracing during graph execution. We do not provision hosted services. There are no supervisor, summarizer or verification generation requests. Shared prompts and parameters are centralized in the reviewer definitions to avoid drift.

**D-022. Reserve capacity before generation.** The local [Groq Free](https://console.groq.com/docs/rate-limits) guard allows one audit, ten attempts per minute and thirty per day, with rolling estimates capped at 8,000 tokens per minute and 200,000 per day. Two reviewer slots permit overlap. The 1,200-token target may grow to 1,600 when no complete passage fits. Three maximum-size reservations including 1,000 output tokens each consume 7,800 estimated tokens. A retry requires fresh capacity. An account-wide limit can still be reached earlier. Process-local estimates do not replace a shared deployment quota.

**D-023. Fail visibly and preserve dissent.** Retain completed reviews when peers time out or fail validation. Expose branch outcomes and provenance. Merge only whitespace-equivalent review fields. Similar wording with different implications remains visible. This favors traceability and can leave semantic duplicates.

## External service candidates

The following official sources were reviewed during initial planning. Limits can change. These are proposed choices, pending account-specific verification of payment requirements, model licenses, provider terms and quotas before use.

| Candidate | Published free-tier details | Decision |
| --- | --- | --- |
| [OpenRouter](https://openrouter.ai/collections/free-models) | Free variants without purchased credits have 20 RPM and 50 RPD; free model availability changes. | Secondary candidate. Pin free model IDs for experiments and allow only explicitly approved free variants. |
| [Gemini](https://ai.google.dev/gemini-api/docs/billing) | Free access to selected models for eligible projects with billing disabled; model-specific [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits). Free content may be used to improve products per [pricing](https://ai.google.dev/gemini-api/docs/pricing). | Candidate for LLM or embeddings. Require unbilled project and non-sensitive input. |
| [Neon](https://neon.com/pricing) | No credit card required, $0 tier with 1 GB Postgres storage, 100 CU-hours/month and 5 GB egress/project; [pgvector supported](https://neon.com/docs/extensions/pgvector). Free compute scales to zero after inactivity per [plan docs](https://neon.com/docs/introduction/plans). | Preferred database candidate. Use pooling and account for cold starts and storage limits. |
| [Vercel Hobby](https://vercel.com/docs/plans/hobby) | Personal/non-commercial use per [terms](https://vercel.com/legal/terms). [Functions](https://vercel.com/docs/limits) have 2 GB memory / 1 vCPU, 300-second maximum duration with Fluid compute; [FastAPI](https://vercel.com/docs/frameworks/backend/fastapi) has a standard 500 MB uncompressed bundle limit. | Preferred frontend/backend candidate for personal portfolio, pending card-free account eligibility and deployment smoke test. |
| [GitHub Actions](https://docs.github.com/en/actions/concepts/billing-and-usage) | Standard hosted runners free for public repositories; private repositories have included allowances. | Preferred CI. Use standard runners and bounded artifact retention. |
| [Voyage AI](https://docs.voyageai.com/docs/pricing) | Model-dependent free token allowances, usage-based charges beyond allowances. | Conditional candidate. Use only if no payment method is required and overages are blocked. |

Render is deferred unless card-free deployment is established and Vercel proves unsuitable. Do not activate paid plans or provide payment card information for any service.

## Phase 7 decisions

- Accept caller-supplied snapshots and avoid storing architecture history. This reduces privacy exposure and allows repeatable comparisons without paying the generation cost twice. Callers remain responsible for report authenticity and comparing the same system.
- Use the existing MiniLM model and a small exact assignment algorithm. Greedy selection can consume another finding's best match. The six-finding limit keeps the assignment search small without installing a solver.
- Prioritize avoiding false resolutions. Require explicit evidence of remediation or introduction. The cost is frequent abstention on unfamiliar wording. Keep Groq Free advice opt-in, quote-checked and separate from final status.
- The initial 0.70 threshold missed paraphrases. The revised 0.60 threshold and component checks use development observations. Reassess them on a separate set in Phase 9. No new provider, package, database migration or credential.

## Phase 6 decisions

- Keep the baseline default and offer advanced retrieval explicitly. A small local BM25 index avoids another service. RRF combines ranks without calibrating two unrelated raw score scales. A larger corpus would warrant measuring index refresh cost and database-side lexical alternatives.
- The public [cross-encoder/ms-marco-MiniLM-L6-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/tree/233902d25c440f23af6f7d6e94d2946bac0bee0a) model card declares Apache 2.0. The pinned ONNX file (91,011,230 bytes) and tokenizer (711,396 bytes) downloaded anonymously from Hugging Face without a payment method. Verify both SHA-256 values on download. No hosted inference, account, new dependency or model redistribution. Hugging Face receives artifact requests only. The model is trained for search relevance and cannot establish technical truth.
- The local reranker improved packed passage recall but increased memory and latency. Keep it optional pending deployment measurements. The -6 logit cutoff is model-specific and requires reevaluation with a new model or domain.
- Shadow verification reuses the approved Groq Free model. Avoid automatic suppression because self-review can reproduce generation errors. The user explicitly approved the additional batched request. Keep raw runs private and publish scores for synthetic material only.

## Models and sources to evaluate

- [BGE Small English v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5), MIT model license. A local embedding candidate; measure quality, CPU latency, RAM and bundle size.
- [BGE Reranker Base](https://huggingface.co/BAAI/bge-reranker-base), MIT model license. Compare candidate reranking quality and runtime; evaluate lighter candidates if deployment constraints require them.
- [OWASP Cheat Sheet Series](https://owasp.org/projects/cheat-sheet-series), CC BY-SA 4.0. Retain provenance, attribution and required notices, and comply with applicable share-alike terms.
- [PostgreSQL documentation](https://www.postgresql.org/about/licence/), PostgreSQL License. Preserve the required notices in copies. Record document version and section.

Groq and GPT-OSS 120B are the only approved live baseline configuration. Verify other third-party licenses and terms before adoption and record the outcomes here.

## Phase 8 decisions

- Use React state, React Router hash navigation, Tailwind and CSS variables. Hash navigation supports static hosting without per-page rewrite rules. No browser persistence or hosted analytics. Exported JSON is plaintext and can contain sensitive input.
- Suggest basic single-review RAG based on the Phase 5 development set. Keep the plain API default, advanced modes experimental and live generation disabled by default. Only explicit requests can send a proposal to Groq. The optional comparison advice switch is independent of audit verification.
- Bundle four recorded reports on synthetic proposals and a synthetic revision pair. The UI checks exact source metadata from the local catalog, so future corpus changes can invalidate older exports. This avoids opening arbitrary links supplied by imports. Human review is still necessary.
- Use native fetch with elapsed time and cancellation. The API has no progress event stream. Configuration discovery is intentionally shallow to preserve cheap startup. Process-local limits remain insufficient for a multi-instance public service.
- The npm registry metadata and lockfile record MIT licenses for React Router, Recharts, React Is, Tailwind, Zod, Testing Library, jsdom, Prettier and Vitest. Lucide React is ISC with upstream notices. Playwright Test is Apache-2.0. These local libraries require no paid API, account or payment card. Vite emits dependency attribution in `dist/licenses.txt`. No new external service was adopted.
