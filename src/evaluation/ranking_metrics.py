"""Ranking evaluation metrics."""


def precision_at_k(relevant_items, recommended_items, k: int) -> float:
    """Compute precision at k."""
    if k <= 0:
        return 0.0
    top_k = recommended_items[:k]
    if not top_k:
        return 0.0
    return len(set(relevant_items) & set(top_k)) / len(top_k)

