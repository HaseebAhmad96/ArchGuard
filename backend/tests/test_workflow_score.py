from evaluation.score_workflows import score


def test_closed_label_scoring():
    cases = [{"id": "a", "expected": ["first", "second"]}, {"id": "b", "expected": ["third"]}]
    predictions = [
        {"label": 1, "sources": ["one"]},
        {"label": 1, "sources": []},
        {"label": None, "sources": []},
    ]
    rows = [
        dict(case="a", attempts=3, findings=predictions, status="partial", tokens=123, ms=500),
        dict(case="b", attempts=1, findings=[], status="failed", tokens=None, ms=None),
    ]
    result = score(rows, cases)
    assert result["matches"] == 1 and result["duplicates"] == 1
    assert result["precision"] == result["recall"] == result["f1"] == 1 / 3
    assert result["known_tokens"] == 123 and result["usage_rows"] == 1
    assert result["attempts"] == 4 and result["partial"] == 1
    assert result["cited_findings"] == result["citations"] == 1
