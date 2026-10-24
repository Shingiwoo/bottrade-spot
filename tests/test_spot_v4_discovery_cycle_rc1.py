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


def test_native_discovery_owns_fresh_v4_state(tmp_path, monkeypatch):
    mod = load_script()
    # Unit test process environment may contain unrelated host paths. Keep the
    # V4 dependency contract deterministic for this test.
    for key, value in list(__import__("os").environ.items()):
        if mod.LEGACY_RUNTIME_FRAGMENT in value:
            monkeypatch.delenv(key, raising=False)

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
    assert status["v3335_env_path_dependency"] is False
    assert status["legacy_ready_used_by_v4"] is False
    assert status["paper_owner"] is True
    assert status["live_order_change"] == "NO"
    assert captured["cwd"] == git.resolve()
    assert captured["command"][0] == str(python.absolute())
    assert captured["command"][captured["command"].index("--workers") + 1] == str(
        mod.DEFAULT_DISCOVERY_WORKERS
    )
    assert captured["env"]["SCREENER_FORWARD_TRACKER_STORE"] == str(runtime.resolve() / "state" / "forward_high_mover_v4.json")
    assert "forward_runtime_v3335" not in captured["env"]["SCREENER_FORWARD_TRACKER_STORE"]
    assert captured["env"]["LIVE_TRADING"] == "false"
    assert captured["env"]["BLOCK_LIVE_ORDER"] == "true"
    assert (runtime / "state" / "DISCOVERY_READY.json").is_file()


def test_discovery_preserves_virtualenv_python_symlink_in_exec_path(tmp_path, monkeypatch):
    mod = load_script()
    for key, value in list(__import__("os").environ.items()):
        if mod.LEGACY_RUNTIME_FRAGMENT in value:
            monkeypatch.delenv(key, raising=False)

    git = tmp_path / "git"
    runtime = tmp_path / "v4"
    git.mkdir(); runtime.mkdir()
    (git / "coin_screener_v3_3.py").write_text("print('stub')\n", encoding="utf-8")

    system_python = tmp_path / "system-python3"
    system_python.write_text("stub\n", encoding="utf-8")
    python = runtime / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.symlink_to(system_python)

    now = datetime.now(UTC)
    (runtime / "CUTOVER_AT").write_text((now - timedelta(minutes=1)).isoformat() + "\n", encoding="utf-8")
    captured = {}

    def runner(command, **kwargs):
        captured["command"] = command
        return SimpleNamespace(returncode=0)

    rc, status = mod.run_cycle(
        git_root=git,
        runtime_root=runtime,
        python_path=python,
        observed_at=now,
        runner=runner,
    )
    assert rc == 0
    assert captured["command"][0] == str(python.absolute())
    assert captured["command"][0] != str(system_python.resolve())
    assert status["python_executable"] == str(python.absolute())
    assert status["python_symlink_preserved"] is True


def test_discovery_refuses_hidden_v3335_runtime_env_path(tmp_path, monkeypatch):
    mod = load_script()
    # Isolate the intended hidden dependency while explicitly preserving the
    # shell bookkeeping `_` case that triggered the VPS false positive.
    for key, value in list(__import__("os").environ.items()):
        if mod.LEGACY_RUNTIME_FRAGMENT in value and key != "_":
            monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("_", "/home/coin_screener_v3_3_35_package/.venv/bin/python")

    git = tmp_path / "git"; runtime = tmp_path / "runtime"
    git.mkdir(); runtime.mkdir()
    (git / "coin_screener_v3_3.py").write_text("print('stub')\n", encoding="utf-8")
    python = runtime / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text("stub\n", encoding="utf-8")
    now = datetime.now(UTC)
    (runtime / "CUTOVER_AT").write_text((now - timedelta(minutes=1)).isoformat() + "\n", encoding="utf-8")
    monkeypatch.setenv("SOME_OLD_RUNTIME_PATH", "/home/coin_screener_v3_3_35_package/forward_runtime_v3335")

    try:
        mod.run_cycle(
            git_root=git,
            runtime_root=runtime,
            python_path=python,
            observed_at=now,
            runner=lambda *args, **kwargs: SimpleNamespace(returncode=0),
        )
    except RuntimeError as exc:
        message = str(exc)
        assert message == "V3335_ENV_DEPENDENCY_FORBIDDEN_KEYS:SOME_OLD_RUNTIME_PATH"
        assert "/home/coin_screener_v3_3_35_package/forward_runtime_v3335" not in message
    else:
        raise AssertionError("legacy v3 runtime env path must fail closed")


def test_env_dependency_detector_returns_keys_only_and_ignores_shell_underscore():
    mod = load_script()
    env = {
        "SAFE": "/home/coin_screener_v4_0_0_rc1/state",
        "_": "/home/coin_screener_v3_3_35_package/.venv/bin/python",
        "OLD_B": "/home/coin_screener_v3_3_35_package/b",
        "OLD_A": "/home/coin_screener_v3_3_35_package/a",
    }
    assert mod.legacy_runtime_env_keys(env) == ["OLD_A", "OLD_B"]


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


def test_discovery_worker_default_remains_legacy_safe_outside_s8(monkeypatch):
    monkeypatch.delenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", raising=False)
    mod = load_script()
    assert mod.LEGACY_DISCOVERY_WORKERS == 8
    assert mod.S8_DISCOVERY_WORKERS == 12
    assert mod.DEFAULT_DISCOVERY_WORKERS == 8


def test_s8_discovery_worker_default_is_12(monkeypatch):
    monkeypatch.setenv(
        "SPOT_V4_S8_TRUSTED_CODE_ROOT",
        "/opt/bottrade-spot/releases/test/app",
    )
    mod = load_script()
    assert mod.DEFAULT_DISCOVERY_WORKERS == 12


def test_discovery_contract_version_is_rc1():
    mod = load_script()
    assert mod.VERSION == "4.0.0-rc1-paper"
    assert mod.MODEL == "SPOT_V4_RC1_NATIVE_DISCOVERY_V1"
    assert mod.PAPER_OWNER is True
    assert mod.LIVE_ORDER_CHANGE == "NO"
    assert mod.LEGACY_RUNTIME_FRAGMENT == "/home/coin_screener_v3_3_35_package"
    assert mod.INERT_PARENT_ENV_KEYS == frozenset({"_"})
