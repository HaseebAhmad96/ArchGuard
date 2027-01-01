"""Run once per model in separate processes for independent memory measurements."""

import json
import sys
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import psutil

from app.db.repository import connect, search
from app.retrieval.context_builder import pack
from app.retrieval.embeddings import Encoder
from app.retrieval.models import MODELS, ROOT
from app.retrieval.retriever import query_text
from app.schemas.audit import ArchitectureProposal

CASES = Path(__file__).with_name("retrieval_cases.json")


def score(expected, ranked):
    if not expected:
        return None

    def recall(k):
        return len(set(expected).intersection(ranked[:k])) / len(expected)

    return {
        "recall_1": recall(1),
        "recall_3": recall(3),
        "recall_5": recall(5),
        "rr": next((1 / i for i, key in enumerate(ranked, 1) if key in expected), 0),
    }


def evaluate(model):
    process = psutil.Process()
    started = perf_counter()
    encoder = Encoder(model)
    load_ms = round((perf_counter() - started) * 1000, 2)
    rows = []
    with connect() as db:
        for case in json.loads(CASES.read_text()):
            proposal = ArchitectureProposal(description=case["description"])
            start = perf_counter()
            vector = encoder.encode(query_text(proposal), query=True)
            mid = perf_counter()
            hits = search(db, model, vector)
            end = perf_counter()
            if len(hits) != 5:
                raise RuntimeError("Expected five retrieved passages")
            _, used = pack(proposal.model_dump_json(exclude={"mode"}, exclude_none=True), hits)
            ranked = [p.document_id for p in hits]
            chosen = [p.document_id for p in used.values()]
            expected = case["documents"]
            metrics = score(expected, ranked)
            if metrics:
                metrics["context_recall"] = score(expected, chosen)["recall_3"]
            rows.append(
                dict(
                    query=case["description"],
                    ranked=ranked,
                    chosen=chosen,
                    metrics=metrics,
                    encode_ms=round((mid - start) * 1000, 3),
                    search_ms=round((end - mid) * 1000, 3),
                )
            )
    valid = [r["metrics"] for r in rows if r["metrics"]]
    memory = process.memory_info()
    result = dict(
        model=MODELS[model][0],
        revision=MODELS[model][1],
        load_ms=load_ms,
        peak_mib=round(memory.peak_wset / 2**20, 2) if hasattr(memory, "peak_wset") else None,
        rss_mib=round(memory.rss / 2**20, 2),
        first_encode_ms=rows[0]["encode_ms"],
        median_encode_ms=median(r["encode_ms"] for r in rows[1:]),
        median_search_ms=median(r["search_ms"] for r in rows),
        **{k: round(mean(r[k] for r in valid), 4) for k in valid[0]},
    )
    print(json.dumps(result))
    (ROOT / f"{model}.json").write_text(json.dumps({**result, "cases": rows}, indent=2) + "\n")


if __name__ == "__main__":
    evaluate(sys.argv[1])
