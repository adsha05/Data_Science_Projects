"""User-title interaction feature engineering."""

from pathlib import Path

import numpy as np
import pandas as pd


def build_gold_feature_tables(silver_path: str | Path, gold_path: str | Path) -> dict[str, pd.DataFrame]:
    """Build model-ready gold feature tables from silver data."""
    silver = Path(silver_path)
    gold = Path(gold_path)
    gold.mkdir(parents=True, exist_ok=True)

    users = pd.read_parquet(silver / "users_clean.parquet")
    titles = pd.read_parquet(silver / "titles_clean.parquet")
    watch_events = pd.read_parquet(silver / "watch_events_clean.parquet")
    watch_events["event_timestamp"] = pd.to_datetime(watch_events["event_timestamp"])

    user_agg = (
        watch_events.groupby("user_id")
        .agg(
            total_watch_events=("event_id", "count"),
            unique_titles_watched=("title_id", "nunique"),
            total_watch_minutes=("watch_minutes", "sum"),
            avg_watch_minutes=("watch_minutes", "mean"),
            avg_percent_completed=("percent_completed", "mean"),
            completion_rate=("is_completed", "mean"),
            abandon_rate=("is_abandoned", "mean"),
            recommended_share=("was_recommended", "mean"),
            last_watch_timestamp=("event_timestamp", "max"),
        )
        .reset_index()
    )
    user_features = users.merge(user_agg, on="user_id", how="left")
    user_feature_cols = [
        "total_watch_events",
        "unique_titles_watched",
        "total_watch_minutes",
        "avg_watch_minutes",
        "avg_percent_completed",
        "completion_rate",
        "abandon_rate",
        "recommended_share",
    ]
    user_features[user_feature_cols] = user_features[user_feature_cols].fillna(0)
    user_features["is_cold_start_user"] = user_features["total_watch_events"].between(1, 2)
    user_features["is_power_user"] = user_features["total_watch_events"] > 30
    user_features["days_since_last_watch"] = (
        watch_events["event_timestamp"].max() - pd.to_datetime(user_features["last_watch_timestamp"])
    ).dt.days.fillna(999).astype(int)

    title_agg = (
        watch_events.groupby("title_id")
        .agg(
            total_watch_events=("event_id", "count"),
            unique_watchers=("user_id", "nunique"),
            total_watch_minutes=("watch_minutes", "sum"),
            avg_watch_minutes=("watch_minutes", "mean"),
            avg_percent_completed=("percent_completed", "mean"),
            completion_rate=("is_completed", "mean"),
            abandon_rate=("is_abandoned", "mean"),
            recommended_share=("was_recommended", "mean"),
        )
        .reset_index()
    )
    title_features = titles.merge(title_agg, on="title_id", how="left")
    title_feature_cols = [
        "total_watch_events",
        "unique_watchers",
        "total_watch_minutes",
        "avg_watch_minutes",
        "avg_percent_completed",
        "completion_rate",
        "abandon_rate",
        "recommended_share",
    ]
    title_features[title_feature_cols] = title_features[title_feature_cols].fillna(0)

    interactions = (
        watch_events.groupby(["user_id", "title_id"])
        .agg(
            interaction_count=("event_id", "count"),
            total_watch_minutes=("watch_minutes", "sum"),
            max_percent_completed=("percent_completed", "max"),
            avg_percent_completed=("percent_completed", "mean"),
            completed_count=("is_completed", "sum"),
            abandoned_count=("is_abandoned", "sum"),
            was_recommended_share=("was_recommended", "mean"),
            last_interaction_timestamp=("event_timestamp", "max"),
        )
        .reset_index()
    )
    interactions["label"] = (
        (interactions["max_percent_completed"] >= 0.8) | (interactions["completed_count"] > 0)
    ).astype(int)

    ranking_training_data = (
        interactions.merge(
            user_features[
                [
                    "user_id",
                    "country",
                    "age_group",
                    "preferred_language",
                    "subscription_plan",
                    "device_primary",
                    "is_kids_profile",
                    "user_segment",
                    "total_watch_events",
                    "unique_titles_watched",
                ]
            ],
            on="user_id",
            how="left",
        )
        .merge(
            title_features[
                [
                    "title_id",
                    "content_type",
                    "genre_primary",
                    "language",
                    "release_year",
                    "runtime_minutes",
                    "maturity_rating",
                    "global_popularity_score",
                    "unique_watchers",
                    "completion_rate",
                ]
            ],
            on="title_id",
            how="left",
            suffixes=("_user", "_title"),
        )
    )

    experiment_metrics = pd.DataFrame(
        [
            {"metric_name": "users", "metric_value": len(users)},
            {"metric_name": "titles", "metric_value": len(titles)},
            {"metric_name": "watch_events", "metric_value": len(watch_events)},
            {"metric_name": "interactions", "metric_value": len(interactions)},
            {"metric_name": "positive_label_rate", "metric_value": float(interactions["label"].mean())},
        ]
    )

    tables = {
        "user_features": user_features,
        "title_features": title_features,
        "user_title_interactions": interactions,
        "ranking_training_data": ranking_training_data,
        "experiment_metrics": experiment_metrics,
    }

    for table_name, table in tables.items():
        table.to_parquet(gold / f"{table_name}.parquet", index=False)

    return tables


def build_interaction_features():
    """Backward-compatible placeholder for older imports."""
    project_root = Path(__file__).resolve().parents[2]
    return build_gold_feature_tables(project_root / "data" / "silver", project_root / "data" / "gold")
