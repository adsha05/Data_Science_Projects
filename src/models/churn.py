"""Churn prediction model."""


class ChurnModel:
    """Predict subscriber churn risk."""

    def fit(self, training_data):
        raise NotImplementedError

    def predict_proba(self, features):
        raise NotImplementedError

