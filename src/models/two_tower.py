"""Two-tower retrieval model."""


class TwoTowerModel:
    """User and title embedding model."""

    def fit(self, interactions):
        raise NotImplementedError

    def score(self, users, titles):
        raise NotImplementedError

