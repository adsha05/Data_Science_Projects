"""Business metric calculations."""


def average_watch_hours(watch_hours) -> float:
    """Compute average watch hours."""
    values = list(watch_hours)
    if not values:
        return 0.0
    return sum(values) / len(values)

