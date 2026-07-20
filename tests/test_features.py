import pandas as pd

from features.interaction_features import build_gold_feature_tables


def test_build_gold_feature_tables_adds_activity_flags(tmp_path):
    silver_path = tmp_path / "silver"
    gold_path = tmp_path / "gold"
    silver_path.mkdir()

    users = pd.DataFrame(
        {
            "user_id": ["inactive", "cold", "regular", "power"],
            "signup_date": pd.to_datetime(["2024-01-01"] * 4),
            "country": ["US"] * 4,
            "age_group": ["25-34"] * 4,
            "preferred_language": ["en"] * 4,
            "subscription_plan": ["standard"] * 4,
            "device_primary": ["tv"] * 4,
            "is_kids_profile": [False] * 4,
            "user_segment": ["casual"] * 4,
        }
    )
    titles = pd.DataFrame(
        {
            "title_id": ["t1"],
            "content_type": ["movie"],
            "genre_primary": ["Drama"],
            "language": ["en"],
            "release_year": [2024],
            "runtime_minutes": [100],
            "maturity_rating": ["PG-13"],
            "global_popularity_score": [0.8],
        }
    )
    watch_events = pd.DataFrame(
        [
            {
                "event_id": f"{user_id}-{event_number}",
                "user_id": user_id,
                "title_id": "t1",
                "watch_minutes": 30,
                "percent_completed": 0.9,
                "is_completed": True,
                "is_abandoned": False,
                "was_recommended": True,
                "event_timestamp": pd.Timestamp("2024-02-01") + pd.Timedelta(days=event_number),
            }
            for user_id, event_count in {"cold": 2, "regular": 3, "power": 31}.items()
            for event_number in range(event_count)
        ]
    )

    users.to_parquet(silver_path / "users_clean.parquet", index=False)
    titles.to_parquet(silver_path / "titles_clean.parquet", index=False)
    watch_events.to_parquet(silver_path / "watch_events_clean.parquet", index=False)

    user_features = build_gold_feature_tables(silver_path, gold_path)["user_features"].set_index("user_id")

    assert not user_features.loc["inactive", "is_cold_start_user"]
    assert user_features.loc["cold", "is_cold_start_user"]
    assert not user_features.loc["regular", "is_cold_start_user"]
    assert user_features.loc["power", "is_power_user"]
