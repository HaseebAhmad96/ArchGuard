import hashlib
import re

from bs4 import BeautifulSoup


def paragraphs(raw, source):
    heading = source["title"]
    if source["id"].startswith("pg-"):
        soup = BeautifulSoup(raw, "html.parser")
        for item in soup.select("h2,h3,h4,h5,p,dt"):
            text = " ".join(item.get_text().split()).rstrip(" #")
            if item.name.startswith("h"):
                heading = text
            elif text:
                yield heading, text
        return
    raw = re.sub(r"\A---.*?\n---|<!--.*?-->|~~~.*?~~~|```.*?```|\{\{.*?\}\}", "", raw, flags=re.S)
    raw = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", raw)
    for block in re.split(r"\n\s*\n|(?=^#{1,6} )", raw, flags=re.M):
        if block.startswith("#"):
            title, _, block = block.partition("\n")
            heading = title.strip("# ").split(" {")[0]
        text = " ".join(block.split())
        if text:
            yield heading, text


def split(text, tok, limit, overlap=40):
    offsets = tok.encode(text, add_special_tokens=False).offsets
    for start in range(0, len(offsets), limit - overlap):
        yield text[offsets[start][0] : offsets[min(start + limit, len(offsets)) - 1][1]]
        if start + limit >= len(offsets):
            break


def chunks(raw, source, tok):
    # Use the smaller model's window for a shared evaluation corpus.
    current = ""
    previous = ""
    seen = set()

    def make(heading, text):
        count = len(tok.encode(text).ids)
        if count > 256:
            raise ValueError("Chunk exceeds shared token budget")
        key = hashlib.sha256(f"{heading}\n{text}".encode()).hexdigest()[:24]
        return (source["id"] + "-" + key, source["id"], heading, text, count)

    for heading, paragraph in paragraphs(raw, source):
        if current and (
            heading != previous or len(tok.encode(current + " " + paragraph).ids) > 240
        ):
            row = make(previous, current)
            if row[0] not in seen:
                seen.add(row[0])
                yield row
            current = ""
        previous = heading
        for part in split(paragraph, tok, 236):
            if current and len(tok.encode(current + " " + part).ids) > 240:
                row = make(previous, current)
                if row[0] not in seen:
                    seen.add(row[0])
                    yield row
                current = ""
            current = (current + " " + part).strip()
    if current:
        row = make(previous, current)
        if row[0] not in seen:
            yield row
