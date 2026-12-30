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

## Phase 5 specialist comparison

On 2026-12-30 we compared the three workflows on Windows, Python 3.12, the Phase 4 corpus and MiniLM. [Cases](../backend/evaluation/workflow_cases.json) and [closed-label rules](../backend/evaluation/workflow_rubric.md) were committed before inference in `199feb6`. Each workflow received the same six synthetic proposals without the expected labels. The generation model was Groq Free `openai/gpt-oss-120b` at temperature 0.2 and low reasoning effort. The baseline and RAG prompts were baseline-v4 and rag-v1. The specialists used specialists-v1 with separate filtered retrieval and a 1,000-token completion cap per role. Single reviews retained their 2,500-token cap.

The [live runner](../backend/evaluation/compare_workflows.py) writes private JSONL files under `backend/.cache/`. Reproduce only with a fresh allowance, an initialized index and explicit live opt-in. From `backend/` run `uv run --locked python -m evaluation.compare_workflows controls --remaining 12`, then wait at least 61 seconds after the last request before running `uv run --locked python -m evaluation.compare_workflows specialists --remaining 18`. The groups share a 30-attempt target. The runner refuses to overwrite existing files. After a cooldown, use `--resume` with the actual remaining allowance to skip cases with a recorded outbound attempt. Account for other activity separately. The first control pair was run during development before adding resume support. The final implementation is in `b3c814d`.

For offline reproduction run `uv run --locked python -m evaluation.score_workflows` against the [reviewed observations](../backend/evaluation/results/workflows.json). Label numbers are one-based within a case. A repeated label contributes an unmatched prediction and a duplicate. An unlisted finding has a null label. Scoring is manual matching by the development assistant with deterministic arithmetic. No independent adjudication or statistical significance is claimed.

### Phase 5 results

| Mode | Complete | Matched / predicted | Precision | Recall | F1 | Median service ms | Known tokens (reports) | Calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Single LLM | 5/6 | 6/6 | 1.000 | 0.857 | 0.923 | 3,844 | 5,875 (5) | 6 |
| Single LLM + RAG | 6/6 | 7/8 | 0.875 | 1.000 | 0.933 | 2,937.5 | 10,359 (6) | 6 |
| Three specialists + RAG | 5/6 | 6/17 | 0.353 | 0.857 | 0.500 | 6,984 | 15,517 (5) | 18 |

Seventeen specialist predictions included three repeated matches (index, volatile orders and overspending) and eight unmatched predictions. Five unmatched findings came from the control alone, including hypothetical growth beyond the CDN allowance. The budget case also elicited unsupported security and recovery assumptions. Counted duplicates here are repeated matches to expected issues. Unlabeled predictions may also overlap. No exact text merges occurred.

The single RAG reviewer cited four passages across two of eight findings. Specialists cited six passages across six of seventeen findings. All emitted references resolved to supplied passages. Semantic accuracy was not scored. There were no partial live reports. Failed runs counted toward label misses and attempts. Latencies cover returned reports only. Token counts for failed calls were unavailable. Each mode ran once per case with varying provider latency. These observations support retaining the simpler option and testing abstention and semantic duplication before increasing orchestration complexity.

### Phase 5 limitations

The plain baseline's lookup request received Groq HTTP 400 and surfaced as 502. The cause was unconfirmed. Its unknown usage kept the conservative reservation, so the next RAG attempt returned a local 429 before dispatch. After the cooldown we ran that unattempted case once. The blocked request consumed no provider quota. The failed baseline contributes a missed label, and its unreported usage and service time are excluded from totals and latency statistics.

The specialist lookup report flagged the same index twice. Both reviewers described slow full scans and recommended the same B-tree index. They used different impact and trade-off text, so the conservative merger kept both. The second prediction counts as a duplicate. The single-review RAG control raised a speculative free-tier overrun despite explicit usage within limits.

In the live specialist failover case two reviewers experienced transient provider failures. A retry took the third reservation, the remaining reviewer was blocked by local capacity and no reviewer succeeded. The API returned 429 after three outbound attempts. This case counts as a miss with unknown usage. It motivated a change to retry scheduling after the live run. The recorded measurements describe the original scheduling policy.

Offline failure injection covers one transient error followed by success and two simultaneous transient errors competing for one retry. One of these two workflows recovered fully and the other returned a partial report. This tiny controlled test checks policy behavior only. No provider reliability estimate follows from it. The later regression test in `541c3ff` confirms that three available attempts now reach three distinct roles before retries. This scheduling change was tested offline after using the full 30-attempt allowance.

## Phase 4 retrieval experiment

Local Windows run on 2026-12-27 with Python 3.12, two ONNX CPU threads per session, PostgreSQL 17 and pgvector 0.8.1. Reproduce with implementation `a99637c` and the [setup steps](../README.md#set-up-local-retrieval). The [18 sources](../knowledge/sources.json) yielded 678 chunks, maximum 240 tokens, and 1,356 embeddings. The embedding and insertion stages took 40.93 s for BGE and 19.99 s for MiniLM. Repeating ingestion generated zero new vectors. Total relation size including indexes after the repeat was 3,891,200 bytes.

The [20 development queries](../backend/evaluation/retrieval_cases.json) were written and labeled against source topics before running retrieval. Eighteen have one or more expected document IDs. Compute per-query recall from the distinct expected IDs found among the first K **chunk** ranks, then average. MRR uses the first expected document within five chunks. Context recall uses the passages actually packed for generation. These labels measure document retrieval only. They do not adjudicate each passage or finding.

| Measurement | [BGE Small](../backend/evaluation/results/bge.json) | [MiniLM](../backend/evaluation/results/minilm.json) |
| --- | ---: | ---: |
| Recall@1 | 0.9167 | 0.9722 |
| Recall@3 | 1.0000 | 1.0000 |
| Recall@5 | 1.0000 | 1.0000 |
| MRR@5 | 0.9630 | 1.0000 |
| Context recall | 0.9167 | 1.0000 |
| Model initialization (ms) | 305.29 | 223.46 |
| First query encoding (ms) | 15.083 | 8.035 |
| Median warm encoding (ms) | 11.286 | 4.906 |
| Median database lookup (ms) | 4.753 | 4.535 |
| Peak process working set (MiB) | 260.44 | 218.02 |

Each model ran once in its own process. The warm median covers 19 queries. Search covers all 20 on a reused local connection. Model initialization excludes Python imports. The development environment's installed packages occupied approximately 154.5 MiB, excluding the separately cached weights. Hosted runtime performance and bundle compatibility remain untested.

The context budget excluded the expected secrets-management source and one replication source for BGE. Both models returned unrelated material for both out-of-scope questions about baggage fees and image generation. Those cases have no relevant documents and are excluded from recall and MRR. The small, topic-directed set is unsuitable for general accuracy claims. Test abstention and independent labels in later experiments.

### Phase 4 live comparison

The [paired script](../backend/scripts/compare_audits.py) submitted three synthetic development proposals using Groq Free, `openai/gpt-oss-120b`, temperature 0.2, low reasoning effort and 2,500 maximum completion tokens. The first process paired baseline-v4 with rag-v1 using BGE. A separate MiniLM process used `--rag-only` and reused the baseline observations. Each row used one provider attempt and returned HTTP 200. Timing is measured by the audit service. The first retrieval in each process includes initialization.

| Case | Mode | Service ms | Retrieval ms | Input / output tokens | Findings | Citations |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Order ownership | Baseline | 2,156 | — | 713 / 287 | 1 | 0 |
| Order ownership | BGE | 2,188 | 895 | 1,155 / 476 | 1 | 2 |
| Order ownership | MiniLM | 3,125 | 752 | 1,234 / 467 | 1 | 2 |
| Lost database | Baseline | 1,250 | — | 719 / 517 | 2 | 0 |
| Lost database | BGE | 1,312 | 49 | 1,167 / 508 | 1 | 1 |
| Lost database | MiniLM | 1,203 | 40 | 1,211 / 494 | 1 | 2 |
| Pod readiness | Baseline | 1,094 | — | 717 / 369 | 1 | 0 |
| Pod readiness | BGE | 1,047 | 46 | 1,277 / 449 | 1 | 2 |
| Pod readiness | MiniLM | 1,141 | 44 | 1,174 / 397 | 1 | 2 |

All three configurations flagged the intended concern in each case. Baseline split the database concern into two findings. The eleven RAG citations all resolved to supplied chunks. This tests provenance only. The reports have no independent semantic support scores. Total provider tokens were 3,322 for baseline, 5,032 for BGE and 4,977 for MiniLM. The default RAG run used about 50% more tokens. These nine requests provide no clear evidence of better issue detection.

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
