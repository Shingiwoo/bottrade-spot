from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
from types import SimpleNamespace


def load_script():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_discovery_cycle_rc1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_discovery_cycle_rc1_tested", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_native_discovery_owns_fresh_v4_state(tmp_path):
    mod = load_script()
    git = tmp_path / "git"
    runtime = tmp_path / "v4"
    git.mkdir(); runtime.mkdir()
    (git / "coin_screener_v3_3.py").write_text("print('stub')\n", encoding="utf-8")
    python = runtime / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text("stub\n", encoding="utf-8")
    now = datetime.now(UTC)
    (runtime / "CUTOVER_AT").write_text((now - timedelta(minutes=1)).isoformat() + "\n", encoding="utf-8")
    captured = {}

    def runner(command, **kwargs):
        captured["command"] = command
        captured["env"] = kwargs["env"]
        captured["cwd"] = kwargs["cwd"]
        return SimpleNamespace(returncode=0)

    rc, status = mod.run_cycle(
        git_root=git,
        runtime_root=runtime,
        python_path=python,
        observed_at=now,
        runner=runner,
    )
    assert rc == 0
    assert status["cycle_status"] == "PASS"
    assert status["v4_tracker_owned"] is True
    assert status["v3335_runtime_state_bootstrapped"] is False
    assert status["v3335_forward_tracker_consumed"] is False
    assert status["legacy_ready_used_by_v4"] is False
    assert status["paper_owner"] is True
    assert status["live_order_change"] == "NO"
    assert captured["cwd"] == git.resolve()
    assert captured["env"]["SCREENER_FORWARD_TRACKER_STORE"] == str(runtime.resolve() / "state" / "forward_high_mover_v4.json")
    assert "forward_runtime_v3335" not in captured["env"]["SCREENER_FORWARD_TRACKER_STORE"]
    assert captured["env"]["LIVE_TRADING"] == "false"
    assert captured["env"]["BLOCK_LIVE_ORDER"] == "true"
    assert (runtime / "state" / "DISCOVERY_READY.json").is_file()


def test_discovery_refuses_missing_cutover(tmp_path):
    mod = load_script()
    git = tmp_path / "git"; runtime = tmp_path / "runtime"
    git.mkdir(); runtime.mkdir()
    try:
        mod.read_cutover(runtime)
    except RuntimeError as exc:
        assert "CUTOVER_REQUIRED" in str(exc)
    else:
        raise AssertionError("missing CUTOVER_AT must fail closed")


def test_discovery_contract_version_is_rc1():
    mod = load_script()
    assert mod.VERSION == "4.0.0-rc1-paper"
    assert mod.MODEL == "SPOT_V4_RC1_NATIVE_DISCOVERY_V1"
    assert mod.PAPER_OWNER is True
    assert mod.LIVE_ORDER_CHANGE == "NO"
