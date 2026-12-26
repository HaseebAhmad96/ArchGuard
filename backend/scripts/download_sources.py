"""Fetch only reviewed manifest entries and check their pinned hashes."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from app.retrieval.models import ROOT

MANIFEST = Path(__file__).resolve().parents[2] / "knowledge/sources.json"


def download(source):
    path = ROOT / source["id"]
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == source.get("sha256"):
        return source
    response = httpx.get(source["url"], timeout=80)
    if response.status_code != 200:
        raise RuntimeError(f"{path.name}: HTTP {response.status_code}")
    data = response.content
    if source["id"].startswith("pg-"):
        data = data.split(b'<div id="docContent">')[-1].split(b'<div class="navfooter">')[0]
    digest = hashlib.sha256(data).hexdigest()
    if source["sha256"] != digest:
        raise RuntimeError(f"{path.name} has changed. Review before updating the manifest.")
    path.write_bytes(data)
    print(path.name, len(data), flush=True)
    return {**source, "sha256": digest}


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(5) as pool:
        sources = list(pool.map(download, json.loads(MANIFEST.read_text())))
    print(len(sources), "sources verified")
