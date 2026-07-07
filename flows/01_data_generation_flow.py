"""Metaflow pipeline for generating synthetic Netflix bronze datasets."""

from __future__ import annotations

import sys
from pathlib import Path

from metaflow import FlowSpec, step


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from data.generate_synthetic_data import (  # noqa: E402
    SyntheticDataConfig,
    generate_impression_events,
    generate_ratings,
    generate_search_events,
    generate_titles,
    generate_users,
    generate_watch_events,
    write_bronze_data,
)


class NetflixDataGenerationFlow(FlowSpec):
    """Generate synthetic bronze data for recommender experimentation."""

    @step
    def start(self):
        """Define project paths and synthetic data size."""
        self.config = SyntheticDataConfig()
        self.output_dir = str(PROJECT_ROOT / "data" / "bronze")
        self.next(self.generate_users)

    @step
    def generate_users(self):
        """Generate synthetic user profiles."""
        self.users = generate_users(self.config)
        self.next(self.generate_titles)

    @step
    def generate_titles(self):
        """Generate synthetic movie and series catalog."""
        self.titles = generate_titles(self.config)
        self.next(self.generate_watch_events)

    @step
    def generate_watch_events(self):
        """Generate synthetic watch behavior."""
        self.watch_events = generate_watch_events(self.users, self.titles, self.config)
        self.next(self.generate_search_events)

    @step
    def generate_search_events(self):
        """Generate synthetic search behavior."""
        self.search_events = generate_search_events(self.users, self.config)
        self.next(self.generate_impression_events)

    @step
    def generate_impression_events(self):
        """Generate synthetic recommendation impressions."""
        self.impression_events = generate_impression_events(self.users, self.titles, self.config)
        self.next(self.generate_ratings)

    @step
    def generate_ratings(self):
        """Generate synthetic explicit ratings."""
        self.ratings = generate_ratings(self.users, self.titles, self.config)
        self.next(self.save_data)

    @step
    def save_data(self):
        """Save bronze data as Parquet."""
        datasets = {
            "users": self.users,
            "titles": self.titles,
            "watch_events": self.watch_events,
            "search_events": self.search_events,
            "impression_events": self.impression_events,
            "ratings": self.ratings,
        }
        self.output_paths = write_bronze_data(self.output_dir, datasets)
        self.next(self.end)

    @step
    def end(self):
        """Report generated output paths."""
        print("Synthetic Netflix-style bronze data generated.")
        print(self.output_paths)


if __name__ == "__main__":
    NetflixDataGenerationFlow()
