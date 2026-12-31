from app.schemas.evidence import Passage

# Highest integer cutoff with no misses or false accepts on the tuning subset.
MIN_LOGIT = -6.0


def select(ranked: list[tuple[float, Passage]]) -> list[Passage]:
    return [hit for logit, hit in ranked[:5] if logit >= MIN_LOGIT]
