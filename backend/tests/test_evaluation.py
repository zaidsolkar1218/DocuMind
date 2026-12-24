from app.evaluation.metrics import (
    citation_accuracy,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    unsupported_claim_rate,
)


def test_retrieval_metrics() -> None:
    retrieved = ["c2", "c1", "c9"]
    expected = {"c1", "c3"}

    assert precision_at_k(retrieved, expected, 2) == 0.5
    assert recall_at_k(retrieved, expected, 2) == 0.5
    assert reciprocal_rank(retrieved, expected) == 0.5


def test_citation_and_unsupported_claim_metrics() -> None:
    assert citation_accuracy(["c1", "bad"], {"c1"}) == 0.5
    assert unsupported_claim_rate(4, 3) == 0.25
