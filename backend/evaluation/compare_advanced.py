"""Opt-in synthetic runs after the six verification batches. Never overwrite raw data."""

import asyncio
import json
import time
from datetime import UTC, datetime
from importlib import import_module
from pathlib import Path

import httpx

from app.db.repository import connect
from app.main import app
from app.verification.verifier import verify
from evaluation.compare_workflows import CASES


async def main():
    # Load the graph alongside the report schema before the first provider call.
    import_module("app.workflows.audit_graph")
    limits = app.state.audit_limits
    history = Path(".cache/verification.jsonl")
    batches = [json.loads(line) for line in history.read_text().splitlines()]
    if len(batches) != 6 or any(
        b["error"] in ("provider_rate_limited", "provider_access_denied") for b in batches
    ):
        raise SystemExit("Check the previous evaluation and provider status")
    await asyncio.sleep(max(0, 61 - (time.time() - history.stat().st_mtime)))
    limits.daily_limit = 24
    cases = json.loads(CASES.read_text())
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app, raise_app_exceptions=False),
            base_url="http://test",
        ) as client,
    ):
        if not app.state.provider:
            raise SystemExit("Live opt-in required")
        with Path(".cache/advanced.jsonl").open("x", encoding="utf8") as stream:
            # One additional trial for the first connection failure only.
            for i, batch in enumerate(batches):
                if batch["error"] != "provider_unavailable":
                    continue
                fixtures = json.loads(CASES.with_name("verification_cases.json").read_text())
                with connect() as db:
                    passages = dict(
                        db.execute("select right(id,8),content from archguard.chunks").fetchall()
                    )
                entries = [
                    dict(
                        proposal=c["proposal"],
                        claim=c["claim"],
                        passages=[passages[c["passage"]]] if c["passage"] else [],
                    )
                    for c in fixtures[i * 5 : i * 5 + 5]
                ]
                result = await verify(entries, app.state.provider, limits)
                print(
                    json.dumps(dict(retrial=i, result=result.model_dump())), file=stream, flush=True
                )
                if result.error in ("provider_rate_limited", "provider_access_denied"):
                    return
                break
            for multi in (False, True):
                for case in cases:
                    if multi and case["id"] not in {"sessions", "lookup", "control", "combined"}:
                        continue
                    if limits.daily_limit - len(limits.attempts) < (3 if multi else 1):
                        return
                    if limits.attempts:
                        delay = 61 - (limits.clock() - limits.attempts[-1].time)
                        await asyncio.sleep(max(0, delay))
                    mode = "multi_agent_advanced" if multi else "single_llm_advanced"
                    before = len(limits.attempts)
                    body = {k: case[k] for k in ("description", "requirements")}
                    response = await client.post(
                        "/api/v1/audits", json=dict(**body, mode=mode, shadow_verify=not multi)
                    )
                    row = dict(
                        case=case["id"],
                        mode=mode,
                        http=response.status_code,
                        utc=datetime.now(UTC).isoformat(),
                        attempts=len(limits.attempts) - before,
                        report=response.json()
                        if response.status_code != 500
                        else {"detail": "internal_error"},
                    )
                    print(json.dumps(row), file=stream, flush=True)
                    print(case["id"], mode, row["http"], row["attempts"], flush=True)
                    if row["http"] in (429, 500, 503):
                        return


if __name__ == "__main__":
    asyncio.run(main())
