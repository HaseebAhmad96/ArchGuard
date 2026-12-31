"""Run one fresh process per variant. Gold suffixes are unique in this snapshot."""

import json
import sys
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import psutil

from app.db.repository import connect
from app.retrieval.context_builder import pack
from app.retrieval.hybrid import rank
from evaluation.evaluate_retrieval import score

ROOT = Path(__file__).parent
VARIANTS = {
    "A": "dense",
    "B": "keyword",
    "C": "hybrid",
    "D": "hybrid",
    "E": "hybrid",
    "F": "hybrid",
}


def run(key):
    cases = json.loads((ROOT / "advanced_retrieval_cases.json").read_text())
    rows = []
    with connect() as db:
        ids = [r[0] for r in db.execute("select right(id,8) from archguard.chunks")]
        assert len(ids) == len(set(ids)) and all(set(c["expected"]) <= set(ids) for c in cases)
        for case in cases:
            query = case["query"]
            start = perf_counter()
            ranked = rank(
                db,
                query,
                "minilm",
                (case["source"],) if key in "EF" else (),
                method=VARIANTS[key],
                rescore=key in "DF",
            )
            ms = round((perf_counter() - start) * 1000, 2)
            hits = [hit for _, hit in ranked[:5]]
            packed = pack(json.dumps({"description": query}), hits)[1] if hits else {}
            rows.append(
                dict(
                    ms=ms,
                    ids=[p.chunk_id[-8:] for p in hits],
                    logits=[s for s, _ in ranked[:5]],
                    packed=[p.chunk_id[-8:] for p in packed.values()],
                )
            )
    memory = psutil.Process().memory_info()
    result = dict(peak_mib=round(getattr(memory, "peak_wset", memory.rss) / 2**20, 1), rows=rows)
    (ROOT.parent / ".cache" / f"hybrid_{key}.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def summarize(key, data=None):
    cases = json.loads((ROOT / "advanced_retrieval_cases.json").read_text())
    data = data or json.loads((ROOT / f"results/hybrid_{key}.json").read_text())
    rows = data["rows"]
    metrics = []
    for row, c in zip(rows, cases, strict=True):
        labels = c["expected"]
        if labels:
            metrics.append(
                dict(
                    **score(labels, row["ids"]),
                    packed=len(set(labels) & set(row["packed"])) / len(labels),
                )
            )
    print(
        key,
        {k: round(mean(m[k] for m in metrics), 3) for k in metrics[0]},
        "negative hits",
        sum(bool(r["ids"]) for r, c in zip(rows, cases, strict=True) if not c["expected"]),
        "warm ms",
        median(r["ms"] for r in rows[1:]),
        "MiB",
        data["peak_mib"],
    )
    if key in "DF":
        from app.retrieval.relevance import MIN_LOGIT

        packed = []
        for c, r in zip(cases, rows, strict=True):
            if c["expected"]:
                retained = {
                    item
                    for item, logit in zip(r["ids"], r["logits"], strict=True)
                    if logit >= MIN_LOGIT
                }
                packed.append(
                    len(retained.intersection(c["expected"], r["packed"])) / len(c["expected"])
                )
        print("packed after gate", mean(packed))
        for split in ("tune", "check"):
            group = [
                (bool(c["expected"]), r["logits"][0])
                for c, r in zip(cases, rows, strict=True)
                if c["split"] == split
            ]
            print(
                split,
                [
                    (t, sum(y and s < t for y, s in group), sum(not y and s >= t for y, s in group))
                    for t in range(-9, 5)
                ],
            )


if __name__ == "__main__":
    for key in sys.argv[1]:
        result = None
        if "--read" not in sys.argv:
            result = run(key)
        summarize(key, result)
