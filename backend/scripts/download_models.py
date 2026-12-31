import hashlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

from app.retrieval.models import MODELS, RANKER, ROOT


def download(model):
    name, revision, checksum = RANKER if model == "reranker" else MODELS[model]
    folder = ROOT / revision
    folder.mkdir(parents=True, exist_ok=True)
    for filename in ["tokenizer.json", "onnx/model.onnx"]:
        if filename == "tokenizer.json":
            expected = {
                "reranker": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
                "bge": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
                "minilm": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
            }[model]
        else:
            expected = checksum
        path = folder / filename.split("/")[-1]
        if path.exists() and (hashlib.sha256(path.read_bytes()).hexdigest() == expected):
            continue
        url = f"https://huggingface.co/{name}/resolve/{revision}/{filename}"
        temp = path.with_suffix(".partial")
        for attempt in range(10):
            offset = temp.stat().st_size if temp.exists() else 0
            headers = {"Range": f"bytes={offset}-"} if offset else {}
            try:
                with httpx.stream(
                    "GET", url, headers=headers, follow_redirects=True, timeout=120
                ) as r:
                    if r.status_code not in (200, 206):
                        raise RuntimeError(f"{name}: HTTP {r.status_code}")
                    print(model, r.status_code, offset, flush=True)
                    with temp.open("ab" if r.status_code == 206 else "wb") as stream:
                        for data in r.iter_bytes():
                            stream.write(data)
                break
            except httpx.TransportError:
                if attempt == 9:
                    raise
                time.sleep(2)
        if hashlib.sha256(temp.read_bytes()).hexdigest() != expected:
            raise RuntimeError("Invalid model file checksum")
        temp.replace(path)
        print(name, filename, path.stat().st_size, flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(download, ["reranker"] if "--reranker" in sys.argv else MODELS))
