# Codebase Architecture

This document maps the current architecture of the Netflix recommender experimentation platform.

## System Overview

```mermaid
flowchart LR
    subgraph Configs["configs/"]
        DataConfig["data_config.yaml"]
        ModelConfig["model_config.yaml"]
        ExperimentConfig["experiment_config.yaml"]
    end

    subgraph Flows["Metaflow Pipelines: flows/"]
        DataGenFlow["01_data_generation_flow.py"]
        ValidationFlow["02_data_validation_flow.py"]
        FeatureFlow["03_feature_engineering_flow.py"]
        BaselineFlow["04_baseline_recommender_flow.py"]
        MatrixFlow["05_matrix_factorization_flow.py"]
        RankerFlow["06_ranking_model_flow.py"]
        ExperimentFlow["07_experimentation_flow.py"]
        MonitoringFlow["08_monitoring_flow.py"]
    end

    subgraph Source["src/"]
        DataSrc["data/"]
        FeatureSrc["features/"]
        ModelSrc["models/"]
        EvalSrc["evaluation/"]
        ExperimentSrc["experimentation/"]
        MonitorSrc["monitoring/"]
    end

    subgraph DataLake["data/"]
        Bronze["bronze/: raw synthetic events"]
        Silver["silver/: cleaned tables"]
        Gold["gold/: model-ready features and metrics"]
        DuckDB["warehouse/netflix_recsys.duckdb"]
    end

    subgraph Reporting["reports/"]
        QualityReport["data_quality_report.csv"]
        EDAReports["EDA and business query CSVs"]
        ModelReports["model_evaluation_report.csv"]
        ExperimentReports["ab_test_report.csv"]
        MonitoringReports["monitoring_report.csv"]
    end

    subgraph Interfaces["User Interfaces"]
        Streamlit["app/: Streamlit dashboard"]
        Scripts["scripts/run_business_queries.py"]
        Notebooks["notebooks/"]
    end

    Configs --> Flows
    DataSrc --> DataGenFlow
    DataGenFlow --> Bronze
    Bronze --> ValidationFlow
    ValidationFlow --> Silver
    ValidationFlow --> DuckDB
    ValidationFlow --> QualityReport
    DuckDB --> Scripts
    Scripts --> EDAReports
    Silver --> FeatureFlow
    FeatureFlow --> Gold
    Gold --> BaselineFlow
    Gold --> MatrixFlow
    Gold --> RankerFlow
    ModelSrc --> BaselineFlow
    ModelSrc --> MatrixFlow
    ModelSrc --> RankerFlow
    EvalSrc --> ModelReports
    ExperimentSrc --> ExperimentFlow
    ExperimentFlow --> ExperimentReports
    MonitorSrc --> MonitoringFlow
    MonitoringFlow --> MonitoringReports
    DuckDB --> Streamlit
    Reports["reports/"] --> Streamlit
    DataLake --> Notebooks
```

## Executed Data Pipeline

```mermaid
flowchart TD
    Start["Start"]
    GenerateUsers["Generate users"]
    GenerateTitles["Generate titles"]
    GenerateWatch["Generate watch_events"]
    GenerateSearch["Generate search_events"]
    GenerateImpressions["Generate impression_events"]
    GenerateRatings["Generate ratings"]
    SaveBronze["Save bronze Parquet files"]
    LoadBronze["Load bronze users/titles/watch_events"]
    Validate["Run data quality checks"]
    SaveReport["Save reports/data_quality_report.csv"]
    CreateSilver["Create silver cleaned tables"]
    CreateDuckDB["Create DuckDB warehouse"]
    RunEDA["Run EDA queries"]
    SaveEDA["Save EDA CSV outputs"]
    End["End"]

    Start --> GenerateUsers --> GenerateTitles --> GenerateWatch --> GenerateSearch
    GenerateSearch --> GenerateImpressions --> GenerateRatings --> SaveBronze
    SaveBronze --> LoadBronze --> Validate --> SaveReport --> CreateSilver
    CreateSilver --> CreateDuckDB --> RunEDA --> SaveEDA --> End
```

## Data Layer Map

```mermaid
flowchart LR
    subgraph Bronze["Bronze: data/bronze/"]
        BUsers["users/users.parquet"]
        BTitles["titles/titles.parquet"]
        BWatch["watch_events/watch_events.parquet"]
        BSearch["search_events/search_events.parquet"]
        BImpressions["impression_events/impression_events.parquet"]
        BRatings["ratings/ratings.parquet"]
    end

    subgraph Silver["Silver: data/silver/"]
        SUsers["users_clean.parquet"]
        STitles["titles_clean.parquet"]
        SWatch["watch_events_clean.parquet"]
        SSearch["search_events_clean.parquet"]
        SImpressions["impressions_clean.parquet"]
    end

    subgraph Warehouse["Warehouse"]
        DB["netflix_recsys.duckdb"]
        UsersTable["users table"]
        TitlesTable["titles table"]
        WatchTable["watch_events table"]
        UserView["user_watch_summary view"]
        TitleView["title_watch_summary view"]
    end

    BUsers --> SUsers --> UsersTable
    BTitles --> STitles --> TitlesTable
    BWatch --> SWatch --> WatchTable
    BSearch --> SSearch
    BImpressions --> SImpressions
    UsersTable --> UserView
    TitlesTable --> TitleView
    WatchTable --> UserView
    WatchTable --> TitleView
    UsersTable --> DB
    TitlesTable --> DB
    WatchTable --> DB
    UserView --> DB
    TitleView --> DB
```

## Module Dependency Map

```mermaid
flowchart TD
    GenFlow["flows/01_data_generation_flow.py"]
    ValFlow["flows/02_data_validation_flow.py"]
    BusinessQueries["scripts/run_business_queries.py"]

    SyntheticData["src/data/generate_synthetic_data.py"]
    Validation["src/data/validation.py"]
    Warehouse["src/data/warehouse.py"]

    Features["src/features/*"]
    Models["src/models/*"]
    Evaluation["src/evaluation/*"]
    Experimentation["src/experimentation/*"]
    Monitoring["src/monitoring/*"]

    GenFlow --> SyntheticData
    SyntheticData --> BronzeData["data/bronze/*"]

    ValFlow --> Validation
    ValFlow --> Warehouse
    Validation --> BronzeData
    Validation --> SilverData["data/silver/*"]
    Warehouse --> SilverData
    Warehouse --> DuckDB["data/warehouse/netflix_recsys.duckdb"]

    BusinessQueries --> DuckDB
    BusinessQueries --> Reports["reports/question_*.csv"]

    Features --> GoldData["data/gold/*"]
    Models --> ModelArtifacts["models/*.pkl"]
    Evaluation --> ModelReports["reports/model_evaluation_report.csv"]
    Experimentation --> ABReports["reports/ab_test_report.csv"]
    Monitoring --> MonitoringReports["reports/monitoring_report.csv"]
```

## Current Operational Commands

```bash
# Generate bronze data
.venv/bin/python flows/01_data_generation_flow.py run

# Validate bronze, create silver tables, create DuckDB warehouse, run EDA
.venv/bin/python flows/02_data_validation_flow.py run

# Run business SQL queries from the project root
.venv/bin/python -m scripts.run_business_queries

# Run business SQL queries from scripts/
../.venv/bin/python -m run_business_queries
```

