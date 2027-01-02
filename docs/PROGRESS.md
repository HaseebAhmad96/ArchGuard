# Project progress

## Completed

- Inspected the initially empty workspace and available development tools.
- Agreed on web/API architecture as the MVP and AI/ML pipelines as a later extension.
- Agreed on a public demonstration with predefined and limited custom audits.
- Agreed on Codex-led implementation under user supervision, with approval for major decisions, scoped file edits and destructive changes.
- Reviewed public free-tier documentation and identified candidate services and their limitations.
- Created the initial persistent documentation, configuration template and `.gitignore`.
- Initialized the local Git repository on the `main` branch.
- Created the Phase 2 feature branch and established a modular FastAPI backend and React/TypeScript frontend.
- Installed Python 3.12.14 using uv and resolved backend/frontend dependencies into `uv.lock` and `package-lock.json`.
- Added typed environment settings, a versioned health endpoint, API documentation, HTTP tests, a local Vite API proxy and a connection status screen.
- Configured a GitHub Actions workflow for backend and frontend quality checks.
- Verified the Phase 2 acceptance criteria locally.
- Connected the authorized public [GitHub repository](https://github.com/HaseebAhmad96/ArchGuard), fast-forwarded `main` to include the project scaffold and pushed both original phase commits.
- Verified the first remote [GitHub Actions run](https://github.com/HaseebAhmad96/ArchGuard/actions/runs/51948116628) on the scaffold commit `93fd70b`. Both jobs passed, including dependency installation, tests, linting, formatting, type checking and production build.

## Phase 2 verification

Phase 2 is complete and published on `main`. The initial application starts without database credentials or AI API keys. The feature branch `feat/project-scaffolding` is preserved locally.

| Verification | Result |
| --- | --- |
| Python runtime and locked backend sync | Python 3.12.14; successful |
| Pytest | 3 passed |
| Ruff lint and format check | Passed |
| TypeScript type checking | Passed |
| ESLint 10 | Passed |
| Vite production build | Passed |
| Live FastAPI health and Swagger | HTTP 200 |
| Live Vite frontend and API proxy | HTTP 200; expected health response |
| npm dependency audit | 0 reported vulnerabilities at installation |
| GitHub Actions | Backend and frontend jobs passed on GitHub |

## Phase 3 verification

Implemented the approved single-LLM baseline on `feat/single-llm-baseline` in `11cb455`. The endpoint is available through Swagger. The frontend still shows backend health only.

| Exit criterion | Result |
| --- | --- |
| Replaceable provider | Async protocol, Groq adapter and test double. Only the approved Groq model is enabled by configuration. |
| Validated reports | Strict JSON Schema, local validation, exact proposal excerpts, severity ordering and explicit unverified findings. |
| Bounded calls | Local rolling limits, one concurrent review, input estimate, output cap, 30-second deadline and at most one transient retry. |
| Offline quality checks | Locked uv sync succeeded. 47 Pytest cases passed. Ruff lint and format checks passed. Swagger and OpenAPI returned HTTP 200. |
| Live checks | Owner confirmed Groq Free. All three cases produced reports. See [the full record](EVALUATION.md#phase-3-live-smoke-checks) for rejected calls, manual reruns and quality issues. |

Live mode remains disabled by default. No key is required in CI. Before public use, replace local-only limits with shared controls and review data disclosure and provider terms again.

## Phase 4 verification

Implemented basic RAG on `feat/basic-rag` at `a99637c`, based on the verified Phase 3 branch. No merge or hosted deployment was performed.

- Verified 18 source hashes and both ONNX models. Documented the licenses and retained the PostgreSQL notice. The first downloads encountered timeouts, a moved Kubernetes path and interrupted model transfers. The corrected downloader supports resumption and verifies model hashes.
- Migrated local PostgreSQL 17 with pgvector 0.8.1. Indexed 678 chunks for both encoders. Re-ingestion added zero vectors. A database integration test checks replacement and stale-vector removal.
- Added opt-in dense retrieval, evidence budgets, validated citations and explicit failures. The original endpoint defaults to the Phase 3 review.
- Verified 63 tests including database integration, Ruff checks, locked environment consistency and installed package compatibility. Network delays required installing cached wheels verified against the lockfile.
- Measured both encoders on 20 development cases. Selected MiniLM with BGE available for longer queries. Recorded local resource use and [retrieval limitations](EVALUATION.md#phase-4-retrieval-experiment).

- All nine live synthetic requests succeeded. Eleven citations resolved to supplied passages. See [paired results](EVALUATION.md#phase-4-live-comparison) for costs and caveats.

## Phase 5 verification

The `feat/multi-agent-review` branch builds on `feat/basic-rag`. It retains both original modes and adds three specialist nodes, reviewer-specific retrieval, provenance validation, conservative merging, partial reports and shared capacity reservations.

- Committed the six synthetic cases and seven expected labels before inference in `199feb6`. Tested the graph against all six with local retrieval and a fake provider.
- The live comparison used the original scheduling policy in `b3c814d`. During a provider failure a retry consumed capacity needed for an initial review. Commit `541c3ff` gives first attempts priority. Verified the change offline with competing failures and a three-attempt limit. No further live quota was spent on this correction.
- The final local suite passed 83 tests including PostgreSQL integration. Ruff lint and formatting passed. Verified the locked environment and dependency compatibility.
- The three modes used 30 provider attempts in total. Single-review RAG scored 0.933 F1 and specialists scored 0.500 under the [development rubric](EVALUATION.md#phase-5-specialist-comparison). No independent held-out benchmark has run.

## Phase 6 verification

Branch `feat/advanced-rag-verification` builds on Phase 5. It adds local BM25, RRF, source filtering, ONNX reranking, abstention, duplicate review and opt-in batched verification. No new provider or secret. See the [measured trade-offs](EVALUATION.md#phase-6-advanced-retrieval-and-evidence-verification).

- Froze 44 retrieval cases and 30 evidence labels before inference. Ran six local configurations. Reranking improved passage recall at substantial cost. Keep the baseline default and basic single-review RAG as the leading demo candidate.
- Recorded a failed verifier request and successful retrial, provider rejection on lookup and a report assembly failure during the transition between schema revisions. Run comparisons from a stable checkout.
- Verified 104 tests including PostgreSQL, Ruff lint and formatting, locked dependencies and installed package compatibility. GitHub Actions passed for the implementation and retrieval measurements at `93d2360`.

The single advanced review scored .857 F1 across six cases. Specialist F1 was .667 on the four-case subset with one partial report and one failure. All 30 local attempts were used. Check remaining allowance before future live calls.

## Phase 7 verification

- Implemented stateless POST /api/v1/comparisons on `feat/revision-comparison`, with local MiniLM, maximum-weight matching, five statuses, revision excerpts and optional advisory verification.
- Verified 147 tests including PostgreSQL, Ruff, formatting, locked dependencies and the shipped example. Checked 24 cached synthetic reports from all five audit modes against themselves.
- Compared three local configurations across 32 development pairs. Documented the initial misses and later corrections in [evaluation](EVALUATION.md#phase-7-revision-comparison). Simulated advisory routing only. No live verification calls were available within the rolling allowance.

## Phase 8 portfolio frontend

Phases 3–7 merged through PR #1 at `efc9279`. Branch `feat/portfolio-frontend` adds configuration discovery in `8120674` and the workspace in `d9dffd2`. Visitors can explore saved reports, inspect evidence, prepare live audits, compare revisions and review prior measurements. No provider or paid service was added.

Local verification passed 149 backend tests including PostgreSQL, Ruff checks, 20 frontend tests, TypeScript, ESLint, production build and five Edge tests. See [evaluation](EVALUATION.md#phase-8-workspace-checks) for coverage and limits.

## Pending

- Review shared rate limits, model packaging and free hosting before deployment.
- Prepare independent held-out data and benchmark the approved configurations after Phase 9 approval.

## Next milestone

Present Phase 9 evaluation and optimization for approval before implementation.

## Evaluation status

Live smoke measurements are available. No held-out benchmarks have run. See [evaluation methodology](EVALUATION.md).
