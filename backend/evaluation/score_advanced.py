"""Offline summaries for reviewed development runs. No provider or weights required."""

import json
from pathlib import Path
from statistics import median

from evaluation.score_workflows import score

ROOT = Path(__file__).parent


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def verification_summary(batches, cases):
    if len(cases) != 5 * len(batches):
        raise ValueError("Unexpected batch count")
    scored = []
    for i, batch in enumerate(batches):
        if batch["error"]:
            continue
        judgments = batch["judgments"]
        if [item["index"] for item in judgments] != list(range(5)):
            raise ValueError("Incomplete judgments")
        for case, item in zip(cases[i * 5 : i * 5 + 5], judgments, strict=True):
            scored.append((case["expected"], item["support"]))
    return dict(
        total=len(cases),
        scored=len(scored),
        correct=sum(x == y for x, y in scored),
        with_passage=sum(x != "unverified" for x, _ in scored),
        correct_with_passage=sum(x == y and x != "unverified" for x, y in scored),
        unsupported_or_contradicted=sum(x in {"unsupported", "contradicted"} for x, _ in scored),
        detected=sum(x == y and x in {"unsupported", "contradicted"} for x, y in scored),
        supported=sum(x == "supported" for x, _ in scored),
        rejected=sum(x == "supported" and x != y for x, y in scored),
    )


def evidence_summary(rows):
    findings = [f for row in rows for f in row["findings"] if f["sources"]]
    decisions = [flag for f in findings for flag in f["accurate"]]
    if any(len(f["sources"]) != len(f["accurate"]) for f in findings):
        raise ValueError("Missing citation decisions")
    return dict(
        citations=len(decisions),
        accurate=sum(decisions),
        cited=len(findings),
        fully_supported=sum(f["fully_supported"] for f in findings),
    )


def main():
    verification = load("results/verification.json")
    batches = verification["initial"]
    cases = load("verification_cases.json")
    print("first pass", verification_summary(batches, cases))
    retry = verification["retrial"]
    completed = batches.copy()
    completed[retry["retrial"]] = retry["result"]
    print("including recovery", verification_summary(completed, cases))
    print(
        "median successful batch ms", median(r["latency_ms"] for r in completed if not r["error"])
    )
    cases = load("workflow_cases.json")
    basic = load("results/workflows.json")
    for mode, rows in load("results/advanced.json").items():
        ids = {r["case"] for r in rows}
        subset = [case for case in cases if case["id"] in ids]
        print("subset", sorted(ids))
        for comparison, observations in basic.items():
            print(comparison, score([r for r in observations if r["case"] in ids], subset))
        print(mode, score(rows, subset), evidence_summary(rows))


if __name__ == "__main__":
    main()
