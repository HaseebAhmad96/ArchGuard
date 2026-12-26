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

## Pending

- Select and verify the corpus, embedding model, storage and hosting during their relevant phases.
- Build RAG, reviewers, verifier, revision comparison, frontend, evaluation and deployment as described in the roadmap.

## Next milestone

Present the Phase 4 basic RAG plan for separate approval before implementing ingestion, retrieval or citation support.

## Evaluation status

Live smoke measurements are available. No held-out benchmarks have run. See [evaluation methodology](EVALUATION.md).
