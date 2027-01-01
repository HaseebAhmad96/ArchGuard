"""Synthetic tracking benchmark. Live verification requires explicit opt-in and quota."""

import argparse
import asyncio
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from app.schemas.comparison import STATUSES, ComparisonRequest
from app.services.comparison_service import THRESHOLD, compare

ROOT = Path(__file__).parent
DATA = json.loads((ROOT / "revision_cases.json").read_text(encoding="utf8"))


CHALLENGE = json.loads((ROOT / "revision_challenge.json").read_text(encoding="utf8"))
DATA["cases"].extend(CHALLENGE["cases"])


def snapshot(side, problems):
    findings = []
    for key in side["findings"]:
        name, _, severity = key.partition("/")
        category, title, observation, recommendation, impact = problems[name]
        findings.append(
            dict(
                category=category,
                title=title,
                observation=observation,
                recommendation=recommendation,
                impact=impact,
                severity=severity or "high",
                severity_rationale=impact,
                trade_offs="Implementation and maintenance effort.",
            )
        )
    description = " ".join(
        dict.fromkeys([side["extra"]] + [f["observation"] for f in findings])
    ).strip()
    return dict(
        proposal=dict(description=description, requirements=side["requirements"]),
        report=dict(
            summary="Synthetic development review.",
            status=side.get("status", "completed"),
            findings=findings,
            open_questions=[],
            metrics=dict(
                provider="fixture",
                model="synthetic",
                prompt_version="v1",
                latency_ms=0,
                api_attempts=0,
                input_tokens=0,
                output_tokens=0,
            ),
        ),
    )


def request(case) -> ComparisonRequest:
    problems = (CHALLENGE if case["split"] == "challenge" else DATA)["problems"]
    return ComparisonRequest(
        previous=snapshot(case["previous"], problems), current=snapshot(case["current"], problems)
    )


def events(report):
    def idx(ref):
        return ref.index if ref else "-"

    return [f"{idx(c.previous)}:{idx(c.current)}:{c.status}" for c in report.changes]


def ratio(a, b):
    return a / b if b else None


def score(rows):
    gold = {c["id"]: c["expected"] for c in DATA["cases"]}
    expected = {(r["id"], e) for r in rows for e in gold[r["id"]]}
    predicted = {(r["id"], e) for r in rows for e in r["events"]}

    def links(values):
        return {(key, e.rsplit(":", 1)[0]) for key, e in values if "-" not in e}

    truth, found = links(expected), links(predicted)
    correct = len(truth & found)
    scores = {}
    errors = {}
    for status in STATUSES:
        a, b = (
            {pair for pair in items if pair[1].endswith(":" + status)}
            for items in (expected, predicted)
        )
        scores[status] = ratio(2 * len(a & b), len(a) + len(b))
        if status in ("resolved", "new"):
            errors[status] = ratio(len(b - a), len(b))
    valid = [s for s in scores.values() if s is not None]
    return dict(
        pairs=len(rows),
        expected_links=len(truth),
        predicted_links=len(found),
        correct=correct,
        precision=ratio(correct, len(found)),
        recall=ratio(correct, len(truth)),
        matching_f1=ratio(2 * correct, len(truth) + len(found)),
        by_class=scores,
        macro_f1=ratio(sum(valid), len(valid)),
        false_rates=errors,
        review_rate=ratio(sum(e.endswith(":needs_review") for _, e in predicted), len(predicted)),
        median_ms=median(r["ms"] for r in rows),
    )


def measure(method, cases, threshold):
    rows = []
    for case in cases:
        pair = request(case)
        start = perf_counter()
        result = compare(pair, method, threshold)
        rows.append(
            dict(id=case["id"], events=events(result), ms=round((perf_counter() - start) * 1000, 3))
        )
    return rows


def benchmark(tune):
    (ROOT.parent / ".cache").mkdir(exist_ok=True)
    data = {}
    for method in ("exact", "semantic", "hybrid"):
        if tune:
            if method == "exact":
                continue
            cases = [c for c in DATA["cases"] if c["split"] == "tune"]
            for threshold in (0.45, 0.55, 0.60, 0.70, 0.80):
                summary = score(measure(method, cases, threshold))
                print(method, threshold, summary["matching_f1"], summary["macro_f1"])
            continue
        rows = measure(method, DATA["cases"], THRESHOLD)
        data[method] = dict(threshold=THRESHOLD, rows=rows, all_cases=score(rows))
        print(method, "all", score(rows))
        for split in ("tune", "check", "challenge"):
            summary = score(
                [r for r, c in zip(rows, DATA["cases"], strict=True) if c["split"] == split]
            )
            data[method][split] = summary
            print(method, split, summary)
    if data:
        (ROOT.parent / ".cache/revisions.json").write_text(json.dumps(data, indent=2) + "\n")


async def simulate():
    """Exercise advisory routing without credentials. No quality or usage claims."""
    from app.core.rate_limits import AuditLimits
    from app.providers.base import Completion
    from app.services.comparison_service import run_comparison

    class Stub:
        async def generate(self, system, user, schema, *, max_tokens):
            judgments = [
                dict(change_index=item["change_index"], verdict="unclear", excerpt="")
                for item in json.loads(user)
            ]
            return Completion(json.dumps(dict(judgments=judgments)))

    now = 0
    limits = AuditLimits(clock=lambda: now)
    batches = []
    for case in DATA["cases"]:
        pair = request(case)
        pair.verify_ambiguous = True
        now += 61
        result = await run_comparison(pair, Stub(), limits)
        assert result.metrics.verification in {"completed", "not_applicable"}
        assert events(result) == events(compare(pair))
        if result.metrics.api_attempts:
            batches.append(case["id"])
    print("Simulated only. Cases triggering an advice batch", batches)


async def live(remaining):
    from app.main import app
    from app.services.comparison_service import run_comparison

    (ROOT.parent / ".cache").mkdir(exist_ok=True)
    async with app.router.lifespan_context(app):
        if not app.state.provider:
            raise SystemExit("Live opt-in required")
        limits = app.state.audit_limits
        limits.daily_limit = remaining
        with (ROOT.parent / ".cache/revision_advice.jsonl").open("x") as stream:
            for case in DATA["cases"]:
                if len(limits.attempts) >= remaining:
                    break
                pair = request(case)
                pair.verify_ambiguous = True
                result = await run_comparison(pair, app.state.provider, limits)
                print(
                    json.dumps(
                        dict(
                            id=case["id"],
                            metrics=result.metrics.model_dump(),
                            advice=[c.advice.model_dump() for c in result.changes if c.advice],
                        )
                    ),
                    file=stream,
                    flush=True,
                )
                if result.metrics.verification == "failed":
                    break
                if result.metrics.api_attempts and len(limits.attempts) < remaining:
                    await asyncio.sleep(61)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--simulate", action="store_true")
    group.add_argument("--tune", action="store_true")
    group.add_argument("--live-remaining", type=int, choices=range(1, 31))
    args = parser.parse_args()
    if args.simulate:
        asyncio.run(simulate())
    elif args.live_remaining:
        asyncio.run(live(args.live_remaining))
    else:
        benchmark(args.tune)
