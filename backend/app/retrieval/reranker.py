from functools import lru_cache

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from app.retrieval.models import RANKER, ROOT
from app.schemas.evidence import Passage


@lru_cache(maxsize=1)
def load():
    folder = ROOT / RANKER[1]
    tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tok.no_padding()
    tok.enable_truncation(max_length=512, strategy="only_second")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    session = ort.InferenceSession(
        str(folder / "model.onnx"), opts, providers=["CPUExecutionProvider"]
    )
    return tok, session


def rerank(query: str, hits: list[Passage]) -> list[tuple[float, Passage]]:
    tok, session = load()
    # Preserve space for the second sequence even for longer BGE queries.
    if len(tok.encode(query).ids) > 256:
        query = tok.decode(tok.encode(query).ids[:255])
    pairs = []
    for hit in hits:
        encoded = tok.encode(query, hit.heading + " " + hit.content)
        data = {
            "input_ids": encoded.ids,
            "attention_mask": encoded.attention_mask,
            "token_type_ids": encoded.type_ids,
        }
        inputs = {i.name: np.array([data[i.name]], dtype=np.int64) for i in session.get_inputs()}
        score = float(session.run(None, inputs)[0].item())
        if not np.isfinite(score):
            raise ValueError("invalid rank score")
        pairs.append((score, hit))
    return sorted(pairs, key=lambda pair: (-pair[0], pair[1].chunk_id))
