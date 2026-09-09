from scripts.spot_v4_opportunity_recall_dataset_v1 import build_dataset


def _build(*records):
    return build_dataset(("fixture", record) for record in records)


def _episode(dataset, symbol):
    return next(row for row in dataset["episodes"] if row["symbol"] == symbol)


def test_hard_miss_20pct_without_watch_or_ready():
    dataset = _build({
        "symbol": "QIUSDT",
        "episode_id": "qi-1",
        "first_discovered_at": "2026-09-06T06:05:00Z",
        "peak_move_pct": 39.2,
    })
    row = _episode(dataset, "QIUSDT")
    assert row["magnitude_bucket"] == "MOVE_30_50"
    assert row["lifecycle_bucket"] == "NEVER_WATCH"
    assert row["hard_miss_4pct"] is True
    assert row["hard_miss_20pct"] is True


def test_long_delayed_ignition_three_to_seven_days():
    dataset = _build({
        "symbol": "VETUSDT",
        "episode_id": "vet-aug13",
        "first_discovered_at": "2026-08-13T12:19:00Z",
        "first_valid_15m_structure_at": "2026-08-19T14:00:00Z",
        "first_watch_at": "2026-08-19T14:00:00Z",
        "first_armed_at": "2026-08-19T15:00:00Z",
        "peak_move_pct": 31.0,
    })
    row = _episode(dataset, "VETUSDT")
    assert row["ignition_bucket"] == "LONG_DELAYED_IGNITION"


def test_ready_before_first_4pct_is_early_and_recall_counts_it():
    dataset = _build({
        "symbol": "AAAUSDT",
        "detection_id": "d1",
        "first_discovered_at": "2026-09-01T00:00:00Z",
        "first_watch_at": "2026-09-01T00:20:00Z",
        "first_armed_at": "2026-09-01T00:30:00Z",
        "first_ready_at": "2026-09-01T00:45:00Z",
        "first_4pct_at": "2026-09-01T01:00:00Z",
        "peak_move_pct": 8.5,
    })
    row = _episode(dataset, "AAAUSDT")
    assert row["lifecycle_bucket"] == "READY_EARLY"
    metric = dataset["summary"]["threshold_recall"]["ge_4pct"]
    assert metric["entry_recall_known_time"] == 1.0


def test_same_symbol_distinct_episode_ids_remain_distinct():
    dataset = _build(
        {"symbol": "VETUSDT", "episode_id": "a", "peak_move_pct": 5},
        {"symbol": "VETUSDT", "episode_id": "b", "peak_move_pct": 22},
    )
    assert dataset["summary"]["episode_count"] == 2
    assert {row["episode_key"] for row in dataset["episodes"]} == {
        "VETUSDT:episode_id:a",
        "VETUSDT:episode_id:b",
    }


def test_duplicate_symbol_only_observations_collapse_and_are_provisional():
    dataset = _build(
        {
            "symbol": "FFUSDT",
            "first_discovered_at": "2026-09-06T04:05:00Z",
            "peak_move_pct": 10,
        },
        {
            "symbol": "FFUSDT",
            "first_discovered_at": "2026-09-06T04:05:00Z",
            "first_watch_at": "2026-09-06T22:19:00Z",
            "peak_move_pct": 27.65,
        },
    )
    assert dataset["summary"]["episode_count"] == 1
    row = _episode(dataset, "FFUSDT")
    assert row["identity_quality"] == "PROVISIONAL_SYMBOL_FALLBACK"
    assert row["source_rows_collapsed"] == 2
    assert row["peak_move_pct"] == 27.65


def test_ready_after_4_before_8_classifies_ready_after_4pct():
    dataset = _build({
        "symbol": "BBBUSD",
        "lineage_id": "L1",
        "first_discovered_at": "2026-09-01T00:00:00Z",
        "first_watch_at": "2026-09-01T00:10:00Z",
        "first_armed_at": "2026-09-01T00:20:00Z",
        "first_4pct_at": "2026-09-01T01:00:00Z",
        "first_ready_at": "2026-09-01T01:20:00Z",
        "first_8pct_at": "2026-09-01T02:00:00Z",
        "peak_move_pct": 9,
    })
    assert _episode(dataset, "BBBUSD")["lifecycle_bucket"] == "READY_AFTER_4PCT"


def test_move_consumed_uses_detection_to_stage_prices():
    dataset = _build({
        "symbol": "CCCUSDT",
        "episode_id": "c1",
        "first_detected_price": 100,
        "first_discovered_at": "2026-09-01T00:00:00Z",
        "first_watch_at": "2026-09-01T01:00:00Z",
        "price_at_watch": 110,
        "peak_move_pct": 15,
    })
    assert round(_episode(dataset, "CCCUSDT")["move_consumed_at_watch_pct"], 6) == 10.0


def test_generation_ids_do_not_split_stable_episode_identity():
    dataset = _build(
        {
            "symbol": "DDDUSDT",
            "episode_id": "stable",
            "generation_id": "g1",
            "peak_move_pct": 4.5,
        },
        {
            "symbol": "DDDUSDT",
            "episode_id": "stable",
            "generation_id": "g2",
            "peak_move_pct": 12.5,
        },
    )
    row = _episode(dataset, "DDDUSDT")
    assert dataset["summary"]["episode_count"] == 1
    assert row["generation_ids_observed"] == ["g1", "g2"]
    assert row["peak_move_pct"] == 12.5
