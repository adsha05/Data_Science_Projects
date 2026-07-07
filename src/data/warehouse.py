from pathlib import Path
import duckdb
import pandas as pd


def create_duckdb_warehouse(
    silver_path: str = "data/silver",
    db_path: str = "data/warehouse/netflix_recsys.duckdb",
) -> str:
    """
    Create a local DuckDB warehouse from silver Parquet files.
    """
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    if db_file.exists() and db_file.stat().st_size == 0:
        db_file.unlink()

    users_path = f"{silver_path}/users_clean.parquet"
    titles_path = f"{silver_path}/titles_clean.parquet"
    watch_events_path = f"{silver_path}/watch_events_clean.parquet"

    try:
        con = duckdb.connect(db_path)
    except duckdb.IOException as exc:
        if "not a valid DuckDB database file" not in str(exc):
            raise
        db_file.unlink()
        con = duckdb.connect(db_path)

    con.execute("DROP TABLE IF EXISTS users")
    con.execute("DROP TABLE IF EXISTS titles")
    con.execute("DROP TABLE IF EXISTS watch_events")

    con.execute(f"""
        CREATE TABLE users AS
        SELECT *
        FROM read_parquet('{users_path}')
    """)

    con.execute(f"""
        CREATE TABLE titles AS
        SELECT *
        FROM read_parquet('{titles_path}')
    """)

    con.execute(f"""
        CREATE TABLE watch_events AS
        SELECT *
        FROM read_parquet('{watch_events_path}')
    """)

    # Helpful analytics views
    con.execute("DROP VIEW IF EXISTS user_watch_summary")
    con.execute("""
        CREATE VIEW user_watch_summary AS
        SELECT
            user_id,
            COUNT(*) AS num_watch_events,
            COUNT(DISTINCT title_id) AS unique_titles_watched,
            SUM(watch_minutes) AS total_watch_minutes,
            AVG(percent_completed) AS avg_percent_completed,
            SUM(is_completed) AS completed_events,
            SUM(is_abandoned) AS abandoned_events,
            MAX(event_timestamp) AS last_watch_timestamp
        FROM watch_events
        GROUP BY user_id
    """)

    con.execute("DROP VIEW IF EXISTS title_watch_summary")
    con.execute("""
        CREATE VIEW title_watch_summary AS
        SELECT
            title_id,
            COUNT(*) AS num_watch_events,
            COUNT(DISTINCT user_id) AS unique_watchers,
            SUM(watch_minutes) AS total_watch_minutes,
            AVG(percent_completed) AS avg_percent_completed,
            SUM(is_completed) AS completed_events,
            SUM(is_abandoned) AS abandoned_events
        FROM watch_events
        GROUP BY title_id
    """)

    con.close()

    return db_path


def run_eda_queries(
    db_path: str = "data/warehouse/netflix_recsys.duckdb",
) -> pd.DataFrame:
    """
    Run business-focused EDA queries and return summary table.
    """
    con = duckdb.connect(db_path)

    query_results = []

    queries = {
        "total_users": """
            SELECT COUNT(*) AS metric_value
            FROM users
        """,

        "total_titles": """
            SELECT COUNT(*) AS metric_value
            FROM titles
        """,

        "total_watch_events": """
            SELECT COUNT(*) AS metric_value
            FROM watch_events
        """,

        "active_users": """
            SELECT COUNT(DISTINCT user_id) AS metric_value
            FROM watch_events
        """,

        "total_watch_minutes": """
            SELECT ROUND(SUM(watch_minutes), 2) AS metric_value
            FROM watch_events
        """,

        "recommended_event_share_pct": """
            SELECT ROUND(100.0 * AVG(was_recommended), 2) AS metric_value
            FROM watch_events
        """,

        "completion_rate_pct": """
            SELECT ROUND(100.0 * AVG(is_completed), 2) AS metric_value
            FROM watch_events
        """,

        "abandon_rate_pct": """
            SELECT ROUND(100.0 * AVG(is_abandoned), 2) AS metric_value
            FROM watch_events
        """,

        "avg_watch_minutes_per_event": """
            SELECT ROUND(AVG(watch_minutes), 2) AS metric_value
            FROM watch_events
        """,

        "avg_percent_completed": """
            SELECT ROUND(AVG(percent_completed), 3) AS metric_value
            FROM watch_events
        """,
    }

    for metric_name, query in queries.items():
        value = con.execute(query).fetchone()[0]
        query_results.append({
            "metric_name": metric_name,
            "metric_value": value,
        })

    con.close()

    return pd.DataFrame(query_results)


def get_genre_watch_time(
    db_path: str = "data/warehouse/netflix_recsys.duckdb",
) -> pd.DataFrame:
    """
    Which genres drive the most watch time?
    """
    con = duckdb.connect(db_path)

    df = con.execute("""
        SELECT
            t.genre_primary,
            COUNT(*) AS watch_events,
            COUNT(DISTINCT w.user_id) AS unique_users,
            ROUND(SUM(w.watch_minutes), 2) AS total_watch_minutes,
            ROUND(AVG(w.percent_completed), 3) AS avg_completion
        FROM watch_events w
        JOIN titles t
            ON w.title_id = t.title_id
        GROUP BY t.genre_primary
        ORDER BY total_watch_minutes DESC
    """).fetchdf()

    con.close()
    return df


def get_cold_start_users(
    db_path: str = "data/warehouse/netflix_recsys.duckdb",
    max_events: int = 2,
) -> pd.DataFrame:
    """
    Cold-start users have very little watch history.
    """
    con = duckdb.connect(db_path)

    df = con.execute(f"""
        SELECT
            u.user_id,
            u.country,
            u.preferred_language,
            u.user_segment,
            COALESCE(s.num_watch_events, 0) AS num_watch_events,
            COALESCE(s.total_watch_minutes, 0) AS total_watch_minutes
        FROM users u
        LEFT JOIN user_watch_summary s
            ON u.user_id = s.user_id
        WHERE COALESCE(s.num_watch_events, 0) <= {max_events}
        ORDER BY num_watch_events ASC, total_watch_minutes ASC
    """).fetchdf()

    con.close()
    return df


def get_long_tail_titles(
    db_path: str = "data/warehouse/netflix_recsys.duckdb",
    max_watchers: int = 5,
) -> pd.DataFrame:
    """
    Long-tail titles have few unique watchers.
    """
    con = duckdb.connect(db_path)

    df = con.execute(f"""
        SELECT
            t.title_id,
            t.title_name,
            t.genre_primary,
            t.language,
            COALESCE(s.unique_watchers, 0) AS unique_watchers,
            COALESCE(s.total_watch_minutes, 0) AS total_watch_minutes,
            t.global_popularity_score
        FROM titles t
        LEFT JOIN title_watch_summary s
            ON t.title_id = s.title_id
        WHERE COALESCE(s.unique_watchers, 0) <= {max_watchers}
        ORDER BY unique_watchers ASC, global_popularity_score ASC
    """).fetchdf()

    con.close()
    return df


def save_eda_outputs(
    db_path: str = "data/warehouse/netflix_recsys.duckdb",
    reports_path: str = "reports",
) -> dict:
    """
    Save EDA outputs to reports folder.
    """
    output = Path(reports_path)
    output.mkdir(parents=True, exist_ok=True)

    eda_summary = run_eda_queries(db_path)
    genre_watch_time = get_genre_watch_time(db_path)
    cold_start_users = get_cold_start_users(db_path)
    long_tail_titles = get_long_tail_titles(db_path)

    paths = {
        "eda_summary": output / "eda_summary.csv",
        "genre_watch_time": output / "genre_watch_time.csv",
        "cold_start_users": output / "cold_start_users.csv",
        "long_tail_titles": output / "long_tail_titles.csv",
    }

    eda_summary.to_csv(paths["eda_summary"], index=False)
    genre_watch_time.to_csv(paths["genre_watch_time"], index=False)
    cold_start_users.to_csv(paths["cold_start_users"], index=False)
    long_tail_titles.to_csv(paths["long_tail_titles"], index=False)

    return {name: str(path) for name, path in paths.items()}
