"""Opt-in paired synthetic requests. Never runs in Pytest or CI."""

import argparse
import asyncio
import json
import time

import httpx

from app.main import app, settings
from app.schemas.audit import AuditReport

CASES = {
    "authorization": "An order API authenticates customers but returns any order by ID "
    "without checking who owns it.",
    "recovery": "Our PostgreSQL primary is the only copy of customer records. "
    "Backups are disabled and disk failure would destroy the data.",
    "readiness": "The Kubernetes Service routes requests to pods during initialization. "
    "There is no readiness probe and requests fail until startup completes.",
}


async def compare(rag_only=False):
    if not settings.live_audits_enabled or not settings.groq_api_key:
        raise SystemExit("Enable Groq Free for this process first.")
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client,
    ):
        for i, (case, description) in enumerate(CASES.items()):
            if i:
                await asyncio.sleep(61)
            for mode in ["single_llm_rag"] if rag_only else ["single_llm", "single_llm_rag"]:
                start = time.perf_counter()
                response = await client.post(
                    "/api/v1/audits", json=dict(mode=mode, description=description)
                )
                elapsed = round((time.perf_counter() - start) * 1000)
                if response.status_code != 200:
                    print(case, mode, response.status_code, response.json()["detail"], flush=True)
                    if response.status_code in (429, 503):
                        raise SystemExit(1)
                    continue
                report = AuditReport.model_validate(response.json())
                print(
                    json.dumps(
                        dict(
                            case=case,
                            elapsed_ms=elapsed,
                            metrics=report.metrics.model_dump(),
                            titles=[item.title for item in report.findings],
                            references=[
                                [c.document_id for c in f.citations] for f in report.findings
                            ],
                        )
                    ),
                    flush=True,
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rag-only", action="store_true", help="Reuse a previous baseline run")
    asyncio.run(compare(parser.parse_args().rag_only))
