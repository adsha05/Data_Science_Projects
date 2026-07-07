from data.generate_synthetic_data import SyntheticDataConfig, generate_bronze_data


def test_generate_bronze_data_shapes():
    config = SyntheticDataConfig(
        n_users=3,
        n_titles=4,
        n_watch_events=5,
        n_search_events=6,
        n_impression_events=7,
        n_ratings=8,
    )

    datasets = generate_bronze_data(config)

    assert set(datasets) == {
        "users",
        "titles",
        "watch_events",
        "search_events",
        "impression_events",
        "ratings",
    }
    assert len(datasets["users"]) == 3
    assert len(datasets["titles"]) == 4
    assert len(datasets["watch_events"]) == 5
    assert len(datasets["search_events"]) == 6
    assert len(datasets["impression_events"]) == 7
    assert len(datasets["ratings"]) == 8
