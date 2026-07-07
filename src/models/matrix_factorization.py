"""Matrix factorization recommender."""


class MatrixFactorizationRecommender:
    """Latent-factor recommendation model."""

    def fit(self, interactions):
        raise NotImplementedError

    def recommend(self, user_id, k: int = 10):
        raise NotImplementedError

