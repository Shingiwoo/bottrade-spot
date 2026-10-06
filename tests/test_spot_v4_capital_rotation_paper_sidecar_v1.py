from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "spot_v4_canonical_signal_dev_paper_v1.py"


def test_capital_rotation_shadow_reuses_existing_paper_cycle():
    text = RUNNER.read_text(encoding="utf-8")
    assert "def _run_capital_rotation_shadow_sidecar" in text
    assert "spot_v4_capital_rotation_shadow_v1.py" in text
    assert "CAPITAL_ROTATION_SHADOW_SIDECAR=" in text
    assert "ready_mutation" in text
    assert "paper_mutation" in text
    assert "live_order_change" in text


def test_capital_rotation_runs_after_entry_decision_and_before_forward_validation():
    text = RUNNER.read_text(encoding="utf-8")
    entry_print = text.index("SONAR_ENTRY_DECISION_SIDECAR=")
    rotation_print = text.index("CAPITAL_ROTATION_SHADOW_SIDECAR=")
    forward_call = text.index(
        "forward_validation = _run_sonar_forward_validation_sidecar()"
    )
    assert entry_print < rotation_print < forward_call


def test_no_new_capital_rotation_scheduler_is_shipped():
    units = list((ROOT / "ops" / "systemd").glob("*capital*rotation*"))
    assert units == []
