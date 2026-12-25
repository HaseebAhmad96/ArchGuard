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

## Setup status

The repository is in the planning phase. Application code and dependency manifests will be created after the scaffolding plan is approved. The local machine has Git, Python 3.15, Node.js 24.22.1, uv and Docker installed. Python 3.12 is the intended project runtime.

Configuration names are listed in [`.env.example`](.env.example). Actual credentials belong in a private `.env` file or deployment environment settings. GitHub connection is pending repository creation and authorization.

## Project documentation

- [Development instructions](AGENTS.md)
- [Requirements](docs/REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Progress](docs/PROGRESS.md)
- [Technical decisions](docs/DECISIONS.md)
- [Evaluation methodology](docs/EVALUATION.md)

ArchGuard is planned as a decision-support tool. Its reports require engineering judgment and review of the cited sources.
