"""Item similarity recommender."""


class ItemSimilarityRecommender:
    """Recommend titles using item-item similarity."""

    def fit(self, interactions):
        raise NotImplementedError

    def recommend(self, user_id, k: int = 10):
        raise NotImplementedError

