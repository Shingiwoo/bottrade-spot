from __future__ import annotations

from pathlib import Path


def test_rc1_runtime_repair_is_pre_cutover_and_uses_isolated_pip() -> None:
    src = (Path(__file__).resolve().parents[1] / "scripts" / "repair_spot_v4_rc1_python_runtime_v1.sh").read_text(encoding="utf-8")
    assert '[[ ! -s "$RUNTIME/CUTOVER_AT" ]]' in src
    assert '[[ ! -s "$RUNTIME/ACTIVE_OWNER.json" ]]' in src
    assert 'SYSTEM_PYTHON="${SPOT_V4_SYSTEM_PYTHON:-/usr/bin/python3}"' in src
    assert 'rm -rf "$VENV"' in src
    assert '"$SYSTEM_PYTHON" -m venv "$VENV"' in src
    assert "-m pip --isolated install" in src
    assert "-m pip --isolated check" in src
    assert "-u PYTHONPATH" in src
    assert "-u PYTHONHOME" in src
    assert "-u VIRTUAL_ENV" in src
    assert "-u PIP_PREFIX" in src
    assert "-u PIP_TARGET" in src


def test_rc1_runtime_repair_requires_runtime_import_probe_and_fixed_storage() -> None:
    src = (Path(__file__).resolve().parents[1] / "scripts" / "repair_spot_v4_rc1_python_runtime_v1.sh").read_text(encoding="utf-8")
    for name in ("pandas", "numpy", "requests", "tabulate"):
        assert f'"{name}"' in src
    assert 'STATUS="$RUNTIME/PYTHON_RUNTIME_STATUS.json"' in src
    assert 'MANIFEST="$RUNTIME/PYTHON_RUNTIME_FREEZE.txt"' in src
    assert '"$PY" - "$STATUS"' in src
    assert "Path(sys.executable).resolve().parents" not in src
    assert 'STATUS_PATH=$STATUS' in src
    assert "PYTHON_IMPORT_PROBE=PASS" in src
    assert "SPOT_V4_RC1_PYTHON_RUNTIME_REPAIR=PASS" in src
    assert "/tmp/" not in src
    assert "/root/" not in src
    assert 'runtime / "PYTHON_RUNTIME_STATUS.json"' not in src
    assert "LIVE_ORDER_CHANGE=NO" in src
