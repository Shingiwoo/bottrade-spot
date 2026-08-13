from __future__ import annotations

from pathlib import Path


def test_discovery_launcher_rebinds_tracker_journal_to_selected_runtime():
    root = Path(__file__).resolve().parents[1]
    src = (root / "scripts" / "run_spot_v4_discovery_rc1.sh").read_text(encoding="utf-8")
    assert 'TRACKER="$RUNTIME_ROOT/state/forward_high_mover_v4.json"' in src
    assert 'TRACKER_JOURNAL="$RUNTIME_ROOT/state/forward_high_mover_v4.jsonl"' in src
    assert "payload['journal_path']=journal" in src
    assert "os.replace(tmp,path)" in src
    assert "/home/coin_screener_v3_3_35_package" not in src
    assert "/tmp/" not in src
    assert "/root/" not in src
