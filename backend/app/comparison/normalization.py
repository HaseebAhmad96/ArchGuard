import hashlib
import re

from app.schemas.audit import Finding
from app.schemas.comparison import Reference


def normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def reference(index: int, finding: Finding) -> Reference:
    key = f"{index}:{finding.model_dump_json()}"
    return Reference(id=hashlib.sha256(key.encode()).hexdigest()[:20], index=index, finding=finding)


def identifiers(f: Finding) -> set[str]:
    # Preserve exact technical identifiers such as customer_id.
    return set(re.findall(r"\b[a-z]\w*_\w+\b", normalize(f.title + " " + f.observation)))


def representation(f: Finding) -> str:
    return normalize(" ".join([f.title, f.observation, f.recommendation, f.impact]))
