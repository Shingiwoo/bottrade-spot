from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace


def load_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_paper_rearm_rc1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_paper_rearm_rc1_generation_episode_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mod = load_module()


def iso(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(UTC)


def setup_paths(tmp_path: Path, watermark: str | None):
    ledger = tmp_path / "paper" / "scheduler_selection_v1.jsonl"
    mod.SCHEDULER_OBSERVABILITY_PATH = ledger
    bridge = tmp_path / "research" / mod.GENERATION_EPISODE_DIRNAME
    bridge.mkdir(parents=True, exist_ok=True)
    if watermark is not None:
        (bridge / mod.GENERATION_EPISODE_WATERMARK_FILENAME).write_text(watermark + "\n")
    checkpoints = tmp_path / mod.GENERATION_EPISODE_CHECKPOINT_RELATIVE
    checkpoints.mkdir(parents=True, exist_ok=True)
    return ledger, bridge, checkpoints


def checkpoint(path: Path, symbol: str, generation_id: str, trigger_at: str, observed_at: str):
    path.write_text(json.dumps({
        "model": "SPOT_V4_INCREMENTAL_GENERATION_STATE_V1",
        "schema_version": "1.1.0",
        "observed_at": observed_at,
        "latest_stage": {
            "symbol": symbol,
            "generation_id": generation_id,
            "trigger_at": trigger_at,
            "state": "V4_BLOCKED_CURRENT_GENERATION",
            "blockers": ["TRIGGER_CONFIRMATION_REQUIRED"],
        },
    }))


def observation(*, price: float, seen: str):
    return {
        "first_discovered_at": "2026-09-14T10:00:00+00:00",
        "checkpoint_at": "2026-09-14T10:00:00+00:00",
        "checkpoint_price": 1.0,
        "last_observed_at": seen,
        "last_price": price,
        "last_forward_return_pct": 10.0,
        "max_forward_return_pct": 20.0,
    }


def row(obs: dict, symbol: str = "TESTUSDT"):
    return {
        "symbol": symbol,
        "observation": obs,
        "scan_anchor_at": iso("2026-09-14T10:00:00Z"),
        "priority": (0, 20.0, iso("2026-09-14T10:00:00Z").timestamp(), iso(obs["last_observed_at"]).timestamp()),
    }


def latest(ledger: Path):
    return json.loads(ledger.read_text().strip().splitlines()[-1])


def test_missing_watermark_leaves_lineage_candidate_unchanged(tmp_path):
    ledger, _, checkpoints = setup_paths(tmp_path, None)
    checkpoint(checkpoints / "TESTUSDT.json", "TESTUSDT", "SG-1", "2026-09-17T12:03:00Z", "2026-09-17T12:03:30Z")
    mod._capture_scheduler_point_in_time(
        now=iso("2026-09-17T12:04:00Z"), active_hours=8, max_symbols=60,
        rows=[row(observation(price=2.0, seen="2026-09-17T12:03:30Z"))],
    )
    payload = latest(ledger)
    candidate = payload["candidates"][0]
    assert candidate["first_discovered_at"] == "2026-09-14T10:00:00+00:00"
    assert candidate["checkpoint_price"] == 1.0
    assert candidate.get("generation_episode_overlay") is not True
    assert payload["generation_episode_bridge"]["status"] == "DISABLED_NO_WATERMARK"


def test_pre_watermark_generation_is_reference_only(tmp_path):
    ledger, _, checkpoints = setup_paths(tmp_path, "2026-09-17T12:00:00Z")
    checkpoint(checkpoints / "TESTUSDT.json", "TESTUSDT", "SG-OLD", "2026-09-17T11:59:59Z", "2026-09-17T12:03:30Z")
    mod._capture_scheduler_point_in_time(
        now=iso("2026-09-17T12:04:00Z"), active_hours=8, max_symbols=60,
        rows=[row(observation(price=2.0, seen="2026-09-17T12:03:30Z"))],
    )
    payload = latest(ledger)
    assert payload["candidates"][0].get("generation_episode_overlay") is not True
    assert payload["generation_episode_bridge"]["pre_watermark_count"] == 1
    assert payload["generation_episode_bridge"]["overlay_count"] == 0


def test_fresh_generation_freezes_detection_identity_and_reuses_it(tmp_path):
    ledger, bridge, checkpoints = setup_paths(tmp_path, "2026-09-17T12:00:00Z")
    cp = checkpoints / "TESTUSDT.json"
    checkpoint(cp, "TESTUSDT", "SG-NEW", "2026-09-17T12:03:00Z", "2026-09-17T12:03:30Z")

    mod._capture_scheduler_point_in_time(
        now=iso("2026-09-17T12:04:00Z"), active_hours=8, max_symbols=60,
        rows=[row(observation(price=2.0, seen="2026-09-17T12:03:30Z"))],
    )
    first = latest(ledger)
    c1 = first["candidates"][0]
    assert c1["generation_episode_overlay"] is True
    assert c1["generation_episode_id"] == "SG-NEW"
    assert c1["generation_trigger_at"] == "2026-09-17T12:03:00+00:00"
    assert c1["first_discovered_at"] == "2026-09-17T12:04:00+00:00"
    assert c1["checkpoint_price"] == 2.0
    assert c1["lineage_first_discovered_at"] == "2026-09-14T10:00:00+00:00"
    assert c1["lineage_checkpoint_price"] == 1.0
    assert first["generation_episode_bridge"]["new_episode_count"] == 1
    assert first["generation_episode_bridge"]["historical_backfill"] is False
    assert first["generation_episode_bridge"]["entry_backdating"] is False

    checkpoint(cp, "TESTUSDT", "SG-NEW", "2026-09-17T12:03:00Z", "2026-09-17T12:04:50Z")
    mod._capture_scheduler_point_in_time(
        now=iso("2026-09-17T12:05:00Z"), active_hours=8, max_symbols=60,
        rows=[row(observation(price=2.2, seen="2026-09-17T12:04:50Z"))],
    )
    second = latest(ledger)
    c2 = second["candidates"][0]
    assert c2["first_discovered_at"] == c1["first_discovered_at"]
    assert c2["checkpoint_price"] == c1["checkpoint_price"]
    assert second["generation_episode_bridge"]["reused_episode_count"] == 1
    state = json.loads((bridge / mod.GENERATION_EPISODE_STATE_FILENAME).read_text())
    assert list(state["generations"]) == ["SG-NEW"]


def test_frozen_generation_reuses_after_freshness_windows_expire(tmp_path):
    ledger, bridge, checkpoints = setup_paths(tmp_path, "2026-09-17T12:00:00Z")
    cp = checkpoints / "TESTUSDT.json"
    checkpoint(cp, "TESTUSDT", "SG-NEW", "2026-09-17T12:03:00Z", "2026-09-17T12:03:30Z")
    mod._capture_scheduler_point_in_time(
        now=iso("2026-09-17T12:04:00Z"), active_hours=8, max_symbols=60,
        rows=[row(observation(price=2.0, seen="2026-09-17T12:03:30Z"))],
    )
    first = latest(ledger)["candidates"][0]

    # Much later, both trigger age and source-price age exceed the admission
    # windows. The already-frozen generation must retain the exact same
    # scheduler identity rather than falling back to the old lineage identity.
    checkpoint(cp, "TESTUSDT", "SG-NEW", "2026-09-17T12:03:00Z", "2026-09-17T13:03:30Z")
    mod._capture_scheduler_point_in_time(
        now=iso("2026-09-17T13:04:00Z"), active_hours=8, max_symbols=60,
        rows=[row(observation(price=3.0, seen="2026-09-17T12:10:00Z"))],
    )
    second = latest(ledger)
    c2 = second["candidates"][0]
    assert c2["generation_episode_overlay"] is True
    assert c2["generation_episode_id"] == "SG-NEW"
    assert c2["first_discovered_at"] == first["first_discovered_at"]
    assert c2["checkpoint_price"] == first["checkpoint_price"]
    assert second["generation_episode_bridge"]["reused_episode_count"] == 1
    assert second["generation_episode_bridge"]["stale_trigger_count"] == 0
    assert second["generation_episode_bridge"]["stale_source_price_count"] == 0
    state = json.loads((bridge / mod.GENERATION_EPISODE_STATE_FILENAME).read_text())
    assert list(state["generations"]) == ["SG-NEW"]


def test_new_generation_gets_new_identity_but_same_generation_never_rolls(tmp_path):
    ledger, bridge, checkpoints = setup_paths(tmp_path, "2026-09-17T12:00:00Z")
    cp = checkpoints / "TESTUSDT.json"
    checkpoint(cp, "TESTUSDT", "SG-1", "2026-09-17T12:03:00Z", "2026-09-17T12:03:30Z")
    mod._capture_scheduler_point_in_time(
        now=iso("2026-09-17T12:04:00Z"), active_hours=8, max_symbols=60,
        rows=[row(observation(price=2.0, seen="2026-09-17T12:03:30Z"))],
    )
    first = latest(ledger)["candidates"][0]

    checkpoint(cp, "TESTUSDT", "SG-2", "2026-09-17T12:06:00Z", "2026-09-17T12:06:30Z")
    mod._capture_scheduler_point_in_time(
        now=iso("2026-09-17T12:07:00Z"), active_hours=8, max_symbols=60,
        rows=[row(observation(price=2.3, seen="2026-09-17T12:06:30Z"))],
    )
    second = latest(ledger)["candidates"][0]
    assert second["generation_episode_id"] == "SG-2"
    assert (second["first_discovered_at"], second["checkpoint_price"]) != (first["first_discovered_at"], first["checkpoint_price"])
    state = json.loads((bridge / mod.GENERATION_EPISODE_STATE_FILENAME).read_text())
    assert set(state["generations"]) == {"SG-1", "SG-2"}


def test_trigger_older_than_early_entry_window_is_not_reissued(tmp_path):
    ledger, _, checkpoints = setup_paths(tmp_path, "2026-09-17T12:00:00Z")
    checkpoint(checkpoints / "TESTUSDT.json", "TESTUSDT", "SG-STALE", "2026-09-17T12:01:00Z", "2026-09-17T12:16:30Z")
    mod._capture_scheduler_point_in_time(
        now=iso("2026-09-17T12:17:00Z"), active_hours=8, max_symbols=60,
        rows=[row(observation(price=2.0, seen="2026-09-17T12:16:30Z"))],
    )
    payload = latest(ledger)
    assert payload["candidates"][0].get("generation_episode_overlay") is not True
    assert payload["generation_episode_bridge"]["stale_trigger_count"] == 1


def test_corrupt_bridge_state_fails_closed_to_lineage_identity(tmp_path):
    ledger, bridge, checkpoints = setup_paths(tmp_path, "2026-09-17T12:00:00Z")
    (bridge / mod.GENERATION_EPISODE_STATE_FILENAME).write_text("{not-json")
    checkpoint(checkpoints / "TESTUSDT.json", "TESTUSDT", "SG-NEW", "2026-09-17T12:03:00Z", "2026-09-17T12:03:30Z")
    mod._capture_scheduler_point_in_time(
        now=iso("2026-09-17T12:04:00Z"), active_hours=8, max_symbols=60,
        rows=[row(observation(price=2.0, seen="2026-09-17T12:03:30Z"))],
    )
    payload = latest(ledger)
    candidate = payload["candidates"][0]
    assert candidate.get("generation_episode_overlay") is not True
    assert candidate["first_discovered_at"] == "2026-09-14T10:00:00+00:00"
    assert payload["generation_episode_bridge"]["status"] == "ERROR_STATE_INVALID_FAIL_CLOSED"


def test_canonical_universe_rows_are_not_mutated_by_ledger_overlay(tmp_path):
    ledger, _, checkpoints = setup_paths(tmp_path, "2026-09-17T12:00:00Z")
    checkpoint(checkpoints / "TESTUSDT.json", "TESTUSDT", "SG-NEW", "2026-09-17T12:03:00Z", "2026-09-17T12:03:30Z")
    live = SimpleNamespace(
        ts=mod._generation_episode_ts,
        fnum=lambda value: float(value) if value is not None else None,
        discovery_anchor=lambda obs, cutover: mod._generation_episode_ts(obs["first_discovered_at"]),
    )
    build = mod.build_rc1_universe(live)
    source = observation(price=2.0, seen="2026-09-17T12:03:30Z")
    rows = build(
        {"TESTUSDT": source},
        cutover=iso("2026-09-01T00:00:00Z"),
        now=iso("2026-09-17T12:04:00Z"),
        active_hours=8,
        max_symbols=60,
    )
    assert rows[0]["observation"]["first_discovered_at"] == "2026-09-14T10:00:00+00:00"
    assert rows[0]["observation"]["checkpoint_price"] == 1.0
    ledger_candidate = latest(ledger)["candidates"][0]
    assert ledger_candidate["first_discovered_at"] == "2026-09-17T12:04:00+00:00"
    assert ledger_candidate["checkpoint_price"] == 2.0

def test_state_watermark_mismatch_disables_overlay(tmp_path):
    ledger, bridge, checkpoints = setup_paths(tmp_path, "2026-09-17T12:00:00Z")
    (bridge / mod.GENERATION_EPISODE_STATE_FILENAME).write_text(json.dumps({
        "model": mod.GENERATION_EPISODE_MODEL,
        "schema_version": mod.GENERATION_EPISODE_SCHEMA_VERSION,
        "forward_not_before": "2026-09-17T11:00:00+00:00",
        "generations": {},
    }))
    checkpoint(checkpoints / "TESTUSDT.json", "TESTUSDT", "SG-NEW", "2026-09-17T12:03:00Z", "2026-09-17T12:03:30Z")
    mod._capture_scheduler_point_in_time(
        now=iso("2026-09-17T12:04:00Z"), active_hours=8, max_symbols=60,
        rows=[row(observation(price=2.0, seen="2026-09-17T12:03:30Z"))],
    )
    payload = latest(ledger)
    assert payload["candidates"][0].get("generation_episode_overlay") is not True
    assert payload["generation_episode_bridge"]["status"] == "ERROR_STATE_WATERMARK_MISMATCH_FAIL_CLOSED"


def test_source_price_before_generation_trigger_is_rejected(tmp_path):
    ledger, _, checkpoints = setup_paths(tmp_path, "2026-09-17T12:00:00Z")
    checkpoint(checkpoints / "TESTUSDT.json", "TESTUSDT", "SG-NEW", "2026-09-17T12:03:00Z", "2026-09-17T12:03:30Z")
    mod._capture_scheduler_point_in_time(
        now=iso("2026-09-17T12:04:00Z"), active_hours=8, max_symbols=60,
        rows=[row(observation(price=2.0, seen="2026-09-17T12:02:59Z"))],
    )
    payload = latest(ledger)
    assert payload["candidates"][0].get("generation_episode_overlay") is not True
    assert payload["generation_episode_bridge"]["stale_source_price_count"] == 1



def test_scheduler_ledger_never_records_excluded_bstock_candidate(tmp_path):
    ledger, _, _ = setup_paths(tmp_path, "2026-09-17T12:00:00Z")
    live = SimpleNamespace(
        ts=mod._generation_episode_ts,
        fnum=lambda value: float(value) if value is not None else None,
        discovery_anchor=lambda obs, cutover: mod._generation_episode_ts(obs["first_discovered_at"]),
    )
    build = mod.build_rc1_universe(live)
    rows = build(
        {
            "RDDTBUSDT": observation(price=2.0, seen="2026-09-17T12:03:30Z"),
            "ONEUSDT": observation(price=1.0, seen="2026-09-17T12:03:30Z"),
        },
        cutover=iso("2026-09-01T00:00:00Z"),
        now=iso("2026-09-17T12:04:00Z"),
        active_hours=8,
        max_symbols=60,
    )
    assert [row["symbol"] for row in rows] == ["ONEUSDT"]
    payload = latest(ledger)
    assert [row["symbol"] for row in payload["candidates"]] == ["ONEUSDT"]
