# ArchGuard development corpus

The [source manifest](sources.json) lists the exact upstream URL, version, acquisition date, license and SHA-256 digest of each input. The PostgreSQL digest covers the article between the page navigation wrappers. All other digests cover the downloaded Markdown bytes.

- [OWASP Cheat Sheet Series](https://github.com/OWASP/CheatSheetSeries) by the OWASP Foundation and project contributors, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Adapted OWASP material remains under CC BY-SA 4.0.
- [Kubernetes documentation](https://github.com/kubernetes/website) by the Kubernetes Authors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- [PostgreSQL 17 manual](https://www.postgresql.org/docs/17/) by the PostgreSQL Global Development Group. Retain the [PostgreSQL license and notices](POSTGRESQL-LICENSE.txt) with copies.

Local ingestion extracts prose by heading, removes formatting and examples, normalizes spacing and splits long paragraphs. Preserve these notices, original URLs, change descriptions and corresponding licenses when sharing derived text. ArchGuard returns citation metadata and keeps the full corpus local. No endorsement is implied.

## Models

The local setup downloads weights and tokenizers directly from their publishers. The revisions are pinned in [models.py](../backend/app/retrieval/models.py). Model binaries are excluded from Git.

- [BAAI BGE Small English v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) under MIT.
- [Sentence Transformers all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) under Apache 2.0.
