from evaluation.business_metrics import average_watch_hours
from evaluation.diversity_metrics import catalog_coverage
from evaluation.ranking_metrics import precision_at_k


def test_precision_at_k():
    assert precision_at_k(["a", "b"], ["a", "c"], 2) == 0.5


def test_catalog_coverage():
    assert catalog_coverage(["a", "b"], ["a", "b", "c", "d"]) == 0.5


def test_average_watch_hours():
    assert average_watch_hours([1, 2, 3]) == 2

