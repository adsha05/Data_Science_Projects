"""A/B test analysis utilities."""


def lift(control_mean: float, treatment_mean: float) -> float:
    """Compute relative lift from control to treatment."""
    if control_mean == 0:
        return 0.0
    return (treatment_mean - control_mean) / control_mean

