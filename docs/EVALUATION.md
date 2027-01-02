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

## Phase 7 revision comparison

On 2027-01-01 we tested comparison on Windows with Python 3.12 and the existing pinned MiniLM ONNX encoder, using two CPU threads and synthetic reports. [24 pairs](../backend/evaluation/revision_cases.json) and [scoring rules](../backend/evaluation/revision_rubric.md) were frozen in `083be12`. [Eight additional pairs](../backend/evaluation/revision_challenge.json) were frozen in `94fd12b` before their first run. Labels were authored by the development assistant. This measures finding tracking independently of live report generation.

The [initial run](../backend/evaluation/results/revisions_initial.json) used 0.70, the highest tested cutoff retaining every hybrid tuning link. On the original check split it found 3/6 expected links. Singular and plural differences caused missed safeguards. The revised 0.60 cutoff recovered paraphrases. Normalize equivalent units and count words to avoid treating one VM and one server as a change. The check cases informed these decisions, so they no longer provide independent validation.

On the eight additional cases the [first challenge run](../backend/evaluation/results/revisions_before_component_guard.json) incorrectly linked invoices and receipts. Hybrid link F1 was .667 and event macro-F1 was .280. A subsequent repeated-subject guard removed that link. These cases now also inform development. Reserve new data for Phase 9.

### Final development results

Implementation `11ec87a`. [Machine-readable measurements](../backend/evaluation/results/revisions.json) include rows, timing and split scores. The same status rules apply to all matchers. Exact compares normalized titles. Semantic uses cosine alone. Hybrid adds structured rules and ambiguity handling. Each uses the same one-to-one solver. All three used zero provider calls and zero provider tokens.

| 32 pairs | Correct / predicted links | Precision | Recall | Link F1 | Status macro-F1 | Review rate | Median ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Exact | 4 / 4 | 1.000 | .286 | .444 | .633 | .714 | .238 |
| Semantic | 13 / 16 | .813 | .929 | .867 | .839 | .297 | 10.732 |
| Hybrid | 13 / 13 | 1.000 | .929 | .963 | .926 | .425 | 8.516 |

There were 14 expected links. Timing covers one in-process comparison per case in listed order, excluding request validation. Cases without findings on both sides skip encoding. The semantic pass incurred model initialization and the hybrid pass reused the encoder. Do not infer a speed advantage from these medians. A separate cold API example reported 750 ms.

All matchers produced zero false resolutions among six resolved predictions and zero incorrect introductions among five new predictions. Narrow English rules account for much of this outcome. On the eight harder cases alone the revised hybrid matcher reached .800 link F1 and only .333 status macro-F1, sending 8/9 emitted events to review. It missed a paraphrased duplicate billing issue, an idempotency fix and the loss of nightly snapshots. No resolved or new predictions were made on that subset, so its false rates are undefined. No general accuracy claim follows from the combined scores.

A separate HTTP smoke check submitted each of 24 cached synthetic reports from Phases 5 and 6 against itself. All returned 200 and none reported new or resolved issues. An ambiguous specialist report retained four one-sided review events. This checks export compatibility, not tracking quality across edits.

### Reproduction and optional advice

From `backend/` with local model weights, use `uv run --locked python -m evaluation.evaluate_revisions`. This writes `.cache/revisions.json`. Use `--tune` for the threshold sweep and `--simulate` for a deterministic stub with a simulated quota clock. Seven cases triggered advisory batches. All 32 retained the local classifications. No real API requests or provider tokens were used. The stub always reports unclear and cannot estimate verifier accuracy or live latency.

Phase 6 had already used all 30 rolling attempts when this session began. Live advice remains unmeasured. When capacity is available and live generation explicitly enabled, `uv run --locked python -m evaluation.evaluate_revisions --live-remaining 7` permits at most seven requests. Lower this limit to available capacity. The runner writes only to a new ignored `.cache/revision_advice.jsonl`. Inspect index alignment, excerpts, provider usage and failures separately. The current advice cannot change classification scores by design.

## Phase 6 advanced retrieval and evidence verification

Windows, Python 3.12, PostgreSQL 17 and pgvector 0.8.1 on 2026-12-31. Same corpus and MiniLM as Phase 4. Commit `67f3802` froze [44 queries](../backend/evaluation/advanced_retrieval_cases.json) and [30 claim examples](../backend/evaluation/verification_cases.json) before inference. Commit `a67e6dc` contains the implementation used for the advanced audit run. All samples are development data. The earlier six workflow cases remain unchanged.

### Passage retrieval

Each of 36 positive queries targets one or more specific chunk IDs. The last eight characters uniquely identify chunks within this snapshot, checked before ranking. Targets are illustrative, so alternative useful passages may be missed by this metric. Eight negative queries test abstention separately. Use mean per-query recall and first relevant reciprocal rank within five. Packed recall uses the single-review prompt budget. Phase 4 source-level scores are not comparable.

| Configuration | R@1 | R@3 | R@5 | MRR@5 | Packed | Warm median ms | Peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A dense | .361 | .653 | .750 | .567 | .583 | 12.44 | 221.2 |
| B BM25 | .486 | .778 | .806 | .678 | .722 | 8.24 | 82.8 |
| C fused | .417 | .750 | .861 | .662 | .736 | 17.86 | 220.8 |
| D fused + reranker | .569 | .861 | .875 | .759 | .833 | 422.76 | 324.6 |
| E fused + source filter | .417 | .750 | .875 | .662 | .736 | 14.59 | 221.0 |
| F fused + filter + reranker | .569 | .861 | .875 | .759 | .833 | 384.29 | 325.0 |

One fresh process per configuration, one query pass, two ONNX threads, reused DB connection. Median excludes the first query and measures ranking before context packing. First queries took 649.8, 167.23, 473.36, 983.85, 332.51 and 1377.48 ms respectively, including lazy initialization. Peak working set is for Python only. Each E/F filter uses the fixture's designated source family, an optimistic routing assumption. In the application the specialist determines the allowlist. Filtering added little here. BM25 alone beat fusion on first rank. Reranking helped packed recall at a substantial CPU and memory cost.

All six returned material for 8/8 negatives before abstention. We used the highest integer logit cutoff in [-9, 4] giving zero tuning errors (-6, D and F). Every other query was reserved for a development check. Both splits were visible during analysis. On the check split both D and F retained 17/18 positive queries and abstained on 3/4 negatives (20/22 decisions correct). They missed the idle-core throttling question and accepted a PostgreSQL trademark question. Across all 36 positives packed recall after the gate was .819. This small calibration cannot guarantee relevance.

From `backend/` use `uv run --locked python -m evaluation.evaluate_hybrid ABCDEF --read` to summarize the committed [result files](../backend/evaluation/results). To remeasure after retrieval setup and the reranker download use PowerShell below. New measurements go to ignored cache files.

```powershell
foreach ($variant in 'A','B','C','D','E','F') {
    uv run --locked python -m evaluation.evaluate_hybrid $variant
}
```

### Shadow verifier

Groq Free `openai/gpt-oss-120b`, temperature 0.2, low reasoning, one 1,000-token completion per five claims. The [support rubric](../backend/evaluation/evidence_rubric.md) separates citation support from the applicability of the finding. [Recorded judgments](../backend/evaluation/results/verification.json) include the failed third batch. The initial run scored 25/30 claims with 25 correct. One separate retrial recovered the five unavailable claims. Across seven attempts, six successful batches used 9,652 known tokens and took a median 1,414.5 ms. The failed request had unknown usage.

All 24 supplied-passage labels matched after recovery, including 12/12 unsupported or contradictory cases and no false rejection of six supported cases. Six absent passages were forced to unverified in code. These were highly regular five-item groups in a fixed label order around just six passages. This makes pattern matching possible. The grounding flag was false throughout the first group, even for the explicit bill amount. Other groups showed similar within-batch uniformity. The two booleans lack frozen independent labels. Avoid using these judgments to remove findings. Vary order and include more subtle cases before drawing conclusions.

### Duplicate detection

A retrospective offline replay of the returned Phase 5 specialist reports flagged the repeated index and volatile-order pairs for human review. The third repeated label concerned overspending and had conflicting severities. No automatic semantic merge was made. Thresholds were informed by these examples. Candidate reporting was added after launching the live comparison and is excluded from its performance claims.

### Phase 6 audit comparison

Use the [reviewed observations](../backend/evaluation/results/advanced.json) with the existing workflow rubric. Run `uv run --locked python -m evaluation.score_advanced` offline from `backend/`. It prints both sets of review scores on matching subsets and counts accurate citations using [manual labels](../backend/evaluation/evidence_rubric.md). Time and token figures include shadow verification when requested. No independent review or held-out assessment has occurred.

With explicit process-only live opt-in, sufficient remaining daily quota, an initialized corpus, downloaded reranker and unused output filenames, run `uv run --locked python -m evaluation.evaluate_verification` then `uv run --locked python -m evaluation.compare_advanced`. These use real Groq Free capacity. The first runner permits six attempts and the second up to 24 including one optional connection retrial. Both write private JSONL in the ignored cache using exclusive creation. The process limits do not persist across restarts. Account for other traffic before running. Do not publish the raw files.

The single reviewer used rag-v1 across six cases. It scored 6 matches in 7 predictions against 7 expected issues (precision, recall and F1 each .857). Five reports returned. The lookup case received HTTP 400 from Groq, surfaced as 502 with unknown provider usage. No root cause was confirmed. The control again raised a speculative CDN limit despite no retrieved evidence. Shadow verification labeled the premise grounded even though this prediction was outside the expected issues. These failures matter more than the easy fixture score.

| Six-case configuration | Complete | F1 | Median ms | Known tokens | Requests |
| --- | ---: | ---: | ---: | ---: | ---: |
| Phase 5 plain | 5/6 | .923 | 3,844 | 5,875 | 6 |
| Phase 5 basic RAG | 6/6 | .933 | 2,937.5 | 10,359 | 6 |
| Advanced, generation stage | 5/6 | .857 | 3,500 | 8,316 | 6 |
| Same reports including shadow check | 5/6 | .857 | 4,844 | 12,441 | 11 |

Generation latency uses the service logs before verification. The five shadow calls used 4,125 tokens and preserved every finding. No extra generation was performed to estimate this overhead. The earlier controls were collected in another session. The cold first run, provider variation and one failed request limit conclusions.

Basic single had 2/8 findings cited, 4/4 relevant citations and 1/2 fully backed recommendations. Advanced single had 3/7 findings cited, 3/4 relevant citations and 1/3 fully backed recommendations. Cookie transport and HSTS were supported. The Kubernetes disruption passage described machine failure without covering the suggested load balancing and failover. The index passage supported an index but lacked plan evaluation guidance. Shadow verification correctly flagged the failover gap but marked the indexing fix supported. Provenance alone missed both limitations.

### Specialist run boundaries

The advanced specialists used the sessions, lookup, combined and control cases with specialists-v2, source allowlists and no verifier. These conditions change the prompt and retrieval together. Compare the same four cases from Phase 5, with no attribution to individual changes.

The first case (sessions) failed before returning a report. I changed the output schema during the comparison. The long-running process had imported the old schema, then lazily loaded a graph returning a new field. All three provider requests had succeeded. Logs showed 2,426 input tokens, 485 output tokens and 2,453 ms before validation. The failure is included as a miss with known token usage, excluded from returned-report latency. The raw runner exited before saving this case, so the reviewed row comes from the failure log. The runner now preloads the graph alongside the schema and records internal failures without private exception text. A simulated HTTP 500 regression test covers this behavior. Do not edit code during a run. A fresh interpreter with the matching schema and graph from `93d2360` ran only the remaining three cases with the nine remaining attempts. No replacement run for sessions was made.

Lookup returned HTTP 200 but was partial. Two reviewers encountered transient failures and the remaining token budget blocked retries. The reliability reviewer found the missing index and inferred missing backups from silence. Its passage discussed ANALYZE but did not specify a B-tree. Usage for the two failed calls was unavailable. The surviving review consumed 1,280 tokens. Rows with incomplete aggregate usage are omitted from known report totals.

| Four matched cases | Complete / partial / failed | Precision | Recall | F1 | Median report ms | Known tokens in rows with complete usage | Attempts |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Phase 5 basic single | 4 / 0 / 0 | .833 | 1 | .909 | 2,937.5 | 7,071 | 4 |
| Phase 5 basic specialists | 4 / 0 / 0 | .417 | 1 | .588 | 6,961 | 11,946 | 12 |
| Phase 6 advanced specialists | 2 / 1 / 1 | .571 | .800 | .667 | 3,640 | 8,828 | 12 |

Advanced specialists matched 4/5 labels in seven predictions. The control elicited two unsupported risks about credentials and capacity. Three of seven findings cited documentation. All three citations covered a material part of the fix. Only the index recommendation in the combined case was fully supported. The password guidance advised avoiding credential leakage through URLs and logs, without prescribing masking, hashing or the specific access controls. The matched Phase 5 specialist subset had 4/12 findings cited, 2/4 relevant citations and no fully supported recommendation. Results are sensitive to the missing report and incomplete review. Avoid inferring a latency or accuracy improvement from this comparison.

The experiment used all 30 local attempts (seven fixture calls including recovery, eleven single-review calls including verification and twelve specialist attempts). Keep basic single RAG as the leading demo candidate. Compare stable versions on independent cases before changing defaults.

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

## Phase 8 workspace checks

The evaluation page transcribes the Phase 5 issue table, Phase 6 chunk retrieval and advisory results, and Phase 7 matcher results from revision `efc9279`. The four recorded examples use completed Phase 5 single-review RAG responses for `combined`, `sessions`, `lookup` and `failover` from [the synthetic proposals](../backend/evaluation/workflow_cases.json). The current snapshot schema supplies missing defaults. The synthetic comparison uses [the Phase 7 request](../backend/examples/comparison.json) with local hybrid classification. Fixture zeros represent no live generation. No new model quality claims follow from UI testing.

| Check | Observed result |
| --- | --- |
| Offline backend with PostgreSQL | 149 passed, including two new capability checks. Ruff lint and format passed. |
| Vitest and Testing Library | 20 passed covering validation, disabled states, mode selection, cancellation, errors, filters, advisories and comparison. |
| Headless Edge via Playwright | Five passed. Tested 1360, 390 and 320 px widths with API requests blocked, theme and navigation, a mocked audit with export and import, and a real local comparison with zero provider calls. |
| Local compatibility check | 24 cached synthetic reports normalized with the backend snapshot schema passed frontend validation. This check requires ignored earlier run data. |
| Node 24 production build | TypeScript and ESLint passed. Main JavaScript 132.56 kB gzip, lazy evaluation chunk 115.80 kB gzip. Rollup discarded two unrecognized optimization comments in Zod. Dependency audit reported zero known vulnerabilities after updating minimatch. |

An early backend test mutated shared app state. Isolating its state fixed the failure. A frontend reset test read a detached field and now looks up the replacement field. Browser checks use simulated viewport sizes on one engine, without an independent accessibility audit. They do not measure public hosting or current Groq latency. No live generation or held-out scoring was performed in Phase 8.
