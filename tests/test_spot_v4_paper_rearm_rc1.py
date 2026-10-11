from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
from types import SimpleNamespace


def load_script():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_paper_rearm_rc1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_paper_rearm_rc1_tested", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_ts(value):
    if isinstance(value, datetime):
        return value
    if value is None:
        return None
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def fake_live():
    def feed(**kwargs):
        return {
            "model": "OLD",
            "symbol": kwargs["symbol"],
            "generation_id": kwargs["generation_id"],
            "ready_at": kwargs["accepted_at"],
            "trigger_at": kwargs["accepted_at"],
            "status": "V4_SHADOW_READY",
            "canonical_ready": False,
            "control_v3335_first_discovered_at": "old",
            "control_v3335_first_ready_at": "old",
        }

    def atomic_json(path, payload):
        fake_live.written = (path, payload)

    def fnum(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def discovery_anchor(observation, cutover):
        discovered = parse_ts(observation.get("first_discovered_at"))
        return cutover if discovered is None or discovered < cutover else discovered

    def merge_stage_events(previous, current, *, observed_at):
        latest = dict(previous or {})
        for row in current or []:
            symbol = str(row.get("symbol") or "")
            if symbol:
                latest[symbol] = dict(row)
        return latest, []

    return SimpleNamespace(
        MODEL="OLD",
        EXECUTION_EFFECT="NONE",
        DISCOVERY_SOURCE_POLICY="OLD",
        _generation_feed_record=feed,
        _format_alert=lambda event: "old",
        atomic_json=atomic_json,
        ts=parse_ts,
        fnum=fnum,
        discovery_anchor=discovery_anchor,
        merge_stage_events=merge_stage_events,
    )


def test_patch_makes_v4_paper_ready_canonical_without_live_order():
    mod = load_script()
    live = fake_live()
    mod.patch_live_module(live)
    row = live._generation_feed_record(
        symbol="TUTUSDT",
        generation_id="GEN-2",
        plan_snapshot_id="PLAN-2",
        accepted_at="2026-08-13T04:00:00+00:00",
        evaluated={},
        decision={},
        observation={"first_discovered_at": "2026-08-13T03:00:00+00:00"},
    )
    assert row["status"] == "READY_SIGNAL"
    assert row["event_type"] == "READY_SIGNAL"
    assert row["canonical_ready"] is True
    assert row["paper_execution_eligible"] is True
    assert row["live_execution_eligible"] is False
    assert row["v4_paper_owner"] is True
    assert row["v3335_runtime_dependency"] is False
    assert row["strategy_version"] == "4.0.0-rc1-paper"
    assert row["universe_policy"] == "ALL_RECENT_V4_DISCOVERED_LEGACY_WATCH_NOT_REQUIRED"
    assert row["signal_id"].startswith("V4R1-")
    assert not any(key.startswith("control_v3335_") for key in row)
    assert row["v4_first_discovered_at"] == "2026-08-13T03:00:00+00:00"


def test_patch_relabels_telegram_as_active_v4_paper_owner():
    mod = load_script()
    live = fake_live()
    mod.patch_live_module(live)
    text = live._format_alert({
        "state": "V4_SHADOW_READY",
        "symbol": "TUTUSDT",
        "generation_id": "GEN-2",
        "entry_reference": 0.1,
        "invalid_below": 0.09,
        "tp1": 0.105,
        "blockers": [],
    })
    assert "V4 RC1 PAPER READY" in text
    assert "paper signal owner aktif" in text
    assert "live order tetap diblokir" in text
    assert "v3.3.35 tetap production" not in text


def test_rc1_universe_admits_recent_discovered_only_symbol_without_watch_or_armed():
    mod = load_script()
    live = fake_live()
    build = mod.build_rc1_universe(live)
    now = datetime(2026, 8, 13, 5, 0, tzinfo=UTC)
    cutover = now - timedelta(hours=2)
    rows = build(
        {
            "NEWUSDT": {
                "first_discovered_at": (now - timedelta(minutes=20)).isoformat(),
                "last_observed_at": (now - timedelta(minutes=1)).isoformat(),
                "last_forward_return_pct": 0.25,
                "max_forward_return_pct": 0.40,
                "first_watch_at": None,
                "first_armed_at": None,
            }
        },
        cutover=cutover,
        now=now,
        active_hours=8,
        max_symbols=60,
    )
    assert [row["symbol"] for row in rows] == ["NEWUSDT"]
    assert rows[0]["scan_anchor_at"] == now - timedelta(minutes=20)


def test_rc1_universe_excludes_only_stale_discovery_not_legacy_stage_failure():
    mod = load_script()
    live = fake_live()
    build = mod.build_rc1_universe(live)
    now = datetime(2026, 8, 13, 5, 0, tzinfo=UTC)
    cutover = now - timedelta(hours=10)
    rows = build(
        {
            "STALEUSDT": {
                "first_discovered_at": (now - timedelta(hours=12)).isoformat(),
                "last_observed_at": (now - timedelta(hours=9)).isoformat(),
                "first_armed_at": (now - timedelta(hours=11)).isoformat(),
            },
            "FRESHUSDT": {
                "first_discovered_at": (now - timedelta(hours=1)).isoformat(),
                "last_observed_at": (now - timedelta(minutes=2)).isoformat(),
            },
        },
        cutover=cutover,
        now=now,
        active_hours=8,
        max_symbols=60,
    )
    assert [row["symbol"] for row in rows] == ["FRESHUSDT"]


def test_signal_id_is_stable_and_version_scoped():
    mod = load_script()
    a = mod.signal_id("TUTUSDT", "GEN-2", "2026-08-13T04:00:00+00:00")
    b = mod.signal_id("TUTUSDT", "GEN-2", "2026-08-13T04:00:00+00:00")
    c = mod.signal_id("TUTUSDT", "GEN-3", "2026-08-13T04:00:00+00:00")
    assert a == b
    assert a != c
    assert a.startswith("V4R1-")


def test_normalized_status_no_longer_claims_shadow_read_only_ownership(tmp_path):
    mod = load_script()
    live = fake_live()
    source = {
        "read_only": True,
        "execution_effect": "NONE",
        "tracker": "/home/coin_screener_v4_0_0_rc1/state/forward_high_mover_v4.json",
        "safety": {
            "canonical_ready_changed": False,
            "paper_executor_changed": False,
            "v3335_used_as_symbol_discovery_only": True,
        },
    }
    status = mod.normalize_status(live, source, tmp_path)
    assert "read_only" not in status
    assert status["execution_effect"] == "PAPER_ONLY"
    assert status["market_data_access"] == "PUBLIC_READ_ONLY"
    assert status["paper_state_writes"] is True
    assert status["paper_owner"] is True
    assert status["universe_policy"] == "ALL_RECENT_V4_DISCOVERED_LEGACY_WATCH_NOT_REQUIRED"
    assert status["safety"]["v3335_runtime_dependency"] is False
    assert status["safety"]["v3335_used_as_symbol_discovery_only"] is False
    assert status["safety"]["legacy_watch_or_armed_required_for_v4_universe"] is False
    assert status["safety"]["v4_all_recent_discoveries_admitted_before_budget_cap"] is True
    assert status["safety"]["v4_native_discovery_owned"] is True
    # The RC1 PAPER ledger remains owned here, but canonical READY may already
    # be cut over to BS: never claim both old and new READY owners at once.
    ready_owner = status["safety"]["ready_authority_owner"]
    assert ready_owner in {mod.READY_AUTHORITY.LEGACY_READY_OWNER, mod.READY_AUTHORITY.NEW_READY_OWNER}
    assert status["safety"]["v4_paper_canonical_ready_owner"] is (
        ready_owner == mod.READY_AUTHORITY.LEGACY_READY_OWNER
    )
    assert status["safety"]["legacy_ready_owner_superseded"] is (
        ready_owner == mod.READY_AUTHORITY.NEW_READY_OWNER
    )
    assert status["safety"]["v4_paper_ledger_owned"] is True
    assert status["safety"]["live_order_enabled"] is False
    assert "canonical_ready_changed" not in status["safety"]
    assert "paper_executor_changed" not in status["safety"]


def test_rc1_contract_is_paper_only():
    mod = load_script()
    assert mod.VERSION == "4.0.0-rc1-paper"
    assert mod.EXECUTION_EFFECT == "PAPER_ONLY"
    assert mod.UNIVERSE_POLICY == "ALL_RECENT_V4_DISCOVERED_LEGACY_WATCH_NOT_REQUIRED"
    assert "v3335" not in str(mod.DEFAULT_RUNTIME_ROOT).lower()


def test_rc1_universe_enforces_canonical_crypto_only_gate_before_ranking():
    mod = load_script()
    live = fake_live()
    build = mod.build_rc1_universe(live)
    now = datetime(2026, 9, 18, 0, 0, tzinfo=UTC)
    obs = {
        symbol: {
            "first_discovered_at": (now - timedelta(minutes=10)).isoformat(),
            "last_observed_at": now.isoformat(),
            "last_forward_return_pct": 10.0,
            "max_forward_return_pct": 20.0,
        }
        for symbol in ("RDDTBUSDT", "ONEUSDT", "ARBUSDT")
    }
    rows = build(
        obs, cutover=now - timedelta(hours=1), now=now,
        active_hours=8, max_symbols=60,
    )
    assert {row["symbol"] for row in rows} == {"ONEUSDT", "ARBUSDT"}
    assert not any(mod.is_excluded_spot_symbol(row["symbol"]) for row in rows)


def _phase8d_authority(mod, cutover_at="2026-09-22T15:00:00Z"):
    return mod.READY_AUTHORITY.make_authority_state(
        cutover_at=cutover_at,
        activated_at="2026-09-22T15:00:01Z",
        deployed_source_sha="b" * 40,
    )


def test_phase8d_legacy_ready_is_suppressed_after_shared_cutover():
    mod = load_script()
    mod._ready_authority_state = lambda: _phase8d_authority(mod)
    live = fake_live()
    mod.patch_live_module(live)

    row = live._generation_feed_record(
        symbol="TUTUSDT",
        generation_id="GEN-POST",
        plan_snapshot_id="PLAN-POST",
        accepted_at="2026-09-22T15:01:00Z",
        evaluated={},
        decision={},
        observation={"first_discovered_at": "2026-09-22T14:50:00Z"},
    )
    assert row["status"] == "READY_SUPERSEDED_BY_UNIFIED_BS"
    assert row["event_type"] == "READY_SUPERSEDED_BY_UNIFIED_BS"
    assert row["canonical_ready"] is False
    assert row["paper_execution_eligible"] is False
    assert row["live_execution_eligible"] is False
    assert row["legacy_ready_suppressed"] is True
    assert row["ready_authority_owner"] == mod.READY_AUTHORITY.NEW_READY_OWNER
    assert row["superseded_ready_owner"] == mod.READY_AUTHORITY.LEGACY_READY_OWNER
    assert row["signal_id"] is None
    assert str(row["legacy_diagnostic_signal_id"]).startswith("V4R1-")


def test_phase8d_legacy_pre_cutover_ready_remains_historical_canonical():
    mod = load_script()
    mod._ready_authority_state = lambda: _phase8d_authority(mod)
    live = fake_live()
    mod.patch_live_module(live)

    row = live._generation_feed_record(
        symbol="TUTUSDT",
        generation_id="GEN-PRE",
        plan_snapshot_id="PLAN-PRE",
        accepted_at="2026-09-22T14:59:59Z",
        evaluated={},
        decision={},
        observation={"first_discovered_at": "2026-09-22T14:50:00Z"},
    )
    assert row["status"] == "READY_SIGNAL"
    assert row["canonical_ready"] is True
    assert row["paper_execution_eligible"] is True
    assert row["signal_id"].startswith("V4R1-")


def test_phase8d_post_cutover_legacy_ready_stage_is_non_actionable():
    mod = load_script()
    mod._ready_authority_state = lambda: _phase8d_authority(mod)
    live = fake_live()
    mod.patch_live_module(live)

    latest, events = live.merge_stage_events(
        {},
        [{
            "symbol": "TUTUSDT",
            "state": "V4_SHADOW_READY",
            "generation_id": "GEN-POST",
            "trigger_at": "2026-09-22T15:01:00Z",
            "blockers": [],
        }],
        observed_at=datetime(2026, 9, 22, 15, 1, 5, tzinfo=UTC),
    )
    assert events == []
    row = latest["TUTUSDT"]
    assert row["state"] == "V4_READY_SUPERSEDED_BY_UNIFIED_BS"
    assert row["legacy_ready_suppressed"] is True
    assert "READY_AUTHORITY_SUPERSEDED" in row["blockers"]


def test_phase8d_normalized_status_reports_legacy_ready_owner_superseded(tmp_path):
    mod = load_script()
    mod._ready_authority_state = lambda: _phase8d_authority(mod)
    live = fake_live()
    source = {
        "observed_at": "2026-09-22T15:02:00Z",
        "safety": {},
    }
    status = mod.normalize_status(live, source, tmp_path)
    safety = status["safety"]
    assert safety["v4_paper_canonical_ready_owner"] is False
    assert safety["legacy_ready_owner_superseded"] is True
    assert safety["ready_authority_owner"] == mod.READY_AUTHORITY.NEW_READY_OWNER
    assert safety["ready_authority_cutover_at"] == "2026-09-22T15:00:00Z"
