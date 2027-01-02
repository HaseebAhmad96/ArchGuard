# ArchGuard — AI Architecture Audit Platform

ArchGuard reviews web architecture proposals against business requirements. Compare one reviewer, one reviewer with retrieval, and three specialist reviewers using OWASP, PostgreSQL and Kubernetes documentation. A citation identifies a retrieved passage. An engineer still needs to check that it supports the finding.

## Project scope

The MVP focuses on web applications, REST APIs and database-backed systems. A subsequent extension will cover AI/ML architecture, inference and data pipelines. The project is designed for a junior AI Engineer portfolio and has a strict PKR 0 budget.

## Portfolio workspace

Start with [Examples](http://127.0.0.1:5173/#/examples) after launching the frontend. Open a recorded audit, expand a finding and inspect the observation, impact, recommendation, trade-offs and available sources. Try **Compare** for a saved revision pair, or **Evaluation** for the development results and limitations. These views need no API key, database or backend.

For a custom review, configure the local backend as described below. Choose **New audit**, enter a non-sensitive design and run an enabled mode. The UI suggests single-review RAG based on six development proposals. The API default remains the single LLM. **Revise design** starts a new audit from a report. Use **Compare** on the resulting report to inspect both revisions.

Drafts clear when leaving the form. Session reports clear on refresh. **Export JSON** saves both proposal and report in plaintext. Import an export on **Compare** (256 KiB maximum). Custom comparison requires FastAPI and MiniLM. Advice is optional. Do not include secrets.

## Remaining work

- Reproducible evaluation of audit quality, retrieval quality, latency, token consumption and failure recovery.
- Public portfolio demonstration with sample reports and bounded live audits.

## Planned stack

Python 3.12, uv, FastAPI, Pydantic, LangChain, LangGraph, React, TypeScript, Vite, PostgreSQL, pgvector, BM25, SQLAlchemy/Alembic where justified, Pytest, Ruff, Docker and GitHub Actions. Model and service candidates are recorded in [Decisions](docs/DECISIONS.md).

## Local development

Prerequisites are Git, uv and Node.js 24 with npm. uv manages Python 3.12 and the isolated environment. Only the retrieval workflow requires Docker with Linux containers.

Start the backend from the repository root in PowerShell:

```powershell
cd backend
uv sync --locked
uv run --locked uvicorn app.main:app --reload
```

Open [API health](http://127.0.0.1:8000/api/v1/health) or [interactive API documentation](http://127.0.0.1:8000/docs).

In a second terminal at the repository root, start the frontend:

```powershell
cd frontend
npm ci
npm run dev
```

Open [the local frontend](http://localhost:5173). The status button refreshes [API capabilities](http://127.0.0.1:8000/api/v1/capabilities) through the Vite proxy. Demo mode means live generation is disabled. Configured modes can still encounter database, model or provider errors at runtime.

### Try a live audit locally

Health checks, Swagger and Pytest work without credentials. Live audits send the proposal and requirements to Groq. Use only synthetic or non-sensitive data. Keep the server on localhost.

1. Confirm the organization is on Groq Free with no payment method. Create a [Groq key](https://console.groq.com/keys). If the root `.env` is missing, copy [`.env.example`](.env.example) to `.env`. Set `GROQ_API_KEY` there and keep the file private.
2. From `backend/` in a fresh PowerShell terminal, run the following commands to enable live reviews for this session. Stop any previous backend on port 8000 first.

```powershell
$env:LIVE_AUDITS_ENABLED = "true"
uv run --locked uvicorn app.main:app
```

3. Open [Swagger](http://127.0.0.1:8000/docs), select **POST /api/v1/audits** and **Try it out**, then execute this sample.

```json
{
  "description": "One application server handles all traffic. Recovery takes four hours.",
  "requirements": {"expected_users": 50000, "availability_percent": 99.99}
}
```

4. Check the prioritized findings, original text excerpts, open questions and usage metrics. An excerpt shows what the proposal said. It cannot establish that a recommendation is correct. Close the terminal after stopping the server to clear its session setting.

For a repeatable live check, use the same session setting and run `uv run --locked python -m scripts.smoke_audits` from `backend/`. This runs the endpoint in process, prints reports for three synthetic cases and uses real Free quota. See [measured results and failures](docs/EVALUATION.md#phase-3-live-smoke-checks).

An invalid or oversized proposal returns 422. On 429, respect `Retry-After`. A 502 means the provider rejected the request or the report failed validation. A 503 indicates missing configuration or provider unavailability. A 504 indicates a timeout. [Local limits](docs/ARCHITECTURE.md#phase-3-single-llm-baseline) reset on restart.

### Set up local retrieval

Start Docker Desktop. From `backend/`, run these steps after `uv sync --locked`. The first run pulls a database image, two [pinned models and tokenizers](knowledge/ATTRIBUTION.md) and 18 documents. No hosted database or embedding account is required.

```powershell
uv run --locked python -m scripts.setup_db
uv run --locked python -m scripts.download_models
uv run --locked python -m scripts.download_sources
uv run --locked python -m ingestion.pipeline
```

PostgreSQL listens on `127.0.0.1:55432`. Keep the generated root `.cache/db.env` private and preserve it with the database volume. Leave `DATABASE_URL` unset for local use. A configured override directs the migration and ingestion to that database. The model and source downloads live in `backend/.cache/`. Repeat the commands to resume setup. A source checksum mismatch requires reviewing the upstream change before updating the manifest.

Restart the backend after setup. In the live Swagger example, add `"mode": "single_llm_rag"` to the JSON object. Omit it for the original baseline. MiniLM is the default for retrieval. Set `EMBEDDING_MODEL=bge` before startup for longer proposals. The 256-token MiniLM or 512-token BGE limit includes requirements, special tokens and any query prefix. Longer inputs return 422. A missing model or index returns 503. Citation IDs outside the supplied context cause a 502. Findings without citations remain unverified.

Run the following from `backend/` to compare retrieval without sending proposals to Groq. Each process writes its measurements to `.cache/<model>.json`.

```powershell
uv run --locked python -m evaluation.evaluate_retrieval bge
uv run --locked python -m evaluation.evaluate_retrieval minilm
$env:TEST_POSTGRES = "1"
uv run --locked pytest
```

With live mode enabled, `uv run --locked python -m scripts.compare_audits` optionally sends three synthetic pairs to Groq. It spaces pairs by 61 seconds and consumes real quota. See [evaluation](docs/EVALUATION.md) for limits and results. To stop PostgreSQL while retaining data, run `docker compose --env-file .cache/db.env stop db` at the repository root.

### Try the three reviewers

Complete the local retrieval setup and enable live audits for the server process. In Swagger, submit a short synthetic proposal to `POST /api/v1/audits`.

```json
{
  "mode": "multi_agent_rag",
  "description": "The API logs raw customer passwords. Orders exist only in RAM and vanish on restart."
}
```

| Mode | Retrieval | Normal generation requests |
| --- | --- | ---: |
| `single_llm` (default) | None | 1 |
| `single_llm_rag` | Shared context | 1 |
| `multi_agent_rag` | Separate query and source filters per reviewer | 3 |

Check `status` before interpreting any HTTP 200 report. A `partial` report lists the omitted reviewers in its summary. Each entry in `reviewers` records its outcome, error code, elapsed time, usage and summary. Each finding lists its contributing reviewers. A failed review does not mean that area is safe. No usable reviews produces an HTTP error.

The local application admits one audit at a time and reserves at most 30 provider attempts in a rolling day per process. A full six-case comparison can use the entire allowance. See [evaluation instructions and results](docs/EVALUATION.md#phase-5-specialist-comparison). No additional account is needed for LangGraph. Tracing is disabled.

### Advanced retrieval and shadow verification

After local retrieval setup, run `uv run --locked python -m scripts.download_models --reranker` from `backend/`. This downloads the pinned Apache 2.0 [MS MARCO MiniLM cross-encoder](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2) and tokenizer to the ignored cache. Keep the index offline during ingestion. Use MiniLM to reproduce our measurements.

With process-only live opt-in, send this example to the same audit endpoint.

```json
{
  "mode": "single_llm_advanced",
  "shadow_verify": true,
  "description": "Our billing portal issues session cookies without the Secure flag. Clients can connect over plain HTTP."
}
```

Use `multi_agent_advanced` for three reviewers. Both advanced modes combine dense and keyword rankings, rerank locally and can return an empty evidence list. An `evidence_gap` means at least one completed review received no passages. Check citations per finding even when this is false. Long proposals remain subject to embedding and prompt limits.

`shadow_verify` defaults to false. Enabling it in an advanced mode permits one extra Groq call containing the proposal, findings and cited text. Read `verification.judgments` by zero-based finding index. Check `grounded`, `support` and `consistent` separately. No finding is discarded on these judgments. Check `verification.status` and `error` if the verifier is unavailable. The report's aggregate metrics include the extra call. Each pair in `possible_duplicates` refers to zero-based finding positions for manual review.

See [retrieval and verification measurements](docs/EVALUATION.md#phase-6-advanced-retrieval-and-evidence-verification) for offline scoring and resource costs. The default stays `single_llm` with live access disabled until explicitly enabled.

### Compare two architecture revisions

Run the backend with the local MiniLM weights installed using the model download step above. Comparison accepts existing reports, so this example needs no database or live key. With the server running, use PowerShell from `backend/`.

```powershell
$comparison = Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/comparisons -Method Post -ContentType application/json -InFile examples/comparison.json
$comparison.summary
$comparison.changes | Select-Object status,reason,previous_excerpt,current_excerpt
```

The [example](backend/examples/comparison.json) restores backups, leaves the customer lookup unindexed and introduces password logging. Expect one resolved, one unresolved and one new finding. The interactive API exposes the same endpoint under Comparisons.

For real use, supply `previous` and `current`, each containing the original `proposal` and its `report` from the audits endpoint. Include the original mode on each side. Reports are supplied by the caller. The service validates structure and quotations but cannot authenticate report origins or independently verify the implementation. It stores neither revision. Use comparable settings and the same system for both snapshots.

Read `warnings`, `requirement_changes`, the paired findings and excerpts. A change in severity alone requires review. Unrecognized fixes often remain `needs_review`. The rules recognize a limited set of English safeguards. See [development results and failure cases](docs/EVALUATION.md#phase-7-revision-comparison).

`verify_ambiguous` defaults to false. Setting it to true when live audits are enabled permits one call to Groq with selected observations, finding titles and proposed revision excerpts. Use only non-sensitive data. Check `metrics.verification` and individual advice. Advice never changes the local status.

### Quality checks

Run these commands from `backend/`:

```powershell
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
```

Run these commands from `frontend/`:

```powershell
npm run typecheck
npm run lint
npm test
npm run build
```

GitHub Actions runs these checks on pushes and pull requests in the [ArchGuard repository](https://github.com/HaseebAhmad96/ArchGuard). Configuration names are listed in [`.env.example`](.env.example). Keep credentials in the private root `.env` or server settings. No frontend secrets are needed.

For local browser checks run `npm run test:browser` with Microsoft Edge installed or set `BROWSER_CHANNEL` to an installed Playwright-compatible channel. For the fifth check, start FastAPI with MiniLM available and set `$env:TEST_COMPARISON="1"` in PowerShell first. Generation is mocked. The comparison check calls the real local API with advice disabled. The browser suite runs separately from CI.

## Project documentation

- [Development instructions](AGENTS.md)
- [Requirements](docs/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Progress](docs/PROGRESS.md)
- [Technical decisions](docs/DECISIONS.md)
- [Evaluation methodology](docs/EVALUATION.md)

ArchGuard assists engineering decisions. Review each finding before acting on it.
