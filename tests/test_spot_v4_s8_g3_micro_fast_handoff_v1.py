"""S8-only protected Micro state integration: offline, no service or order."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import pytest

from scripts import spot_v4_micro_sonar_observer_v1 as micro_script
from scripts import spot_v4_fast_strength_ingress_v1 as fast_script
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import spot_v4_s8_hotpath_opt_in_v1 as optin


def test_micro_explicit_state_root_is_used_without_mutating_default(tmp_path, monkeypatch):
    before_default = micro_script.STATE_ROOT
    when = datetime.now(timezone.utc).isoformat()
    snapshot = {
        "model": "SPOT_V4_MICRO_SONAR_OBSERVER_V1",
        "evaluated_at": when,
        "rows": [{"symbol": "MARSCOINUSDT", "micro_state": "EARLY_ARMED",
                  "price": 0.123, "persistence_5m": {"persistent_up": True}}],
        "counts": {"total": 1, "early_armed": 1},
    }
    state = {"model": "SPOT_V4_MICRO_SONAR_OBSERVER_V1_STATE",
             "symbols": {"MARSCOINUSDT": {"history": []}}}
    observed = {}
    def fake_build(*, prior_state):
        observed["prior_state"] = prior_state
        return snapshot, state
    monkeypatch.setattr(micro_script, "build_live_snapshot", fake_build)
    target = tmp_path / "protected"
    assert micro_script.main(["--state-root", str(target)]) == 0
    assert json.loads((target / "latest.json").read_text()) == snapshot
    assert json.loads((target / "state.json").read_text()) == state
    assert observed["prior_state"] is None
    assert micro_script.STATE_ROOT == before_default
    assert target != before_default


def test_fast_cli_reads_explicit_micro_packet_not_legacy_default(tmp_path, monkeypatch):
    now = datetime.now(timezone.utc).isoformat()
    micro = tmp_path / "protected";micro.mkdir()
    (micro / "latest.json").write_text(json.dumps({
        "model": "SPOT_V4_MICRO_SONAR_OBSERVER_V1", "evaluated_at": now,
        "rows": [{"symbol": "MARSCOINUSDT", "micro_state": "EARLY_ARMED",
                  "price": 0.1368, "persistence_5m": {"persistent_up": True}}]
    }))
    sonar = tmp_path / "sonar.json"
    sonar.write_text(json.dumps({"evaluated_at":now, "rows":[
        {"symbol": "MARSCOINUSDT", "sonar_state":"BUILDING",
         "activity_state":"SECOND_LEG","attention_score":34,
         "major_mover_state":"PRE_HYPER_WATCH"}]}))
    fresh = tmp_path / "fresh.json"
    fresh.write_text(json.dumps({"metadata":{"captured_at_utc":now},
        "market_movers":{"rank_index":{"MARSCOINUSDT":{
            "gainer_rank_1h":1,"gainer_rank_4h":1,
            "change_1h_pct":9.7,"change_4h_pct":9.7}}}}))
    target = tmp_path / "fast"
    monkeypatch.setattr(sys, "argv", ["fast.py", "--sonar-latest",str(sonar),
        "--micro-latest",str(micro/"latest.json"), "--fresh-rotation",str(fresh),
        "--state-root",str(target)])
    assert fast_script.main() == 0
    report=json.loads((target/"latest.json").read_text())
    assert report["model"] == "SPOT_V4_FAST_STRENGTH_INGRESS_V1"
    assert report["source_freshness"]["micro"]["status"] == "FRESH"
    assert report["counts"]["active"] >= 1
    assert any(r["symbol"]=="MARSCOINUSDT" for r in report["rows"])


def test_missing_or_untrusted_micro_storage_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(optin, "PROTECTED_MICRO_STATE_ROOT", tmp_path / "missing")
    with pytest.raises(optin.PathContractError):
        optin.protected_micro_latest()


def test_s8_only_callers_use_explicit_state_and_micro_latest():
    root = Path(__file__).resolve().parents[1]
    candidate=(root/"scripts/spot_v4_canonical_signal_dev_paper_v1.py").read_text()
    unified=(root/"scripts/spot_v4_strategy_matrix_shadow_v1.py").read_text()
    micro=(root/"scripts/spot_v4_micro_sonar_observer_v1.py").read_text()
    assert 'if _S8_TRUSTED_ROOT:' in candidate
    assert '[sys.executable, str(script), "--state-root", str(micro_latest.parent)]' in candidate
    assert 'command.extend(["--micro-latest", str(micro_latest)])' in candidate
    assert 'if _S8_UNIFIED_CODE_ROOT is not None:' in unified
    assert 'command.extend(["--micro-latest", str(micro_latest)])' in unified
    assert 'command.extend(["--micro-sonar-latest", str(micro_sonar_latest)])' in unified
    assert 'default=STATE_ROOT' in micro
    assert 'spot_v4_micro_sonar_observer_v1' in str(micro_script.STATE_ROOT)
    assert 'SKIP_S8_MICRO_PROTECTED_STATE_UNTRUSTED' in candidate
    assert 'SKIP_S8_MICRO_PROTECTED_STATE_UNTRUSTED' in unified


def test_root_controlled_micro_path_accepts_only_reviewed_file_geometry(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import stat
    root = tmp_path / "protected"
    latest = root / "latest.json"
    ancestors = {root.parent, root.parent.parent, root.parent.parent.parent}
    original = Path.lstat
    def fake_lstat(path):
        if path == root:
            return SimpleNamespace(st_mode=stat.S_IFDIR | 0o770, st_uid=0, st_gid=0)
        if path == latest:
            return SimpleNamespace(st_mode=stat.S_IFREG | 0o660, st_uid=980, st_gid=974)
        if path in ancestors:
            return SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_uid=0, st_gid=0)
        return original(path)
    monkeypatch.setattr(optin, "PROTECTED_MICRO_STATE_ROOT", root)
    monkeypatch.setattr(Path, "lstat", fake_lstat)
    assert optin.protected_micro_latest() == latest


def test_root_controlled_micro_path_rejects_symlink_geometry(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import stat
    root = tmp_path / "protected"
    latest = root / "latest.json"
    ancestors = {root.parent, root.parent.parent, root.parent.parent.parent}
    original = Path.lstat
    def fake_lstat(path):
        if path == root:
            return SimpleNamespace(st_mode=stat.S_IFLNK | 0o777, st_uid=0, st_gid=0)
        if path == latest:
            return SimpleNamespace(st_mode=stat.S_IFREG | 0o660, st_uid=980, st_gid=974)
        if path in ancestors:
            return SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_uid=0, st_gid=0)
        return original(path)
    monkeypatch.setattr(optin, "PROTECTED_MICRO_STATE_ROOT", root)
    monkeypatch.setattr(Path, "lstat", fake_lstat)
    with pytest.raises(optin.PathContractError):
        optin.protected_micro_latest()
