# ArchGuard — AI Architecture Audit Platform

ArchGuard is a planned evidence-based application for reviewing software architecture proposals against technical practices and business requirements. It will help developers identify architectural weaknesses, understand their impact and prioritize improvements supported by relevant technical documentation.

## Project scope

The MVP focuses on web applications, REST APIs and database-backed systems. A subsequent extension will cover AI/ML architecture, inference and data pipelines. The project is designed for a junior AI Engineer portfolio and has a strict PKR 0 budget.

## Planned capabilities

- Context-aware architecture assessment with structured reports.
- Single-LLM baseline and evidence-grounded RAG baseline.
- LangGraph workflow with specialized architecture reviewers.
- Hybrid retrieval, reranking, citation validation and revision comparison.
- Reproducible evaluation of audit quality, retrieval quality, latency, token consumption and failure recovery.
- Public portfolio demonstration with sample reports and bounded live audits.

## Planned stack

Python 3.12, uv, FastAPI, Pydantic, LangChain, LangGraph, React, TypeScript, Vite, PostgreSQL, pgvector, BM25, SQLAlchemy/Alembic where justified, Pytest, Ruff, Docker and GitHub Actions. Model and service candidates are recorded in [Decisions](docs/DECISIONS.md).

## Local development

Prerequisites are Git, uv and Node.js 24 with npm. uv manages the Python 3.12 interpreter and isolated environment. Docker will be needed for local database development in a later phase.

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

Open [the local frontend](http://localhost:5173). It requests the health endpoint through the Vite development proxy and displays the connection status.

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
npm run build
```

GitHub Actions runs equivalent checks on pushes and pull requests in the [ArchGuard repository](https://github.com/HaseebAhmad96/ArchGuard). Configuration names are listed in [`.env.example`](.env.example); the scaffold runs without credentials. Actual credentials belong in a private root `.env` file or server-side deployment settings. Keep frontend configuration public-safe.

## Project documentation

- [Development instructions](AGENTS.md)
- [Requirements](docs/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Progress](docs/PROGRESS.md)
- [Technical decisions](docs/DECISIONS.md)
- [Evaluation methodology](docs/EVALUATION.md)

ArchGuard is planned as a decision-support tool. Its reports require engineering judgment and review of the cited sources.
