"""Popularity recommender."""


class PopularityRecommender:
    """Recommend titles by aggregate popularity."""

    def fit(self, interactions):
        raise NotImplementedError

    def recommend(self, user_id, k: int = 10):
        raise NotImplementedError

