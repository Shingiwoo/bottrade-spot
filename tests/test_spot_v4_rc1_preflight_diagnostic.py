from __future__ import annotations

from pathlib import Path


def test_rc1_preflight_diagnostic_preserves_failure_evidence_in_approved_temp_root() -> None:
    src = (Path(__file__).resolve().parents[1] / "scripts" / "diagnose_spot_v4_rc1_preflight_failure.sh").read_text(encoding="utf-8")
    assert "/mnt/spot/ext/tmp" in src
    assert "/tmp/" not in src
    assert "/root/" not in src
    assert '"$APP/scripts/spot_v4_discovery_cycle_rc1.py"' in src
    assert "SPOT_V4_SHADOW_TELEGRAM_ENABLED=false" in src
    assert "DISCOVERY_LOG_TAIL_BEGIN" in src
    assert "DISCOVERY_ERROR_LINES_BEGIN" in src
    assert "cp -a \"$RUNTIME/.env\"" not in src
    assert "exit \"$RC\"" in src


def test_rc1_preflight_diagnostic_never_touches_active_cutover() -> None:
    src = (Path(__file__).resolve().parents[1] / "scripts" / "diagnose_spot_v4_rc1_preflight_failure.sh").read_text(encoding="utf-8")
    assert 'date -u +%Y-%m-%dT%H:%M:%SZ > "$DIAG/CUTOVER_AT"' in src
    assert '>$RUNTIME/CUTOVER_AT' not in src
    assert '> "$RUNTIME/CUTOVER_AT"' not in src
    assert "active V4 cohort CUTOVER_AT" in src
