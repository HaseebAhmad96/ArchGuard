# Requirements

## Objectives and scope

Develop a maintainable, original system that assists architecture decisions and demonstrates measurable AI engineering results. The MVP serves developers designing web applications, REST APIs and database-backed systems. AI/ML pipelines and inference architectures are a later extension.

## Functional requirements

| ID | Requirement | Release scope |
| --- | --- | --- |
| FR-01 | Accept a text proposal and context including application type, expected traffic, users, budget, availability, stack and performance needs. Allow unknown or unspecified context. | MVP |
| FR-02 | Generate structured findings with severity rationale, impact, recommendations, trade-offs and prioritized actions. | MVP |
| FR-03 | Provide a single-LLM baseline and selectable provider/model configuration. | MVP |
| FR-04 | Ingest a curated and licensed corpus with document provenance, version and section metadata. Provide dense retrieval and source citations. | MVP |
| FR-05 | Orchestrate specialized reviews with LangGraph and aggregate findings. | MVP |
| FR-06 | Validate citation IDs against retrieved evidence and show unsupported findings or limitations. | MVP |
| FR-07 | Provide benchmark fixtures, reproducible execution and measured results for three audit configurations. | MVP |
| FR-08 | Offer a portfolio UI with predefined examples and bounded custom audits. | MVP |
| FR-09 | Compare BM25 and dense retrieval, fuse rankings with RRF, add reranking and metadata filters, then evaluate individual contributions. | Advanced |
| FR-10 | Compare architecture revisions and classify resolved, unresolved, new and changed risks. | Advanced |
| FR-11 | Evaluate semantic evidence support beyond reference validity. | Advanced |
| FR-12 | Add SSE progress where useful and persistent audit history if justified. | Later |
| FR-13 | Support AI/ML systems and data pipelines using a dedicated knowledge corpus and benchmark cases. | Later |

## Non-functional requirements

- Monetary cost must remain PKR 0, including development, inference and hosting. All external services must be verified against the no-payment-card and no-paid-fallback requirements.
- The public demo must enforce server-side input limits, request and token budgets, concurrency bounds and timeouts, with a clear response when quotas are unavailable. Predefined examples remain accessible when live audits cannot run.
- Store credentials only in secure environment configuration. Avoid logging confidential proposal text, evidence prompts or secrets by default. Warn visitors to use non-sensitive proposals and disclose third-party processing.
- Validate all input and model output. Limit retries and handle invalid outputs, provider outages and partial reviewer failures explicitly.
- Use versioned schemas and a clear API contract. Include source provenance, uncertainty and known limitations in reports. Avoid numeric architecture ratings and uncalibrated confidence scores.
- Preserve attribution and license notices for dependencies, models and corpus sources. Record document versions and exclude unapproved sources.
- Keep code maintainable, typed and testable. Use deterministic tests for critical paths, including provider failure, citation checks and quota enforcement.
- Respect free-tier storage, CPU, memory, execution and request quotas. Test deployment compatibility before committing to a hosting or model choice.

## Advanced evidence requirements

- Preserve the original three audit modes. Advanced modes must combine both retrieval methods, respect source filters and distinguish abstention from a failed index.
- Keep citations tied to supplied passages. Expose advisory judgments separately from provenance. Reject unknown citation IDs and prevent unsupported verifier output from dropping findings.
- Preserve reviewer attribution and evidence on merges. Keep ambiguous matches available for inspection.
- Measure the quality and operational impact of each configuration, including unanswered queries, failed calls and unavailable usage.

## Revision comparison requirements

- Compare two supplied audit snapshots without retaining proposal history. Validate observations, preserve citations and contributors, show changed requirements, severity direction, reasons and excerpts.
- Classify resolved, unresolved, new, changed and needs_review. Never infer resolution from absence alone. Report incomplete coverage and incompatible review settings.
- Keep matching deterministic and one-to-one. Require manual review for ambiguous duplicates. Work without live credentials. Any optional provider advice must be bounded, quote-checked and unable to overwrite local classifications.

## Portfolio frontend requirements

- Support desktop and mobile navigation, keyboard interaction, light and dark themes and four recorded examples plus a saved revision pair. Examples and evaluation must remain usable with the API unavailable.
- Validate proposal fields, explain the retrieval window and disclose Groq processing. Show all five modes and gate submission on current configuration. Make advisory verification explicitly optional.
- Display elapsed time, cancellation, actionable errors and retry guidance. Preserve partial reports, missing evidence, open questions, attribution and usage. Allow filtering by severity and category and inspection of individual recommendations.
- Keep custom designs in memory. Warn about refresh and plaintext exports. Validate imported snapshots, permit only catalog citations and show side-by-side changes, evidence and unresolved uncertainty.
- Distinguish development measurements from held-out evaluation. Provide tables alongside charts.

## Acceptance criteria for the MVP

- A visitor can enter a valid proposal, get a report, and open citations for supported findings; invalid input produces actionable errors.
- The baseline and multi-review workflows can run under explicitly configured free-tier request budgets; errors yield a clear partial or failed status.
- Every emitted citation resolves to a retrieved, provenance-tracked source. Unsupported claims are explicitly identified.
- The benchmark can run against versioned fixtures and record actual metrics and failures for each implemented configuration. The fully optimized RAG comparison is completed alongside the advanced retrieval work.
- Public deployment is functional within verified free allowances. The example reports remain available during live quota exhaustion.
