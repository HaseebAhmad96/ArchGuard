"""Summarize hand-matched synthetic findings. No network or model is required."""

import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).parent
RESULTS = ROOT / "results/workflows.json"


def score(rows: list[dict], cases: list[dict]) -> dict:
    labels = {case["id"]: case["expected"] for case in cases}
    if len(rows) != len(labels) or {row["case"] for row in rows} != set(labels):
        raise ValueError("Expected one observation per case")
    tp = predictions = duplicates = citations = cited = 0
    for row in rows:
        matches = set()
        for finding in row["findings"]:
            predictions += 1
            citations += len(finding["sources"])
            cited += bool(finding["sources"])
            match = finding["label"]
            if match is None:
                continue
            if not 1 <= match <= len(labels[row["case"]]):
                raise ValueError("Invalid label index")
            if match in matches:
                duplicates += 1
            matches.add(match)
        tp += len(matches)
    expected = sum(len(v) for v in labels.values())
    known = [r for r in rows if r["tokens"] is not None]
    elapsed = [r["ms"] for r in rows if r["ms"] is not None]
    return dict(
        matches=tp,
        predictions=predictions,
        expected=expected,
        precision=tp / predictions if predictions else None,
        recall=tp / expected if expected else None,
        f1=2 * tp / (predictions + expected) if predictions + expected else None,
        completed=sum(r["status"] == "completed" for r in rows),
        partial=sum(r["status"] == "partial" for r in rows),
        duplicates=duplicates,
        citations=citations,
        cited_findings=cited,
        known_tokens=sum(r["tokens"] for r in known),
        usage_rows=len(known),
        median_ms=median(elapsed) if elapsed else None,
        attempts=sum(r["attempts"] for r in rows),
    )


if __name__ == "__main__":
    cases = json.loads((ROOT / "workflow_cases.json").read_text(encoding="utf8"))
    for mode, rows in json.loads(RESULTS.read_text(encoding="utf8")).items():
        print(mode, json.dumps(score(rows, cases)))
