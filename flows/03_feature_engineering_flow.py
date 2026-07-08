"""Metaflow pipeline for building gold recommendation features."""

from pathlib import Path
import sys

from metaflow import FlowSpec, step


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from features.interaction_features import build_gold_feature_tables  # noqa: E402


class NetflixFeatureEngineeringFlow(FlowSpec):
    """Create model-ready gold tables from silver recommendation data."""

    @step
    def start(self):
        """Define feature engineering paths."""
        self.silver_path = str(PROJECT_ROOT / "data" / "silver")
        self.gold_path = str(PROJECT_ROOT / "data" / "gold")
        self.next(self.build_gold_tables)

    @step
    def build_gold_tables(self):
        """Build and save user, title, interaction, and ranking feature tables."""
        self.gold_tables = build_gold_feature_tables(self.silver_path, self.gold_path)
        self.gold_row_counts = {table_name: len(table) for table_name, table in self.gold_tables.items()}
        print("Gold row counts:")
        print(self.gold_row_counts)
        self.next(self.end)

    @step
    def end(self):
        """Finish feature engineering."""
        print("Feature engineering complete.")
        print("Gold path:", self.gold_path)
        print("Gold row counts:", self.gold_row_counts)


def run() -> None:
    """Run feature engineering outside Metaflow."""
    tables = build_gold_feature_tables(PROJECT_ROOT / "data" / "silver", PROJECT_ROOT / "data" / "gold")
    print({table_name: len(table) for table_name, table in tables.items()})


if __name__ == "__main__":
    NetflixFeatureEngineeringFlow()
