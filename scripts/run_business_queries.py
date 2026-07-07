import duckdb
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "warehouse" / "netflix_recsys.duckdb"
REPORTS_PATH = PROJECT_ROOT / "reports"
REPORTS_PATH.mkdir(parents=True, exist_ok=True)


def run_query(con, query_name, query):
    print("\n" + "=" * 80)
    print(query_name)
    print("=" * 80)

    df = con.execute(query).fetchdf()
    print(df)

    output_path = REPORTS_PATH / f"{query_name.lower().replace(' ', '_')}.csv"
    df.to_csv(output_path, index=False)

    print(f"\nSaved to: {output_path}")
    return df


def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"DuckDB warehouse not found at {DB_PATH}. "
            "Run flows/02_data_validation_flow.py first."
        )

    con = duckdb.connect(DB_PATH, read_only=True)

    queries = {
        "Question 1 Active Users": """
            SELECT
                COUNT(DISTINCT user_id) AS active_users
            FROM watch_events;
        """,

        "Question 2 Genre Watch Time": """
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
            ORDER BY total_watch_minutes DESC;
        """,

        "Question 3 Cold Start Users": """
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
            WHERE COALESCE(s.num_watch_events, 0) <= 2
            ORDER BY num_watch_events ASC;
        """,

        "Question 4 Long Tail Titles": """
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
            WHERE COALESCE(s.unique_watchers, 0) <= 5
            ORDER BY unique_watchers ASC, global_popularity_score ASC;
        """,

        "Question 5 Recommendation Behavior Share": """
            SELECT
                was_recommended,
                COUNT(*) AS events,
                ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS event_share_pct,
                ROUND(SUM(watch_minutes), 2) AS total_watch_minutes,
                ROUND(AVG(percent_completed), 3) AS avg_completion
            FROM watch_events
            GROUP BY was_recommended
            ORDER BY was_recommended DESC;
        """,

        "Question 6 Completion Vs Abandonment": """
            SELECT
                event_type,
                COUNT(*) AS events,
                ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS event_share_pct,
                ROUND(AVG(watch_minutes), 2) AS avg_watch_minutes,
                ROUND(AVG(percent_completed), 3) AS avg_percent_completed
            FROM watch_events
            GROUP BY event_type
            ORDER BY events DESC;
        """,
    }

    for query_name, query in queries.items():
        run_query(con, query_name, query)

    con.close()


if __name__ == "__main__":
    main()
