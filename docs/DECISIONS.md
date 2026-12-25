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
| D-009 | Maintain supervised development and meaningful Git history. | Major features and critical decisions need approval; review, test, document and commit substantial work. GitHub connection is deferred by the user. |

## External service candidates

The following official sources were reviewed during initial planning. Limits can change. These are proposed choices, pending account-specific verification of payment requirements, model licenses, provider terms and quotas before use.

| Candidate | Published free-tier details | Decision |
| --- | --- | --- |
| [Groq](https://console.groq.com/docs/rate-limits) | Free tier, model-specific request/token caps; [paid upgrade requires payment](https://console.groq.com/docs/billing-faqs). [Data controls](https://console.groq.com/docs/your-data) are available. | Primary LLM candidate. Verify model availability, account requirements and data settings. |
| [OpenRouter](https://openrouter.ai/collections/free-models) | Free variants without purchased credits have 20 RPM and 50 RPD; free model availability changes. | Secondary candidate. Pin free model IDs for experiments and allow only explicitly approved free variants. |
| [Gemini](https://ai.google.dev/gemini-api/docs/billing) | Free access to selected models for eligible projects with billing disabled; model-specific [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits). Free content may be used to improve products per [pricing](https://ai.google.dev/gemini-api/docs/pricing). | Candidate for LLM or embeddings. Require unbilled project and non-sensitive input. |
| [Neon](https://neon.com/pricing) | No credit card required, $0 tier with 1 GB Postgres storage, 100 CU-hours/month and 5 GB egress/project; [pgvector supported](https://neon.com/docs/extensions/pgvector). Free compute scales to zero after inactivity per [plan docs](https://neon.com/docs/introduction/plans). | Preferred database candidate. Use pooling and account for cold starts and storage limits. |
| [Vercel Hobby](https://vercel.com/docs/plans/hobby) | Personal/non-commercial use per [terms](https://vercel.com/legal/terms). [Functions](https://vercel.com/docs/limits) have 2 GB memory / 1 vCPU, 300-second maximum duration with Fluid compute; [FastAPI](https://vercel.com/docs/frameworks/backend/fastapi) has a standard 500 MB uncompressed bundle limit. | Preferred frontend/backend candidate for personal portfolio, pending card-free account eligibility and deployment smoke test. |
| [GitHub Actions](https://docs.github.com/en/actions/concepts/billing-and-usage) | Standard hosted runners free for public repositories; private repositories have included allowances. | Preferred CI. Use standard runners and bounded artifact retention. |
| [Voyage AI](https://docs.voyageai.com/docs/pricing) | Model-dependent free token allowances, usage-based charges beyond allowances. | Conditional candidate. Use only if no payment method is required and overages are blocked. |

Render is deferred unless card-free deployment is established and Vercel proves unsuitable. Do not activate paid plans or provide payment card information for any service.

## Models and sources to evaluate

- [BGE Small English v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5), MIT model license. A local embedding candidate; measure quality, CPU latency, RAM and bundle size.
- [BGE Reranker Base](https://huggingface.co/BAAI/bge-reranker-base), MIT model license. Compare candidate reranking quality and runtime; evaluate lighter candidates if deployment constraints require them.
- [OWASP Cheat Sheet Series](https://owasp.org/projects/cheat-sheet-series), CC BY-SA 4.0. Retain provenance, attribution and required notices, and comply with applicable share-alike terms.
- [PostgreSQL documentation](https://www.postgresql.org/about/licence/), PostgreSQL License. Preserve the required notices in copies. Record document version and section.

No provider or model is locked in yet. Verify third-party dependency licenses and selected model terms before installation or redistribution; record the outcomes here in the associated implementation phase.
