"""Synthetic data generation for the Netflix recommendation project."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SyntheticDataConfig:
    """Configuration for synthetic bronze data generation."""

    n_users: int = 5_000
    n_titles: int = 1_000
    n_watch_events: int = 100_000
    n_search_events: int = 25_000
    n_impression_events: int = 200_000
    n_ratings: int = 40_000
    random_seed: int = 42


def generate_users(config: SyntheticDataConfig) -> pd.DataFrame:
    """Generate synthetic user profiles."""
    rng = np.random.default_rng(config.random_seed)
    countries = ["US", "India", "UK", "Canada", "Mexico"]
    languages = ["English", "Hindi", "Spanish", "Korean", "French"]
    devices = ["TV", "Mobile", "Desktop", "Tablet"]
    plans = ["Basic", "Standard", "Premium"]
    segments = ["new", "casual", "regular", "power"]

    return pd.DataFrame(
        {
            "user_id": range(1, config.n_users + 1),
            "signup_date": pd.to_datetime("2023-01-01")
            + pd.to_timedelta(rng.integers(0, 900, config.n_users), unit="D"),
            "country": rng.choice(countries, config.n_users),
            "age_group": rng.choice(["18-24", "25-34", "35-44", "45-54", "55+"], config.n_users),
            "preferred_language": rng.choice(languages, config.n_users),
            "subscription_plan": rng.choice(plans, config.n_users),
            "device_primary": rng.choice(devices, config.n_users),
            "is_kids_profile": rng.choice([0, 1], config.n_users, p=[0.9, 0.1]),
            "user_segment": rng.choice(segments, config.n_users, p=[0.2, 0.35, 0.3, 0.15]),
        }
    )


def generate_titles(config: SyntheticDataConfig) -> pd.DataFrame:
    """Generate synthetic movie and series catalog rows."""
    rng = np.random.default_rng(config.random_seed + 1)
    genres = [
        "Drama",
        "Comedy",
        "Thriller",
        "Sci-Fi",
        "Romance",
        "Documentary",
        "Action",
        "Horror",
        "Kids",
        "Crime",
    ]
    languages = ["English", "Hindi", "Spanish", "Korean", "French"]

    return pd.DataFrame(
        {
            "title_id": range(1, config.n_titles + 1),
            "title_name": [f"Title_{i}" for i in range(1, config.n_titles + 1)],
            "content_type": rng.choice(["Movie", "Series"], config.n_titles, p=[0.6, 0.4]),
            "genre_primary": rng.choice(genres, config.n_titles),
            "genre_secondary": rng.choice(genres, config.n_titles),
            "language": rng.choice(languages, config.n_titles),
            "release_year": rng.integers(1990, 2027, config.n_titles),
            "runtime_minutes": rng.integers(25, 180, config.n_titles),
            "maturity_rating": rng.choice(["G", "PG", "PG-13", "TV-14", "R"], config.n_titles),
            "global_popularity_score": rng.beta(2, 5, config.n_titles).round(4),
        }
    )


def generate_watch_events(
    users: pd.DataFrame, titles: pd.DataFrame, config: SyntheticDataConfig
) -> pd.DataFrame:
    """Generate synthetic watch behavior."""
    rng = np.random.default_rng(config.random_seed + 2)
    user_ids = rng.choice(users["user_id"].to_numpy(), config.n_watch_events)
    title_ids = rng.choice(titles["title_id"].to_numpy(), config.n_watch_events)
    start_date = pd.to_datetime("2025-01-01")
    event_days = rng.integers(0, 365, config.n_watch_events)
    watch_minutes = np.clip(rng.exponential(scale=35, size=config.n_watch_events), 1, 180)
    percent_completed = rng.beta(2, 2, config.n_watch_events)
    event_types = np.where(
        percent_completed > 0.8,
        "complete",
        np.where(percent_completed > 0.3, "partial", "abandon"),
    )

    return pd.DataFrame(
        {
            "event_id": range(1, config.n_watch_events + 1),
            "user_id": user_ids,
            "title_id": title_ids,
            "event_timestamp": start_date + pd.to_timedelta(event_days, unit="D"),
            "session_id": rng.integers(1, max(2, config.n_watch_events // 3), config.n_watch_events),
            "watch_minutes": watch_minutes.round(2),
            "percent_completed": percent_completed.round(3),
            "event_type": event_types,
            "device_type": rng.choice(["TV", "Mobile", "Desktop", "Tablet"], config.n_watch_events),
            "source_surface": rng.choice(
                ["homepage", "search", "continue_watching", "trending", "because_you_watched"],
                config.n_watch_events,
            ),
            "rank_position": rng.integers(1, 51, config.n_watch_events),
            "was_recommended": rng.choice([0, 1], config.n_watch_events, p=[0.25, 0.75]),
        }
    )


def generate_search_events(users: pd.DataFrame, config: SyntheticDataConfig) -> pd.DataFrame:
    """Generate synthetic search events."""
    rng = np.random.default_rng(config.random_seed + 3)
    queries = ["comedy", "drama", "korean thriller", "kids", "action", "romance", "documentary"]

    return pd.DataFrame(
        {
            "search_id": range(1, config.n_search_events + 1),
            "user_id": rng.choice(users["user_id"].to_numpy(), config.n_search_events),
            "search_timestamp": pd.to_datetime("2025-01-01")
            + pd.to_timedelta(rng.integers(0, 365, config.n_search_events), unit="D"),
            "query_text": rng.choice(queries, config.n_search_events),
            "results_returned": rng.integers(0, 80, config.n_search_events),
            "clicked_result": rng.choice([0, 1], config.n_search_events, p=[0.55, 0.45]),
        }
    )


def generate_impression_events(
    users: pd.DataFrame, titles: pd.DataFrame, config: SyntheticDataConfig
) -> pd.DataFrame:
    """Generate synthetic recommendation impression events."""
    rng = np.random.default_rng(config.random_seed + 4)

    return pd.DataFrame(
        {
            "impression_id": range(1, config.n_impression_events + 1),
            "user_id": rng.choice(users["user_id"].to_numpy(), config.n_impression_events),
            "title_id": rng.choice(titles["title_id"].to_numpy(), config.n_impression_events),
            "impression_timestamp": pd.to_datetime("2025-01-01")
            + pd.to_timedelta(rng.integers(0, 365, config.n_impression_events), unit="D"),
            "surface": rng.choice(["homepage", "search", "trending", "my_list"], config.n_impression_events),
            "rank_position": rng.integers(1, 51, config.n_impression_events),
            "clicked": rng.choice([0, 1], config.n_impression_events, p=[0.82, 0.18]),
        }
    )


def generate_ratings(
    users: pd.DataFrame, titles: pd.DataFrame, config: SyntheticDataConfig
) -> pd.DataFrame:
    """Generate synthetic explicit ratings."""
    rng = np.random.default_rng(config.random_seed + 5)

    return pd.DataFrame(
        {
            "rating_id": range(1, config.n_ratings + 1),
            "user_id": rng.choice(users["user_id"].to_numpy(), config.n_ratings),
            "title_id": rng.choice(titles["title_id"].to_numpy(), config.n_ratings),
            "rating_timestamp": pd.to_datetime("2025-01-01")
            + pd.to_timedelta(rng.integers(0, 365, config.n_ratings), unit="D"),
            "rating": rng.integers(1, 6, config.n_ratings),
        }
    )


def generate_bronze_data(config: SyntheticDataConfig) -> dict[str, pd.DataFrame]:
    """Generate all bronze datasets in memory."""
    users = generate_users(config)
    titles = generate_titles(config)
    return {
        "users": users,
        "titles": titles,
        "watch_events": generate_watch_events(users, titles, config),
        "search_events": generate_search_events(users, config),
        "impression_events": generate_impression_events(users, titles, config),
        "ratings": generate_ratings(users, titles, config),
    }


def write_bronze_data(
    output_dir: str | Path, datasets: dict[str, pd.DataFrame]
) -> dict[str, str]:
    """Write bronze datasets as Parquet and return dataset output paths."""
    output_path = Path(output_dir)
    output_paths: dict[str, str] = {}

    for dataset_name, dataset in datasets.items():
        dataset_dir = output_path / dataset_name
        dataset_dir.mkdir(parents=True, exist_ok=True)
        dataset.to_parquet(dataset_dir / f"{dataset_name}.parquet", index=False)
        output_paths[dataset_name] = str(dataset_dir)

    return output_paths


def main() -> None:
    """Generate default synthetic bronze data under the project data directory."""
    project_root = Path(__file__).resolve().parents[2]
    config = SyntheticDataConfig()
    datasets = generate_bronze_data(config)
    write_bronze_data(project_root / "data" / "bronze", datasets)


if __name__ == "__main__":
    main()
