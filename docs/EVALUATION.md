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

## Phase 3 live smoke checks

These are development examples used to tune the prompt. Exclude them from held-out quality measurements. No benchmark, citation evaluation or comparison with RAG has run.

On 2026-12-26 the local Windows backend used Python 3.12, FastAPI in process, Groq Free and `openai/gpt-oss-120b`. The [synthetic cases](../backend/scripts/smoke_audits.py) exercise a single server with four-hour recovery, a small static schedule with a zero budget and an underspecified PostgreSQL API. Reproduce the final configuration at commit `11cb455` using the [live check instructions](../README.md#try-a-live-audit-locally). Generation used strict structured output, temperature 0.2, low reasoning effort, a 2,500-token completion cap and no retrieval. Responses can vary.

Each row was one provider attempt. Service latency includes model access and validation, excluding client transport and application startup. Token counts come from Groq. The final prompt was `baseline-v4`.

| Case | HTTP | ms | Input tokens | Output tokens | Review |
| --- | --- | ---: | ---: | ---: | --- |
| Recovery | 200 | 1,125 | 721 | 497 | Two high reliability findings. Asked for the availability measurement window. |
| Schedule | 502 | 2,110 | Unknown | Unknown | Groq returned HTTP 400. No automatic retry. Cause unconfirmed. |
| Schedule, separate manual run | 200 | 3,860 | 740 | 634 | Two findings. Overstated the impact of a CDN outage and inferred a manual rebuild without support. |
| Sparse | 200 | 843 | 704 | 156 | Zero findings and five questions about missing requirements and controls. |

The script stops on an error. After the schedule rejection, the remaining two cases were run separately. The successful reports contained only unverified findings with empty citations. A valid excerpt can still support a weak inference. For example, whether a CDN outage breaches 95% availability depends on outage duration and the measurement window.

### Earlier development runs

| Prompt | Case | HTTP | ms | Input / output tokens | Observation |
| --- | --- | ---: | ---: | ---: | --- |
| v1 | Recovery | 502 | 1,797 | 579 / 654 | Local validation rejected an observation absent from the input. |
| v1 | Recovery, manual rerun | 200 | 1,625 | 579 / 662 | Treated the total user count as concurrent users. |
| v2 | Recovery | 200 | 1,968 | 632 / 578 | Asked about concurrency after clarifying user count and excerpt instructions. |
| v2 | Schedule | 200 | 2,063 | 651 / 732 | Three findings including unsupported authentication assumptions. |
| v2 | Sparse | 200 | 859 | 615 / 216 | No findings. |
| v3 | Recovery | 200 | 1,266 | 690 / 500 | Invented a monthly period and miscalculated downtime. |
| v3 | Schedule | 200 | 1,000 | 709 / 249 | No findings after emphasizing material impact and budget. |
| v3 | Sparse | 200 | 1,265 | 673 / 191 | No findings. |

The v3 report claimed roughly 52 seconds of downtime per month at 99.99% availability. For a 30-day month the allowance is 30 × 86,400 × 0.0001 = 259.2 seconds. The proposal supplied no period. Version 4 asks for missing periods and avoids model-computed downtime. Earlier prompts were exploratory edits. Only v4 is frozen in the implementation commit. These few observations cannot establish a change in accuracy or reliability.
