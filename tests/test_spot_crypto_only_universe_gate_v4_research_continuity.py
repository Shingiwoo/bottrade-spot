from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def load(name: str, rel: str):
    path = ROOT / rel
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


owner_base = load("crypto_v4_owner_base", "research/spot_v4_strategy_owner_native_provenance_v1.py")
owner = load("crypto_v4_owner_cont", "research/spot_v4_strategy_owner_native_provenance_continuity_v1_2.py")
p3 = load("crypto_v4_p3", "research/spot_v4_causal_provenance_gate_v1_1.py")
fresh = load("crypto_v4_fresh", "research/spot_v4_fresh_generation_clearance_observer_v1.py")

WATERMARK = "2026-09-14T04:01:16Z"
BSTOCKS = {"ARMBUSDT", "CBRSBUSDT", "CRDOBUSDT", "DELLBUSDT", "GPROBUSDT", "HIMSBUSDT", "QNTBUSDT", "RDDTBUSDT"}


def arbitrator(routes):
    return {
        "model": p3.ARBITRATOR_V2,
        "schema_version": p3.ARBITRATOR_V2_SCHEMA,
        "integrity": "PASS",
        "execution_effect": "NONE",
        "ready_allowed": False,
        "outcome_used_for_arbitration": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "registry_mutated_by_v2": False,
        "owner_policy": {},
        "observed_at": "2026-09-17T00:00:00Z",
        "routes": routes,
    }


def route(det: str, symbol: str):
    return {
        "detection_id": det,
        "symbol": symbol,
        "detection_at": "2026-09-16T12:00:00Z",
        "primary_cell": "FAST_MOMENTUM",
        "primary_lane": "FAST",
        "primary_strategy": "MOMENTUM",
        "promotable": True,
        "ready_allowed": False,
        "execution_effect": "NONE",
    }


def registration(det: str, symbol: str):
    return {
        "model": "SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_V1",
        "schema_version": "1.0.0",
        "detection_id": det,
        "symbol": symbol,
        "primary_cell": "FAST_MOMENTUM",
        "primary_lane": "FAST",
        "primary_strategy": "MOMENTUM",
        "registered_at": "2026-09-16T12:05:00Z",
        "owner_persistence_policy": "FROZEN_REGISTRATION_POST_ACTIVATION_V1",
        "owner_persistence_eligible": True,
        "owner_persistence_not_before": WATERMARK,
        "execution_effect": "NONE",
        "canonical_ready_eligible": False,
        "historical_backfill": False,
        "historical_structure_reconstruction": False,
        "live_order_change": False,
        "paper_execution_mutation": False,
        "production_mutation": False,
        "ready_allowed": False,
        "ready_mutation": False,
        "selection_uses_outcome": False,
        "strategy_mutation": False,
        "telegram_mutation": False,
    }


def test_canonical_exact_membership_blocks_known_bstocks_and_keeps_crypto_control():
    for symbol in BSTOCKS:
        assert owner_base.is_excluded_spot_symbol(symbol) is True
    assert owner_base.is_excluded_spot_symbol("SYNUSDT") is False
    assert owner_base.is_excluded_spot_symbol("ARBUSDT") is False


def test_p3_current_route_firewall_is_independent_of_owner_continuity():
    with tempfile.TemporaryDirectory() as td:
        signal_dir = Path(td) / "signals"
        signal_dir.mkdir()
        result = p3.run_gate(
            arbitrator([
                route("DET-ARM", "ARMBUSDT"),
                route("DET-SYN", "SYNUSDT"),
            ]),
            signal_dir=signal_dir,
            observed_at="2026-09-17T00:01:00Z",
            owner_route_continuity=False,
        )
        assert result["crypto_only_route_filter"]["excluded_route_count"] == 1
        assert result["crypto_only_route_filter"]["excluded_symbols"] == ["ARMBUSDT"]
        assert result["route_count"] == 1
        assert result["routes"][0]["symbol"] == "SYNUSDT"
        assert result["routes"][0]["state"] == "WAIT_NATIVE_PROVENANCE"


def test_owner_source_rejects_historical_bstock_registrations_without_deleting_them():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        regs = root / "registrations"
        regs.mkdir()
        watermark = root / "watermark"
        watermark.write_text(WATERMARK + "\n", encoding="utf-8")
        for idx, symbol in enumerate(sorted(BSTOCKS)):
            row = registration(f"DET-B{idx}", symbol)
            (regs / f"DET-B{idx}.json").write_text(json.dumps(row), encoding="utf-8")
        pure = registration("DET-SYN", "SYNUSDT")
        (regs / "DET-SYN.json").write_text(json.dumps(pure), encoding="utf-8")

        valid, audit = p3.OWNER_ROUTE.load_owner_source(regs, watermark)
        assert set(valid) == {"DET-SYN"}
        assert audit["excluded_registration_count"] == len(BSTOCKS)
        assert set(audit["excluded_registration_symbols"]) == BSTOCKS
        assert len(list(regs.glob("*.json"))) == len(BSTOCKS) + 1


def test_owner_continuity_excluded_old_registration_never_fetches_even_with_existing_signal():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        out = root / "owner"
        regs = out / "registrations"
        signals = out / "signals"
        regs.mkdir(parents=True)
        signals.mkdir()
        row = registration("DET-ARM", "ARMBUSDT")
        (regs / "DET-ARM.json").write_text(json.dumps(row), encoding="utf-8")
        (signals / "MSP-SO-old.json").write_text(
            json.dumps({"signal_id": "MSP-SO-old", "detection_id": "DET-ARM", "symbol": "ARMBUSDT"}),
            encoding="utf-8",
        )
        ap = root / "arb.json"
        ap.write_text(json.dumps(arbitrator([])), encoding="utf-8")
        calls = []
        owner.validate_arbitrator = lambda payload: []
        result = owner.run_cycle(
            arbitrator_path=ap,
            output_root=out,
            union_root=root / "union",
            legacy_signal_dir=root / "legacy",
            forward_not_before=datetime(2026, 9, 12, tzinfo=UTC),
            owner_persistence_not_before=datetime(2026, 9, 14, 4, 1, 16, tzinfo=UTC),
            observed_at=datetime(2026, 9, 17, tzinfo=UTC),
            fetcher=lambda *args: (calls.append(args) or []),
        )
        assert calls == []
        assert result["state_counts"] == {"EXCLUDED_ASSET_SKIPPED": 1}
        assert result["union_signal_count"] == 0
        assert result["union_excluded_signal_files_skipped"] == 1


def test_native_union_filters_excluded_persisted_signals_and_keeps_pure_crypto():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        source = root / "source"
        source.mkdir()
        (source / "excluded.json").write_text(json.dumps({"symbol": "DELLBUSDT"}), encoding="utf-8")
        (source / "pure.json").write_text(json.dumps({"symbol": "SYNUSDT"}), encoding="utf-8")
        result = owner_base.refresh_union(union_root=root / "union", source_dirs=[source])
        assert result["signal_count"] == 1
        assert result["excluded_signal_files_skipped"] == 1
        assert result["excluded_symbols"] == ["DELLBUSDT"]
        links = {p.name for p in (root / "union" / "signals").iterdir() if p.name != "latest.json"}
        assert links == {"pure.json"}


def audit_payload(rows):
    return {
        "model": fresh.SOURCE_AUDIT_MODEL,
        "integrity": "PASS",
        "execution_effect": "NONE",
        "ready_allowed": False,
        "selection_uses_outcome": False,
        "be_authority": "NO_CHANGE",
        "confirmed_count": len(rows),
        "observed_at": "2026-09-17T00:00:00Z",
        "rows": rows,
    }


def evidence(symbol: str, det: str):
    return {
        "signal_decision_at": "2026-09-16T08:00:00Z",
        "audit_sha256": "a" * 64,
        "geometry_snapshot_sha256": "b" * 64,
        "identity": {
            "symbol": symbol,
            "detection_id": det,
            "signal_id": f"SIG-{det}",
            "matrix_cell": "FAST_MOMENTUM",
            "strategy": "MOMENTUM",
        },
        "blocking_resistance": {
            "zone_id": "5m:RESISTANCE:PIVOT:1:100",
            "timeframe": "5m",
            "bottom": 99.5,
            "top": 100.0,
        },
    }


def test_fresh_observer_filters_excluded_audit_history_before_checkpoint_or_market_fetch():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        ev_excluded = root / "arm.json"
        ev_pure = root / "syn.json"
        ev_excluded.write_text(json.dumps(evidence("ARMBUSDT", "DET-ARM")), encoding="utf-8")
        ev_pure.write_text(json.dumps(evidence("SYNUSDT", "DET-SYN")), encoding="utf-8")
        audit = root / "audit.json"
        audit.write_text(json.dumps(audit_payload([
            {"state": fresh.SOURCE_AUDIT_STATE, "evidence_path": str(ev_excluded), "symbol": "ARMBUSDT"},
            {"state": fresh.SOURCE_AUDIT_STATE, "evidence_path": str(ev_pure), "symbol": "SYNUSDT"},
        ])), encoding="utf-8")
        result = fresh.run(
            audit_path=audit,
            checkpoint_dir=root / "checkpoints",
            output_root=root / "out",
            forward_not_before=datetime(2026, 9, 16, 9, 40, 54, tzinfo=UTC),
            client=None,
        )
        assert result["integrity"] == "PASS"
        assert result["excluded_source_route_count"] == 1
        assert result["excluded_source_symbols"] == ["ARMBUSDT"]
        assert result["route_count"] == 1
        assert result["rows"][0]["symbol"] == "SYNUSDT"
        assert result["rows"][0]["state"] == "PRE_CUTOVER_REFERENCE"
        assert result["forward_route_count"] == 0
