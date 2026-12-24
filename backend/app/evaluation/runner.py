import json
from pathlib import Path

from app.evaluation.metrics import precision_at_k, recall_at_k, reciprocal_rank


def evaluate_retrieval(dataset_path: str | Path, retrievals: dict[str, list[str]], k: int = 5) -> dict[str, float]:
    cases = json.loads(Path(dataset_path).read_text(encoding="utf-8"))
    scores = []
    for case in cases:
        retrieved = retrievals.get(case["id"], [])
        expected = set(case["expected_chunk_ids"])
        scores.append((precision_at_k(retrieved, expected, k), recall_at_k(retrieved, expected, k), reciprocal_rank(retrieved, expected)))
    if not scores:
        return {"cases": 0, "precision_at_k": 0.0, "recall_at_k": 0.0, "mrr": 0.0}
    return {"cases": len(scores), "precision_at_k": sum(item[0] for item in scores) / len(scores), "recall_at_k": sum(item[1] for item in scores) / len(scores), "mrr": sum(item[2] for item in scores) / len(scores)}
