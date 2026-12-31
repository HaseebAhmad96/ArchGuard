"""Six batches of five synthetic claims. Run only with six available requests."""

import asyncio
import json
from pathlib import Path

from app.db.repository import connect
from app.main import app
from app.verification.verifier import verify


async def main():
    cases = json.loads(Path(__file__).with_name("verification_cases.json").read_text())
    with connect() as db:
        rows = db.execute("select right(id,8),content from archguard.chunks").fetchall()
    assert len(dict(rows)) == len(rows) > 0
    passages = dict(rows)
    async with app.router.lifespan_context(app):
        if not app.state.provider:
            raise SystemExit("Live opt-in required")
        limits = app.state.audit_limits
        limits.daily_limit = 6
        with Path(".cache/verification.jsonl").open("x") as output:
            for start in range(0, len(cases), 5):
                group = cases[start : start + 5]
                entries = [
                    dict(
                        proposal=c["proposal"],
                        claim=c["claim"],
                        passages=[passages[c["passage"]]] if c["passage"] else [],
                    )
                    for c in group
                ]
                result = await verify(entries, app.state.provider, limits)
                print(result.model_dump_json(), file=output, flush=True)
                print(start, result.error, result.attempts, flush=True)
                if result.error in ("provider_rate_limited", "provider_access_denied"):
                    break
                if start + 5 < len(cases):
                    await asyncio.sleep(61)


if __name__ == "__main__":
    asyncio.run(main())
