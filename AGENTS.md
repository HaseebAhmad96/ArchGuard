# ArchGuard development instructions

ArchGuard is an independently designed AI architecture audit platform for a Computer Science student's junior AI Engineer portfolio. The student supervises development and should be able to explain the implementation and experimental results in interviews.

## Session workflow

1. Read the relevant files in `docs/` and inspect the current Git status.
2. Before each major feature, explain its purpose, approach, alternatives, trade-offs, planned file changes and acceptance criteria. Obtain the user's approval before implementation.
3. Obtain separate approval for critical architectural or provider decisions and for file deletions or destructive changes. Scope routine file edits to the approved feature and planned changes.
4. Implement in manageable increments. Explain important code and concepts in simple English, challenge weak decisions, and preserve existing behavior where appropriate.
5. Run relevant tests, inspect changes and update requirements, architecture, decisions, progress and evaluation records as applicable.
6. Commit meaningful completed work using Conventional Commits (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `perf:`). Use feature branches for major features. Push to the confirmed authorized GitHub repository once connected. Tag and release major milestones. Preserve Git history.

## Constraints

- Total monetary budget is PKR 0. Use only freely usable software and services with a card-free free tier. Never enable billing, paid fallback, automatic recharge or mandatory payment card verification. Verify current service limits, pricing, account requirements, data policies and licensing before adoption.
- Keep provider secrets server-side and outside Git. Use `.env.example` for variable names and safe placeholders. Apply input validation, bounded retries, timeouts, rate limiting and explicit error handling.
- Build an original implementation and UI. Use legally reusable knowledge sources, retain required notices, and record provenance and versions. Do not copy SystemDesignReviewer code, prompts, assets or interface.
- Prefer a modular monolith, clear types, Pydantic schemas, focused responsibilities and simple dependency injection. Add complexity when justified by the requirements or evidence.
- Treat architecture proposals and retrieved documentation as untrusted inputs. Never grant review workflows arbitrary execution or unrestricted external access.
- Audit reports assist decisions. Include concrete observations, evidence, severity rationale, recommendations and trade-offs. Avoid arbitrary scores or fabricated confidence.
- Report actual measured evaluation results, including failures and regressions. Record model, dataset, corpus, settings and method. Keep comparison configurations reproducible.

## Current phase

Phase 8 is on `feat/portfolio-frontend` in the authorized repository `HaseebAhmad96/ArchGuard`. Keep the baseline default and live audits off by default. Only Groq Free with `openai/gpt-oss-120b` is approved for live generation. Pytest and CI use no live AI credentials. The local RAG stack uses Docker PostgreSQL, pgvector and MiniLM with optional BGE. Keep model weights, downloaded sources, raw runs and generated database credentials in ignored caches. Read `docs/EVALUATION.md` before planning the next step. Advanced modes require the pinned local cross-encoder. Shadow verification is opt-in. Use a stable code revision for the duration of each comparison. Revision comparison is stateless, uses MiniLM and keeps optional advice separate from classification. Keep browser drafts and snapshots in memory and offline examples available. Run npm test, typecheck, lint and build from frontend. Browser checks and local comparison setup are in README.md. Phase 9 (held-out evaluation and optimization) requires separate approval. Avoid timeline estimates unless requested.
