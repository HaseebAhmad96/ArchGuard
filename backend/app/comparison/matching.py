from functools import lru_cache


def assign(scores: list[list[float]], threshold: float) -> dict[int, int]:
    """Maximize total eligible weight, allowing unmatched findings on either side."""

    @lru_cache(None)
    def best(i: int, mask: int):
        if i == len(scores):
            return 0.0, ()
        winner = best(i + 1, mask)
        for j, value in enumerate(scores[i]):
            if value < threshold or mask & (1 << j):
                continue
            weight, pairs = best(i + 1, mask | (1 << j))
            candidate = (value + weight, ((i, j),) + pairs)
            if candidate[0] > winner[0]:
                winner = candidate
        return winner

    return dict(best(0, 0)[1])


def ambiguous(scores: list[list[float]], threshold: float) -> tuple[set[int], set[int]]:
    """Hold out both sides of near ties, including possible splits and merges."""
    left, right = set(), set()
    for i, row in enumerate(scores):
        for j, value in enumerate(row):
            if value < threshold:
                continue
            column = [r[j] for r in scores]
            if (
                sum(v >= max(row) - 0.04 for v in row) > 1
                or sum(v >= max(column) - 0.04 for v in column) > 1
            ):
                left.add(i)
                right.add(j)
    return left, right
