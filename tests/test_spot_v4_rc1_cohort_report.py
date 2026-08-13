from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace


def load_script():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_rc1_cohort_report.py"
    spec = importlib.util.spec_from_file_location("spot_v4_rc1_cohort_report_tested", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_tracker_symbol_count_supports_list_and_rows_mapping(tmp_path):
    mod = load_script()
    path = tmp_path / "tracker.json"
    path.write_text(json.dumps([
        {"symbol": "TUTUSDT"},
        {"symbol": "TUTUSDT"},
        {"symbol": "DODOUSDT"},
    ]), encoding="utf-8")
    assert mod.tracker_symbol_count(path) == (3, 2)

    path.write_text(json.dumps({"rows": [
        {"symbol": "C98USDT"},
        {"symbol": "HOLOUSDT"},
    ]}), encoding="utf-8")
    assert mod.tracker_symbol_count(path) == (2, 2)


def test_build_report_reads_only_v4_runtime_and_keeps_live_disabled(tmp_path, monkeypatch):
    mod = load_script()
    git = tmp_path / "app"
    runtime = tmp_path / "v4"
    (git / "scripts").mkdir(parents=True)
    (runtime / "state").mkdir(parents=True)
    (runtime / "paper").mkdir(parents=True)
    (runtime / "CUTOVER_AT").write_text("2026-08-13T04:00:00Z\n", encoding="utf-8")
    (runtime / "state" / "forward_high_mover_v4.json").write_text(
        json.dumps([{"symbol": "TUTUSDT"}, {"symbol": "DODOUSDT"}]),
        encoding="utf-8",
    )
    (runtime / "state" / "discovery_status.json").write_text(
        json.dumps({"cycle_status": "PASS"}), encoding="utf-8"
    )
    (runtime / "paper" / "stream_status.json").write_text(
        json.dumps({"frame_or_symbol_error_count": 0}), encoding="utf-8"
    )

    policies = {
        "CANONICAL_TP1_ONLY": {
            "forward_trade_count": 50,
            "net_win_rate_pct": 66.0,
            "profit_factor": 2.2,
            "total_net_return_pct": 12.0,
            "reference_total_net_return_pct": 8.0,
            "delta_vs_reference_pct": 4.0,
            "promotion_gate_pass": True,
        },
        "STAGED_PROFIT_LOCK": {
            "forward_trade_count": 50,
            "net_win_rate_pct": 62.0,
            "profit_factor": 1.8,
            "total_net_return_pct": 10.0,
            "reference_total_net_return_pct": 8.0,
            "delta_vs_reference_pct": 2.0,
            "promotion_gate_pass": False,
        },
    }
    fake = SimpleNamespace(
        load_frozen_snapshots=lambda state_dir: [{"snapshot_id": "A"}, {"snapshot_id": "B"}],
        load_settlements=lambda state_dir: [{"snapshot_id": "A"}],
        compact_summary=lambda **kwargs: {
            "cohort": {"finalized_scored_snapshot_count": 50, "policies": policies}
        },
    )
    monkeypatch.setattr(mod, "load_module", lambda path, name: fake)

    report = mod.build_report(git_root=git, runtime_root=runtime)
    assert report["version"] == "4.0.0-rc1-paper"
    assert report["paper_owner"] is True
    assert report["live_order_enabled"] is False
    assert report["tracker_symbol_count"] == 2
    assert report["frozen_candidate_count"] == 2
    assert report["settlement_file_count"] == 1
    assert report["finalized_scored_count"] == 50
    assert report["best_policy_by_total_net"] == "CANONICAL_TP1_ONLY"
    assert report["forward_promotion_policy_pass"] is True
    assert report["decision"] == "FORWARD_GATE_MET"
    assert report["v3335_new_decision_data_required"] is False


def test_report_without_promotion_stays_on_current_v4_version(tmp_path, monkeypatch):
    mod = load_script()
    git = tmp_path / "app"; runtime = tmp_path / "runtime"
    (git / "scripts").mkdir(parents=True)
    (runtime / "state").mkdir(parents=True)
    (runtime / "paper").mkdir(parents=True)
    (runtime / "CUTOVER_AT").write_text("2026-08-13T04:00:00Z\n", encoding="utf-8")
    (runtime / "state" / "forward_high_mover_v4.json").write_text("[]\n", encoding="utf-8")
    fake = SimpleNamespace(
        load_frozen_snapshots=lambda state_dir: [],
        load_settlements=lambda state_dir: [],
        compact_summary=lambda **kwargs: {
            "cohort": {
                "finalized_scored_snapshot_count": 7,
                "policies": {
                    "CANONICAL_TP1_ONLY": {
                        "total_net_return_pct": 1.0,
                        "promotion_gate_pass": False,
                    }
                },
            }
        },
    )
    monkeypatch.setattr(mod, "load_module", lambda path, name: fake)
    report = mod.build_report(git_root=git, runtime_root=runtime)
    assert report["forward_promotion_policy_pass"] is False
    assert report["decision"] == "COLLECT_AND_EVALUATE_CURRENT_V4_VERSION"
    assert report["v3335_new_decision_data_required"] is False
