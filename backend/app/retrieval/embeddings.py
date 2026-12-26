from functools import lru_cache

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from app.retrieval.models import MODELS, ROOT


def tokenizer(model: str) -> Tokenizer:
    tok = Tokenizer.from_file(str(ROOT / MODELS[model][1] / "tokenizer.json"))
    tok.no_padding()
    tok.no_truncation()
    return tok


class Encoder:
    def __init__(self, model):
        self.model = model
        self.tokenizer = tokenizer(model)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        path = ROOT / MODELS[model][1] / "model.onnx"
        self.session = ort.InferenceSession(str(path), opts, providers=["CPUExecutionProvider"])
        self.limit = 512 if model == "bge" else 256

    def encode(self, text: str, *, query: bool = False) -> list[float]:
        if query and self.model == "bge":
            text = "Represent this sentence for searching relevant passages: " + text
        ids = self.tokenizer.encode(text).ids
        if len(ids) > self.limit:
            raise ValueError("embedding_input_too_long")
        tokens = np.asarray([ids], dtype=np.int64)
        inputs = {
            "input_ids": tokens,
            "attention_mask": np.ones_like(tokens),
            "token_type_ids": np.zeros_like(tokens),
        }
        hidden = self.session.run(
            None, {i.name: inputs[i.name] for i in self.session.get_inputs()}
        )[0]
        # One unpadded sequence. BGE uses CLS and MiniLM averages token embeddings.
        vector = hidden[0, 0] if self.model == "bge" else hidden[0].mean(axis=0)
        norm = np.linalg.norm(vector)
        if vector.shape != (384,) or not np.isfinite(norm) or norm == 0:
            raise RuntimeError("Invalid vector")
        return (vector / norm).tolist()


@lru_cache(maxsize=1)
def get_encoder(model):
    return Encoder(model)
