from collections.abc import Sequence


def precision_at_k(retrieved_ids: Sequence[str], expected_ids: set[str], k: int) -> float:
    retrieved = list(retrieved_ids)[:k]
    return sum(item in expected_ids for item in retrieved) / len(retrieved) if retrieved else 0.0


def recall_at_k(retrieved_ids: Sequence[str], expected_ids: set[str], k: int) -> float:
    if not expected_ids:
        return 0.0
    return len(set(retrieved_ids[:k]) & expected_ids) / len(expected_ids)


def reciprocal_rank(retrieved_ids: Sequence[str], expected_ids: set[str]) -> float:
    for index, item in enumerate(retrieved_ids, start=1):
        if item in expected_ids:
            return 1 / index
    return 0.0


def citation_accuracy(cited_ids: Sequence[str], valid_ids: set[str]) -> float:
    if not cited_ids:
        return 0.0
    return sum(item in valid_ids for item in cited_ids) / len(cited_ids)


def unsupported_claim_rate(total_claims: int, supported_claims: int) -> float:
    if total_claims <= 0:
        return 0.0
    return max(0, total_claims - supported_claims) / total_claims
