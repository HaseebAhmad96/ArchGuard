"""Live synthetic comparison. A full run consumes the 30-attempt local allowance."""

import argparse
import asyncio
import json
from pathlib import Path

import httpx

from app.main import app, settings

CASES = Path(__file__).with_name("workflow_cases.json")
GROUPS = {"controls": ["single_llm", "single_llm_rag"], "specialists": ["multi_agent_rag"]}


async def compare(group: str, remaining: int, resume: bool):
    if not settings.live_audits_enabled or not settings.groq_api_key:
        raise SystemExit("Live Groq Free access required")
    output = Path(".cache") / f"{group}.jsonl"
    output.parent.mkdir(exist_ok=True)
    history = (
        [json.loads(line) for line in output.read_text(encoding="utf8").splitlines()]
        if resume
        else []
    )
    done = {(row["case"], row["mode"]) for row in history if row["attempts"]}
    allowance = min(
        remaining, (12 if group == "controls" else 18) - sum(r["attempts"] for r in history)
    )
    if allowance <= 0:
        raise SystemExit("Group allowance exhausted")
    limits = app.state.audit_limits
    # Reserve the rest of the daily allowance for the other group, including retries.
    limits.daily_limit = allowance
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client,
    ):
        with output.open("a" if resume else "x", encoding="utf8") as stream:
            for case in json.loads(CASES.read_text()):
                modes = [mode for mode in GROUPS[group] if (case["id"], mode) not in done]
                if not modes:
                    continue
                if limits.attempts:
                    await asyncio.sleep(61)
                for mode in modes:
                    body = {k: case[k] for k in ("description", "requirements")}
                    before = len(limits.attempts)
                    response = await client.post("/api/v1/audits", json={**body, "mode": mode})
                    row = dict(
                        case=case["id"],
                        mode=mode,
                        http=response.status_code,
                        attempts=len(limits.attempts) - before,
                        report=response.json(),
                    )
                    print(json.dumps(row), file=stream, flush=True)
                    print(row["case"], mode, response.status_code, row["attempts"], flush=True)
                    if response.status_code in (429, 503):
                        raise SystemExit("Stop on provider or capacity error")
                    if response.status_code != 200:
                        await asyncio.sleep(61)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("group", choices=GROUPS)
    parser.add_argument("--remaining", type=int, choices=range(1, 31), required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    asyncio.run(compare(args.group, args.remaining, args.resume))
