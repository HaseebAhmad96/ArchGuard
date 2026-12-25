# Evaluation methodology

## Research questions

Does RAG improve issue identification and citation quality? Does specialization and optimized RAG improve the quality enough to justify latency and API usage? Which retrieval changes help on this corpus?

## Configurations

1. Single LLM, proposal and business requirements, no retrieved evidence.
2. Single LLM with basic RAG.
3. Multi-agent workflow with optimized RAG (dense + BM25 + RRF + reranking where validated).

Use the same fixed model/version, generation settings, fixtures, report schema and evaluation rubric wherever possible. Record exceptions, including provider changes. Use additional ablations with single-review optimized RAG and multi-review basic RAG to distinguish retrieval and orchestration effects. Do not use random model routing in controlled comparisons.

## Dataset

Start with approximately 20–30 original, manually annotated proposals within the web/API/database domain. Include different traffic and budget constraints, flawed designs, sound designs, missing requirements and revision pairs. Record expected findings with rationale, severity, relevant evidence IDs and acceptable variations. Keep development examples distinct from held-out assessment cases. Document human review and disagreements.

Create separate retrieval query labels with relevant chunk or source IDs, with clear annotation criteria. Version the dataset and corpus, including source licenses, snapshot dates and chunking parameters. Avoid confidential or real proprietary architecture details.

## Metrics

| Metric | Definition |
| --- | --- |
| Issue precision | Matched valid findings / all generated findings. |
| Issue recall | Matched expected findings / all expected findings. |
| Issue F1 | Harmonic mean of precision and recall. |
| Retrieval Recall@K | Relevant labeled items retrieved among top K / all labeled relevant items, averaged across applicable queries. |
| Mean reciprocal rank | Mean reciprocal rank of the first relevant result, with zero for misses. |
| Faithfulness | Fraction of scorable evidence-dependent claims supported by the supplied evidence using a documented review rubric. |
| Citation accuracy | Fraction of emitted citations with valid provenance and evidence that supports the associated claim. Track citation coverage separately. |
| Latency | End-to-end time; report distribution, including median and p95 where sample size permits, and optionally per-stage timing. |
| Token consumption | Actual input and output tokens from provider usage metadata, including retries; mark unavailable values explicitly. |
| API request count | Count attempted requests including errors and retries, broken down by role and provider. |
| Failure recovery rate | Recoverable injected or observed failures successfully recovered / eligible attempted recoveries. Track partial and failed audits separately. |

For issue metrics, use one-to-one matching to expected concerns, document rules for paraphrases and granularity, and adjudicate plausible unlisted issues. Specify zero-denominator behavior in the scoring implementation; report counts and exclusions. For citation-dependent metrics, the no-retrieval configuration can be inapplicable and should be reported as such when no citations exist.

## Experiment procedure

Freeze evaluation fixtures, corpus snapshots, prompt versions, model IDs and inference settings. Record experimental configuration, commit SHA, timestamps, execution environment, failures, retry behavior and quota limitations. Run repeated trials as free quotas permit; report sample sizes and variance or uncertainty. Capture results in machine-readable artifacts and summarize them here. Consider mock/fault-injection tests for reproducible failure cases, with those results reported distinctly from live-provider outages.

Compare embeddings and rerankers by Recall@K, MRR, latency, resource consumption and deployment feasibility. Tune parameters with development data before running held-out experiments. Record unsuccessful experiments and performance costs as well as improvements.

## Results

No benchmark experiments have run. No measured results are available yet.
