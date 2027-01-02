# Roadmap

Each implementation phase requires a purpose, approach, alternatives, planned file changes, acceptance criteria and approval. Afterward run relevant checks, document decisions and commit meaningful work.

| Phase | Deliverable | Exit criteria |
| --- | --- | --- |
| 1 | Requirements and project documentation | Approved scope, constraints, persistent docs and local Git repository. |
| 2 | Architecture refinement and scaffolding | Pinned Python environment, package layout, API health endpoint, frontend shell and a working test/lint workflow. |
| 3 | Single-LLM baseline | Provider interface, validated reports, bounded calls, mocked failure tests and recorded live smoke test when a free key is available. |
| 4 | Basic RAG | Licensed corpus, reproducible ingestion, stable chunk IDs, dense retrieval, citation validation and initial retrieval measurements. |
| 5 | Multi-agent workflow | Three specialized reviewers, aggregation, partial failure behavior and request accounting through LangGraph. |
| 6 | [Advanced retrieval and evidence verification](EVALUATION.md#phase-6-advanced-retrieval-and-evidence-verification) | BM25, RRF, reranking and metadata filtering evaluated individually; semantic citation support checked and measured. |
| 7 | [Revision comparison](EVALUATION.md#phase-7-revision-comparison) | Validated classification of resolved, unresolved, new and changed findings on paired proposals. |
| 8 | Portfolio frontend (implemented) | Proposal form, offline examples, report and comparison views, evaluation dashboard, keyboard and responsive checks, progress, error and quota states. |
| 9 | Evaluation and optimization | Reproducible benchmark of three configurations, retrieval ablations, performance/error analysis and documented actual results. |
| 10 | Deployment and portfolio documentation | Card-free, zero-cost deployment verified with live smoke tests, CI and a public demonstration; publish a meaningful milestone release. |
| Later | AI/ML system support and optional features | Dedicated corpus and benchmark cases; authenticate users or persist audits only upon justified benefits and approved scope. |

GitHub is connected to the authorized `HaseebAhmad96/ArchGuard` repository. Use feature branches for major implementations and version tags/releases for major milestones after verification.
