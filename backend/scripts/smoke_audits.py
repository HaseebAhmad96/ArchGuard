"""Opt-in live checks. Run from backend with python -m scripts.smoke_audits."""

import asyncio

import httpx

from app.main import app, settings
from app.schemas.audit import AuditReport

CASES = {
    "recovery": {
        "description": "One application server handles all traffic. Recovery takes four hours.",
        "requirements": {"availability_percent": 99.99, "expected_users": 50000},
    },
    "schedule": {
        "description": (
            "A student project serves a static event schedule through a CDN. "
            "The schedule can be rebuilt from Git in ten minutes."
        ),
        "requirements": {"availability_percent": 95, "expected_users": 40, "monthly_budget_usd": 0},
    },
    "sparse": {"description": "An API stores order records in PostgreSQL."},
}


async def main() -> None:
    if not settings.live_audits_enabled or not settings.groq_api_key:
        raise SystemExit("Live checks require LIVE_AUDITS_ENABLED=true and GROQ_API_KEY.")

    transport = httpx.ASGITransport(app=app)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=transport, base_url="http://test") as client,
    ):
        for name, case in CASES.items():
            response = await client.post("/api/v1/audits", json=case)
            if response.status_code != 200:
                raise SystemExit(f"{name} failed with HTTP {response.status_code}. See audit log.")
            report = AuditReport.model_validate(response.json())
            if any(item.observation not in case["description"] for item in report.findings):
                raise SystemExit(f"{name} returned a mismatched observation.")
            print(name, report.model_dump_json(), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
