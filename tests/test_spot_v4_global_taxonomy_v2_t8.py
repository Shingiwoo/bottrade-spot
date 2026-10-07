from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
import hashlib
import json
from pathlib import Path

import pytest

from screener_v33.spot_v4.capital_rotation_v1 import DailySeries
from screener_v33.spot_v4.global_taxonomy_v2_t8 import (
    TAXONOMY_APPLICATION_MODE,
    audit_history_manifests,
    build_t8_replay_day,
    freeze_t6_primary_taxonomy,
    history_symbols_from_t1,
)


DAY_MS = 24 * 60 * 60 * 1000


def _series(start: datetime, days: int, start_close: float, step: float) -> DailySeries:
    rows = []
    for idx in range(days):
        open_at = start + timedelta(days=idx)
        open_ms = int(open_at.timestamp() * 1000)
        rows.append({
            "open_time_ms": open_ms,
            "close_time_ms": open_ms + DAY_MS - 1,
            "close": start_close + idx * step,
        })
    return DailySeries(rows)


def _taxonomy():
    primary = {
        "model": "TEST_PRIMARY",
        "schema_version": "1",
        "taxonomy_version": "GLOBAL_V2_TEST",
        "taxonomy_mode": "CANONICAL_PRIMARY_ONLY",
        "status": "T6_SOURCE_VALIDATED_PREVIEW",
        "source_document": "TEST",
        "source_policy": "PRIMARY_ONLY_BREADTH_SECONDARY_CONTEXT_ONLY",
        "exhaustive": False,
        "coverage_complete": True,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "membership_policy": "PRIMARY_ONLY",
        "secondary_membership_effect": "CONTEXT_ONLY_NO_BREADTH_DENOMINATOR",
        "excluded_symbols": ["CCCUSDT"],
        "active_anchor_only_symbols": [],
        "external_anchor_symbols": ["BTCUSDT"],
        "sectors": {
            "DEFI": {"label": "DeFi", "symbols": ["AAAUSDT"]},
            "PAYMENTS": {"label": "Payments", "symbols": ["BBBUSDT"]},
        },
    }
    raw = json.dumps(primary, sort_keys=True, separators=(",", ":")).encode()
    return {
        "model": "SPOT_V4_GLOBAL_TAXONOMY_V2_T6_BREADTH",
        "taxonomy_version": "GLOBAL_V2_TEST",
        "snapshot_at": "2026-10-05T23:59:59.999000Z",
        "taxonomy_exhaustive": False,
        "breadth_policy": "PRIMARY_ONLY",
        "secondary_membership_effect": "CONTEXT_ONLY",
        "audits": {
            "primary_double_count_count": 0,
            "excluded_overlap_primary": [],
            "active_anchor_overlap_primary": [],
            "external_anchor_overlap_primary": [],
            "secondary_used_in_breadth_denominator": False,
        },
        "secondary_context": {"STAKING": ["AAAUSDT", "BBBUSDT"]},
        "primary_breadth_taxonomy": primary,
        "primary_breadth_taxonomy_sha256": hashlib.sha256(raw).hexdigest(),
    }


def test_freeze_t6_is_primary_only_and_hash_locked():
    frozen = freeze_t6_primary_taxonomy(_taxonomy())
    assert frozen["taxonomy_version"] == "GLOBAL_V2_TEST"
    assert frozen["taxonomy_application_mode"] == TAXONOMY_APPLICATION_MODE
    assert frozen["taxonomy_point_in_time_claimed"] is False

    bad = _taxonomy()
    bad["primary_breadth_taxonomy"]["sectors"]["DEFI"]["symbols"].append("ZZZUSDT")
    with pytest.raises(ValueError, match="HASH_MISMATCH"):
        freeze_t6_primary_taxonomy(bad)


def test_replay_filters_prelisting_membership_and_does_not_use_secondary():
    start = datetime(2025, 9, 1, tzinfo=UTC)
    day = date(2026, 2, 1)
    late = datetime(2026, 3, 1, tzinfo=UTC)
    payload = build_t8_replay_day(
        day=day,
        series_by_symbol={
            "BTCUSDT": _series(start, 240, 1000, 1),
            "AAAUSDT": _series(start, 240, 10, 0.1),
            "BBBUSDT": _series(late, 30, 20, 0.1),
            "CCCUSDT": _series(start, 240, 5, 0.01),
        },
        t6=_taxonomy(),
    )
    audit = payload["membership_audit"]
    assert audit["active_market_symbols"] == 2
    assert audit["historical_primary_members"] == 1
    assert audit["historical_explicit_exclusions"] == 1
    assert audit["historical_unclassified_count"] == 0
    assert audit["primary_double_count_count"] == 0
    assert audit["secondary_used_in_breadth_denominator"] is False
    by_sector = {row["sector_id"]: row for row in payload["sector_metrics"]}
    assert by_sector["DEFI"]["configured_member_count"] == 1
    assert by_sector["PAYMENTS"]["configured_member_count"] == 0


def test_future_rows_do_not_change_frozen_sector_metrics():
    start = datetime(2025, 9, 1, tzinfo=UTC)
    base = _series(start, 220, 10, 0.1)
    btc = _series(start, 260, 1000, 1)
    day = date(2026, 2, 1)
    t6 = _taxonomy()
    t6["primary_breadth_taxonomy"]["excluded_symbols"] = []
    t6["primary_breadth_taxonomy"]["sectors"]["PAYMENTS"]["symbols"] = []
    raw = json.dumps(t6["primary_breadth_taxonomy"], sort_keys=True, separators=(",", ":")).encode()
    t6["primary_breadth_taxonomy_sha256"] = hashlib.sha256(raw).hexdigest()
    first = build_t8_replay_day(
        day=day,
        series_by_symbol={"BTCUSDT": btc, "AAAUSDT": base},
        t6=t6,
    )

    future_ms = int(datetime(2026, 4, 1, tzinfo=UTC).timestamp() * 1000)
    extended = DailySeries([
        *[
            {
                "open_time_ms": p.open_time_ms,
                "close_time_ms": p.close_time_ms,
                "close": p.close,
            }
            for p in base.points
        ],
        {
            "open_time_ms": future_ms,
            "close_time_ms": future_ms + DAY_MS - 1,
            "close": 999999.0,
        },
    ])
    second = build_t8_replay_day(
        day=day,
        series_by_symbol={"BTCUSDT": btc, "AAAUSDT": extended},
        t6=t6,
    )
    assert first["sector_metrics_sha256"] == second["sector_metrics_sha256"]
    assert first["historical_market_no_lookahead"] is True
    assert second["historical_market_no_lookahead"] is True
    assert first["future_outcome_read"] is False


def test_replay_is_deterministic_and_marks_retrospective_taxonomy_honestly():
    start = datetime(2025, 9, 1, tzinfo=UTC)
    t6 = _taxonomy()
    t6["primary_breadth_taxonomy"]["excluded_symbols"] = []
    t6["primary_breadth_taxonomy"]["sectors"]["PAYMENTS"]["symbols"] = []
    raw = json.dumps(t6["primary_breadth_taxonomy"], sort_keys=True, separators=(",", ":")).encode()
    t6["primary_breadth_taxonomy_sha256"] = hashlib.sha256(raw).hexdigest()

    kwargs = {
        "day": date(2026, 2, 1),
        "series_by_symbol": {
            "BTCUSDT": _series(start, 240, 1000, 1),
            "AAAUSDT": _series(start, 240, 10, 0.1),
        },
        "t6": t6,
    }
    first = build_t8_replay_day(**kwargs)
    second = build_t8_replay_day(**kwargs)
    assert first["sector_metrics_sha256"] == second["sector_metrics_sha256"]
    assert first["taxonomy_application_mode"] == TAXONOMY_APPLICATION_MODE
    assert first["taxonomy_point_in_time_claimed"] is False
    assert first["taxonomy_known_at_market_snapshot"] is False
    assert first["taxonomy_exhaustive"] is False
    assert first["decision_authority"] == "NONE"
    assert first["execution_effect"] == "NONE"


def _manifest(root: Path, symbol: str, interval: str, partitions: list[dict]):
    path = root / "market/binance/spot/capital_rotation_v1/manifests" / interval / f"{symbol}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "interval": interval,
        "history_mode": "CANONICAL_SELF_DOWNLOADED",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "partitions": partitions,
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _partition_file(root: Path, symbol: str, interval: str, name: str):
    path = root / "files" / interval / symbol / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x")
    return path


def test_manifest_audit_treats_prelisting_as_normal_and_detects_real_gap(tmp_path: Path):
    for interval, step in (("1d", DAY_MS), ("1h", 3600000)):
        p1 = _partition_file(tmp_path, "AAAUSDT", interval, f"AAA-{interval}-a.csv.gz")
        p2 = _partition_file(tmp_path, "AAAUSDT", interval, f"AAA-{interval}-b.csv.gz")
        _manifest(tmp_path, "AAAUSDT", interval, [
            {"first_open_time_ms": 100 * step, "last_open_time_ms": 102 * step, "rows": 3, "path": str(p1)},
            {"first_open_time_ms": 103 * step, "last_open_time_ms": 105 * step, "rows": 3, "path": str(p2)},
        ])
    good = audit_history_manifests(data_root=tmp_path, symbols=["AAAUSDT"])
    assert good["pass"] is True
    assert good["intervals"]["1d"]["pre_listing_is_gap"] is False
    assert good["intervals"]["1h"]["pre_listing_is_gap"] is False

    p3 = _partition_file(tmp_path, "AAAUSDT", "1d", "AAA-1d-gap.csv.gz")
    _manifest(tmp_path, "AAAUSDT", "1d", [
        {"first_open_time_ms": 100 * DAY_MS, "last_open_time_ms": 102 * DAY_MS, "rows": 3, "path": str(p3)},
        {"first_open_time_ms": 104 * DAY_MS, "last_open_time_ms": 105 * DAY_MS, "rows": 2, "path": str(p3)},
    ])
    bad = audit_history_manifests(data_root=tmp_path, symbols=["AAAUSDT"])
    assert bad["pass"] is False
    assert bad["intervals"]["1d"]["partition_gap_count"] == 1


def test_manifest_audit_fails_closed_on_missing_symbol(tmp_path: Path):
    out = audit_history_manifests(data_root=tmp_path, symbols=["MISSINGUSDT"])
    assert out["pass"] is False
    assert out["intervals"]["1d"]["missing_manifest_count"] == 1
    assert out["intervals"]["1h"]["missing_manifest_count"] == 1


def test_history_symbols_are_derived_from_frozen_t1_plus_btc_anchor():
    t1 = {
        "counts": {"active_universe": 2},
        "registry": [
            {"symbol": "AAAUSDT", "active_at_snapshot": True},
            {"symbol": "BBBUSDT", "active_at_snapshot": True},
            {"symbol": "OLDUSDT", "active_at_snapshot": False},
        ],
    }
    assert history_symbols_from_t1(t1) == ["AAAUSDT", "BBBUSDT", "BTCUSDT"]

    broken = {
        "counts": {"active_universe": 3},
        "registry": [
            {"symbol": "AAAUSDT", "active_at_snapshot": True},
            {"symbol": "BBBUSDT", "active_at_snapshot": True},
        ],
    }
    with pytest.raises(ValueError, match="T1_ACTIVE_UNIVERSE_MISMATCH"):
        history_symbols_from_t1(broken)
