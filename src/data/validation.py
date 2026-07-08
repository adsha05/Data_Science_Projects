from pathlib import Path
import pandas as pd
import numpy as np


REQUIRED_USER_COLUMNS = [
    "user_id",
    "signup_date",
    "country",
    "age_group",
    "preferred_language",
    "subscription_plan",
    "device_primary",
    "is_kids_profile",
    "user_segment",
]

REQUIRED_TITLE_COLUMNS = [
    "title_id",
    "title_name",
    "content_type",
    "genre_primary",
    "genre_secondary",
    "language",
    "release_year",
    "runtime_minutes",
    "maturity_rating",
    "global_popularity_score",
]

REQUIRED_WATCH_EVENT_COLUMNS = [
    "event_id",
    "user_id",
    "title_id",
    "event_timestamp",
    "session_id",
    "watch_minutes",
    "percent_completed",
    "event_type",
    "device_type",
    "source_surface",
    "rank_position",
    "was_recommended",
]

REQUIRED_SEARCH_EVENT_COLUMNS = [
    "search_id",
    "user_id",
    "search_timestamp",
    "query_text",
    "results_returned",
    "clicked_result",
]


def load_bronze_data(base_path: str = "data/bronze") -> dict:
    """
    Load raw bronze data generated in Phase 1.
    """
    base = Path(base_path)

    users = pd.read_parquet(base / "users" / "users.parquet")
    titles = pd.read_parquet(base / "titles" / "titles.parquet")
    watch_events = pd.read_parquet(base / "watch_events" / "watch_events.parquet")
    search_events = pd.read_parquet(base / "search_events" / "search_events.parquet")

    return {
        "users": users,
        "titles": titles,
        "watch_events": watch_events,
        "search_events": search_events,
    }


def _column_check(df: pd.DataFrame, required_columns: list, table_name: str) -> list:
    """
    Check if required columns exist.
    """
    results = []
    missing_cols = [col for col in required_columns if col not in df.columns]

    results.append({
        "table_name": table_name,
        "check_name": "required_columns_present",
        "status": "PASS" if len(missing_cols) == 0 else "FAIL",
        "issue_count": len(missing_cols),
        "details": ", ".join(missing_cols) if missing_cols else "All required columns present",
    })

    return results


def validate_users(users: pd.DataFrame) -> list:
    """
    Data quality checks for users table.
    """
    results = []
    results.extend(_column_check(users, REQUIRED_USER_COLUMNS, "users"))

    duplicate_users = users["user_id"].duplicated().sum()
    missing_user_ids = users["user_id"].isna().sum()
    missing_country = users["country"].isna().sum()
    invalid_kids_profile = (~users["is_kids_profile"].isin([0, 1])).sum()

    signup_dates = pd.to_datetime(users["signup_date"], errors="coerce")
    invalid_signup_dates = signup_dates.isna().sum()

    checks = [
        ("unique_user_id", duplicate_users == 0, duplicate_users, "Duplicate user_id values"),
        ("missing_user_id", missing_user_ids == 0, missing_user_ids, "Missing user_id values"),
        ("missing_country", missing_country == 0, missing_country, "Missing country values"),
        ("valid_signup_date", invalid_signup_dates == 0, invalid_signup_dates, "Invalid signup dates"),
        ("valid_kids_profile_flag", invalid_kids_profile == 0, invalid_kids_profile, "is_kids_profile must be 0 or 1"),
    ]

    for check_name, passed, issue_count, details in checks:
        results.append({
            "table_name": "users",
            "check_name": check_name,
            "status": "PASS" if passed else "FAIL",
            "issue_count": int(issue_count),
            "details": details,
        })

    return results


def validate_titles(titles: pd.DataFrame) -> list:
    """
    Data quality checks for titles table.
    """
    results = []
    results.extend(_column_check(titles, REQUIRED_TITLE_COLUMNS, "titles"))

    duplicate_titles = titles["title_id"].duplicated().sum()
    missing_title_ids = titles["title_id"].isna().sum()
    missing_genres = titles["genre_primary"].isna().sum()

    invalid_runtime = (titles["runtime_minutes"] <= 0).sum()
    invalid_release_year = ((titles["release_year"] < 1900) | (titles["release_year"] > 2030)).sum()
    invalid_popularity = ((titles["global_popularity_score"] < 0) | (titles["global_popularity_score"] > 1)).sum()

    checks = [
        ("unique_title_id", duplicate_titles == 0, duplicate_titles, "Duplicate title_id values"),
        ("missing_title_id", missing_title_ids == 0, missing_title_ids, "Missing title_id values"),
        ("missing_genre", missing_genres == 0, missing_genres, "Missing genre_primary values"),
        ("valid_runtime", invalid_runtime == 0, invalid_runtime, "runtime_minutes must be positive"),
        ("valid_release_year", invalid_release_year == 0, invalid_release_year, "release_year should be realistic"),
        ("valid_popularity_score", invalid_popularity == 0, invalid_popularity, "popularity score must be between 0 and 1"),
    ]

    for check_name, passed, issue_count, details in checks:
        results.append({
            "table_name": "titles",
            "check_name": check_name,
            "status": "PASS" if passed else "FAIL",
            "issue_count": int(issue_count),
            "details": details,
        })

    return results


def validate_watch_events(
    watch_events: pd.DataFrame,
    users: pd.DataFrame,
    titles: pd.DataFrame,
) -> list:
    """
    Data quality checks for watch events.
    """
    results = []
    results.extend(_column_check(watch_events, REQUIRED_WATCH_EVENT_COLUMNS, "watch_events"))

    valid_user_ids = set(users["user_id"])
    valid_title_ids = set(titles["title_id"])

    duplicate_events = watch_events["event_id"].duplicated().sum()
    missing_event_ids = watch_events["event_id"].isna().sum()

    invalid_user_refs = (~watch_events["user_id"].isin(valid_user_ids)).sum()
    invalid_title_refs = (~watch_events["title_id"].isin(valid_title_ids)).sum()

    invalid_watch_minutes = ((watch_events["watch_minutes"] <= 0) | (watch_events["watch_minutes"] > 300)).sum()
    invalid_completion = ((watch_events["percent_completed"] < 0) | (watch_events["percent_completed"] > 1)).sum()

    event_timestamps = pd.to_datetime(watch_events["event_timestamp"], errors="coerce")
    invalid_timestamps = event_timestamps.isna().sum()

    valid_event_types = {"complete", "partial", "abandon"}
    invalid_event_types = (~watch_events["event_type"].isin(valid_event_types)).sum()

    invalid_rank_position = (watch_events["rank_position"] <= 0).sum()
    invalid_recommended_flag = (~watch_events["was_recommended"].isin([0, 1])).sum()

    checks = [
        ("unique_event_id", duplicate_events == 0, duplicate_events, "Duplicate event_id values"),
        ("missing_event_id", missing_event_ids == 0, missing_event_ids, "Missing event_id values"),
        ("valid_user_foreign_key", invalid_user_refs == 0, invalid_user_refs, "watch_events.user_id must exist in users"),
        ("valid_title_foreign_key", invalid_title_refs == 0, invalid_title_refs, "watch_events.title_id must exist in titles"),
        ("valid_watch_minutes", invalid_watch_minutes == 0, invalid_watch_minutes, "watch_minutes must be between 0 and 300"),
        ("valid_percent_completed", invalid_completion == 0, invalid_completion, "percent_completed must be between 0 and 1"),
        ("valid_event_timestamp", invalid_timestamps == 0, invalid_timestamps, "event_timestamp must be valid"),
        ("valid_event_type", invalid_event_types == 0, invalid_event_types, "event_type must be complete, partial, or abandon"),
        ("valid_rank_position", invalid_rank_position == 0, invalid_rank_position, "rank_position must be positive"),
        ("valid_was_recommended_flag", invalid_recommended_flag == 0, invalid_recommended_flag, "was_recommended must be 0 or 1"),
    ]

    for check_name, passed, issue_count, details in checks:
        results.append({
            "table_name": "watch_events",
            "check_name": check_name,
            "status": "PASS" if passed else "FAIL",
            "issue_count": int(issue_count),
            "details": details,
        })

    return results


def validate_search_events(search_events: pd.DataFrame, users: pd.DataFrame) -> list:
    """
    Data quality checks for search events.
    """
    results = []
    results.extend(_column_check(search_events, REQUIRED_SEARCH_EVENT_COLUMNS, "search_events"))

    valid_user_ids = set(users["user_id"])

    duplicate_searches = search_events["search_id"].duplicated().sum()
    missing_search_ids = search_events["search_id"].isna().sum()
    invalid_user_refs = (~search_events["user_id"].isin(valid_user_ids)).sum()
    missing_query_text = search_events["query_text"].isna().sum()
    invalid_results_returned = (search_events["results_returned"] < 0).sum()
    invalid_clicked_flag = (~search_events["clicked_result"].isin([0, 1])).sum()

    search_timestamps = pd.to_datetime(search_events["search_timestamp"], errors="coerce")
    invalid_timestamps = search_timestamps.isna().sum()

    checks = [
        ("unique_search_id", duplicate_searches == 0, duplicate_searches, "Duplicate search_id values"),
        ("missing_search_id", missing_search_ids == 0, missing_search_ids, "Missing search_id values"),
        ("valid_user_foreign_key", invalid_user_refs == 0, invalid_user_refs, "search_events.user_id must exist in users"),
        ("missing_query_text", missing_query_text == 0, missing_query_text, "Missing query_text values"),
        ("valid_results_returned", invalid_results_returned == 0, invalid_results_returned, "results_returned must be non-negative"),
        ("valid_clicked_result_flag", invalid_clicked_flag == 0, invalid_clicked_flag, "clicked_result must be 0 or 1"),
        ("valid_search_timestamp", invalid_timestamps == 0, invalid_timestamps, "search_timestamp must be valid"),
    ]

    for check_name, passed, issue_count, details in checks:
        results.append({
            "table_name": "search_events",
            "check_name": check_name,
            "status": "PASS" if passed else "FAIL",
            "issue_count": int(issue_count),
            "details": details,
        })

    return results


def run_data_quality_checks(data: dict) -> pd.DataFrame:
    """
    Run all validation checks and return a report.
    """
    users = data["users"]
    titles = data["titles"]
    watch_events = data["watch_events"]
    search_events = data["search_events"]

    results = []
    results.extend(validate_users(users))
    results.extend(validate_titles(titles))
    results.extend(validate_watch_events(watch_events, users, titles))
    results.extend(validate_search_events(search_events, users))

    return pd.DataFrame(results)


def create_silver_tables(data: dict) -> dict:
    """
    Clean bronze data into silver tables.

    In real systems, cleaning rules should be carefully reviewed.
    For this mini project, we remove invalid records and standardize fields.
    """
    users = data["users"].copy()
    titles = data["titles"].copy()
    watch_events = data["watch_events"].copy()
    search_events = data["search_events"].copy()

    # Users cleaning
    users = users.drop_duplicates(subset=["user_id"])
    users["signup_date"] = pd.to_datetime(users["signup_date"], errors="coerce")
    users = users.dropna(subset=["user_id", "signup_date"])
    users["country"] = users["country"].fillna("Unknown")
    users["preferred_language"] = users["preferred_language"].fillna("Unknown")
    users["is_kids_profile"] = users["is_kids_profile"].astype(int)

    # Titles cleaning
    titles = titles.drop_duplicates(subset=["title_id"])
    titles = titles.dropna(subset=["title_id", "title_name", "genre_primary"])
    titles = titles[titles["runtime_minutes"] > 0]
    titles = titles[(titles["release_year"] >= 1900) & (titles["release_year"] <= 2030)]
    titles["global_popularity_score"] = titles["global_popularity_score"].clip(0, 1)

    # Watch events cleaning
    valid_user_ids = set(users["user_id"])
    valid_title_ids = set(titles["title_id"])

    watch_events = watch_events.drop_duplicates(subset=["event_id"])
    watch_events["event_timestamp"] = pd.to_datetime(watch_events["event_timestamp"], errors="coerce")

    watch_events = watch_events.dropna(subset=["event_id", "user_id", "title_id", "event_timestamp"])
    watch_events = watch_events[watch_events["user_id"].isin(valid_user_ids)]
    watch_events = watch_events[watch_events["title_id"].isin(valid_title_ids)]

    watch_events = watch_events[
        (watch_events["watch_minutes"] > 0) &
        (watch_events["watch_minutes"] <= 300)
    ]

    watch_events = watch_events[
        (watch_events["percent_completed"] >= 0) &
        (watch_events["percent_completed"] <= 1)
    ]

    watch_events = watch_events[watch_events["event_type"].isin(["complete", "partial", "abandon"])]
    watch_events = watch_events[watch_events["rank_position"] > 0]
    watch_events = watch_events[watch_events["was_recommended"].isin([0, 1])]

    # Add useful derived columns
    watch_events["event_date"] = watch_events["event_timestamp"].dt.date
    watch_events["event_month"] = watch_events["event_timestamp"].dt.to_period("M").astype(str)
    watch_events["is_completed"] = (watch_events["event_type"] == "complete").astype(int)
    watch_events["is_abandoned"] = (watch_events["event_type"] == "abandon").astype(int)

    # Search events cleaning
    search_events = search_events.drop_duplicates(subset=["search_id"])
    search_events["search_timestamp"] = pd.to_datetime(search_events["search_timestamp"], errors="coerce")
    search_events = search_events.dropna(subset=["search_id", "user_id", "search_timestamp", "query_text"])
    search_events = search_events[search_events["user_id"].isin(valid_user_ids)]
    search_events = search_events[search_events["results_returned"] >= 0]
    search_events = search_events[search_events["clicked_result"].isin([0, 1])]
    search_events["search_date"] = search_events["search_timestamp"].dt.date

    return {
        "users_clean": users,
        "titles_clean": titles,
        "watch_events_clean": watch_events,
        "search_events_clean": search_events,
    }


def save_silver_tables(
    silver_tables: dict,
    output_path: str = "data/silver",
) -> dict:
    """
    Save cleaned silver tables as Parquet.
    """
    output = Path(output_path)
    output.mkdir(parents=True, exist_ok=True)

    saved_paths = {}

    for table_name, df in silver_tables.items():
        file_path = output / f"{table_name}.parquet"
        df.to_parquet(file_path, index=False)
        saved_paths[table_name] = str(file_path)

    return saved_paths
