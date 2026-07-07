from pathlib import Path
import sys

from metaflow import FlowSpec, step

# Allows the flow to import from src/
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.data.validation import (
    load_bronze_data,
    run_data_quality_checks,
    create_silver_tables,
    save_silver_tables,
)

from src.data.warehouse import (
    create_duckdb_warehouse,
    save_eda_outputs,
    run_eda_queries,
    get_genre_watch_time,
    get_cold_start_users,
    get_long_tail_titles,
)


class NetflixDataValidationFlow(FlowSpec):

    @step
    def start(self):
        """
        Start Phase 2 data validation and warehouse creation.
        """
        self.bronze_path = "data/bronze"
        self.silver_path = "data/silver"
        self.reports_path = "reports"
        self.db_path = "data/warehouse/netflix_recsys.duckdb"

        self.next(self.load_bronze)

    @step
    def load_bronze(self):
        """
        Load bronze data from Phase 1.
        """
        self.data = load_bronze_data(self.bronze_path)

        self.raw_row_counts = {
            table_name: len(df)
            for table_name, df in self.data.items()
        }

        print("Raw row counts:")
        print(self.raw_row_counts)

        self.next(self.validate_data)

    @step
    def validate_data(self):
        """
        Run data quality checks.
        """
        self.quality_report = run_data_quality_checks(self.data)

        Path(self.reports_path).mkdir(parents=True, exist_ok=True)
        self.quality_report_path = f"{self.reports_path}/data_quality_report.csv"
        self.quality_report.to_csv(self.quality_report_path, index=False)

        failed_checks = self.quality_report[self.quality_report["status"] == "FAIL"]

        print("Data quality checks complete.")
        print(f"Total checks: {len(self.quality_report)}")
        print(f"Failed checks: {len(failed_checks)}")

        self.next(self.create_silver)

    @step
    def create_silver(self):
        """
        Create cleaned silver tables.
        """
        self.silver_tables = create_silver_tables(self.data)
        self.silver_paths = save_silver_tables(self.silver_tables, self.silver_path)

        self.silver_row_counts = {
            table_name: len(df)
            for table_name, df in self.silver_tables.items()
        }

        print("Silver row counts:")
        print(self.silver_row_counts)

        self.next(self.create_warehouse)

    @step
    def create_warehouse(self):
        """
        Create DuckDB warehouse from silver tables.
        """
        self.created_db_path = create_duckdb_warehouse(
            silver_path=self.silver_path,
            db_path=self.db_path,
        )

        print(f"DuckDB warehouse created at: {self.created_db_path}")

        self.next(self.run_eda)

    @step
    def run_eda(self):
        """
        Run SQL-based EDA queries.
        """
        self.eda_summary = run_eda_queries(self.db_path)
        self.genre_watch_time = get_genre_watch_time(self.db_path)
        self.cold_start_users = get_cold_start_users(self.db_path)
        self.long_tail_titles = get_long_tail_titles(self.db_path)

        self.eda_output_paths = save_eda_outputs(
            db_path=self.db_path,
            reports_path=self.reports_path,
        )

        print("EDA Summary:")
        print(self.eda_summary)

        print("Top genres by watch time:")
        print(self.genre_watch_time.head(10))

        print("Cold-start users sample:")
        print(self.cold_start_users.head(10))

        print("Long-tail titles sample:")
        print(self.long_tail_titles.head(10))

        self.next(self.end)

    @step
    def end(self):
        """
        End Phase 2.
        """
        print("Phase 2 complete: validation, silver tables, DuckDB warehouse, and EDA outputs created.")
        print("Quality report:", self.quality_report_path)
        print("Silver paths:", self.silver_paths)
        print("DuckDB path:", self.created_db_path)
        print("EDA outputs:", self.eda_output_paths)


if __name__ == "__main__":
    NetflixDataValidationFlow()