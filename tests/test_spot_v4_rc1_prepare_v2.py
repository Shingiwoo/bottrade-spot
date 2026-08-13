from __future__ import annotations

from pathlib import Path


def test_prepare_v2_freezes_then_repairs_exact_runtime() -> None:
    src = (Path(__file__).resolve().parents[1] / "scripts" / "prepare_spot_v4_rc1_runtime_v2.sh").read_text(encoding="utf-8")
    assert 'manage_spot_v4_rc1_paper_cutover.sh' in src
    assert '"$MANAGER" prepare' in src
    assert 'REPAIR="$APP/scripts/repair_spot_v4_rc1_python_runtime_v1.sh"' in src
    assert 'SPOT_V4_SYSTEM_PYTHON=/usr/bin/python3' in src
    assert 'PYTHON_RUNTIME_STATUS.json' in src
    assert 'PYTHON_RUNTIME_FREEZE.txt' in src
    assert 'sha256sum -c "$APP_MANIFEST"' in src
    assert 'FROZEN_RUNTIME_IMPORT_PROBE=PASS' in src
    assert 'SPOT_V4_RC1_PREPARE_V2=PASS' in src


def test_prepare_v2_is_pre_cutover_and_uses_fixed_storage_only() -> None:
    src = (Path(__file__).resolve().parents[1] / "scripts" / "prepare_spot_v4_rc1_runtime_v2.sh").read_text(encoding="utf-8")
    assert '[[ ! -s "$RUNTIME/CUTOVER_AT" ]]' in src
    assert '[[ ! -s "$RUNTIME/ACTIVE_OWNER.json" ]]' in src
    assert '/home/coin_screener_v4_0_0_rc1' in src
    assert '/home/bottrade-spot-sync' in src
    assert '/tmp/' not in src
    assert '/root/' not in src
    assert 'LIVE_ORDER_CHANGE=NO' in src


def test_prepare_v2_does_not_accept_mutable_source_drift() -> None:
    src = (Path(__file__).resolve().parents[1] / "scripts" / "prepare_spot_v4_rc1_runtime_v2.sh").read_text(encoding="utf-8")
    assert 'git -C "$GIT_ROOT" rev-parse HEAD' in src
    assert 'FROZEN_SOURCE_SHA_MISMATCH' in src
    assert '[[ "$GIT_SHA" == "$FROZEN_SHA" ]]' in src
