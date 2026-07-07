"""Ranking model."""


class RankingModel:
    """Rank candidate recommendations."""

    def fit(self, training_data):
        raise NotImplementedError

    def predict(self, features):
        raise NotImplementedError

