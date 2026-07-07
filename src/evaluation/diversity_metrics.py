"""Recommendation diversity metrics."""


def catalog_coverage(recommended_items, catalog_items) -> float:
    """Compute catalog coverage."""
    catalog = set(catalog_items)
    if not catalog:
        return 0.0
    return len(set(recommended_items) & catalog) / len(catalog)

