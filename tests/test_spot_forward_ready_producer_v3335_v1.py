from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_forward_ready_producer_v3335_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_forward_ready_producer_v3335_v1_test", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _target(tmp_path: Path) -> Path:
    target = tmp_path / "target"
    (target / ".venv" / "bin").mkdir(parents=True)
    (target / ".venv" / "bin" / "python").write_text("#!/bin/sh\n", encoding="utf-8")
    (target / "coin_screener_v3_3.py").write_text("# test\n", encoding="utf-8")
    return target


def test_bootstrap_copies_only_known_regular_state_without_overwrite(tmp_path: Path) -> None:
    source = tmp_path / "acceptance"
    root = tmp_path / "producer"
    source.mkdir()
    root.mkdir()
    for name in MOD.BOOTSTRAP_NAMES:
        (source / name).write_text(f"source:{name}\n", encoding="utf-8")
    (source / "runs.jsonl").write_text("must-not-copy\n", encoding="utf-8")
    (root / "gainer_persistence_v3335.json").write_text("existing\n", encoding="utf-8")
    outside = tmp_path / "outside.json"
    outside.write_text("outside\n", encoding="utf-8")
    (source / "lifecycle_store_v3335.json").unlink()
    (source / "lifecycle_store_v3335.json").symlink_to(outside)

    copied = MOD.bootstrap_state(source_root=source, producer_root=root)

    assert "lifecycle_store_v3335.json" not in copied
    assert "gainer_persistence_v3335.json" not in copied
    assert (root / "gainer_persistence_v3335.json").read_text(encoding="utf-8") == "existing\n"
    assert not (root / "runs.jsonl").exists()
    assert (root / "forward_high_mover_v3335.json").is_file()
    assert (root / "forward_high_mover_v3335.jsonl").is_file()


def test_successful_cycle_publishes_only_completed_run_and_marker(tmp_path: Path) -> None:
    target = _target(tmp_path)
    root = tmp_path / "producer"
    seen: dict[str, object] = {}

    def fake_runner(command, **kwargs):
        seen["command"] = command
        seen["env"] = kwargs["env"]
        output = Path(command[command.index("--output-dir") + 1])
        output.mkdir(parents=True)
        (output / "hasil_ready_signal_v3_3.json").write_text('[{"signal_id":"SIG-1"}]\n', encoding="utf-8")
        return SimpleNamespace(returncode=0)

    rc, status = MOD.run_cycle(
        target=target,
        producer_root=root,
        observed_at=datetime(2026, 8, 13, 0, 0, tzinfo=UTC),
        runner=fake_runner,
    )

    assert rc == 0
    assert status["cycle_status"] == "PASS"
    assert status["ready_total"] == 1
    assert status["production_gate_change"] == "NO"
    assert (root / "PRODUCER_READY.json").is_file()
    rows = [json.loads(line) for line in (root / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 1
    assert rows[0]["exit_code"] == 0
    assert rows[0]["ready_total"] == 1
    env = seen["env"]
    assert isinstance(env, dict)
    assert env["SCREENER_SHADOW_MODE"] == "1"
    assert env["SCREENER_FORWARD_TRACKER_STORE"].endswith("forward_high_mover_v3335.json")


def test_failed_child_is_recorded_but_does_not_publish_ready_marker(tmp_path: Path) -> None:
    target = _target(tmp_path)
    root = tmp_path / "producer"

    def fake_runner(command, **kwargs):
        output = Path(command[command.index("--output-dir") + 1])
        output.mkdir(parents=True)
        return SimpleNamespace(returncode=7)

    rc, status = MOD.run_cycle(target=target, producer_root=root, runner=fake_runner)
    assert rc == 2
    assert status["cycle_status"] == "ERROR"
    assert status["child_exit_code"] == 7
    assert not (root / "PRODUCER_READY.json").exists()
    row = json.loads((root / "runs.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["exit_code"] == 7


def test_ops_shell_scripts_are_syntax_valid_and_fail_closed() -> None:
    repo = Path(__file__).resolve().parents[1]
    scripts = [
        repo / "scripts" / "run_spot_forward_ready_producer_v3335_v1.sh",
        repo / "scripts" / "install_spot_forward_ready_producer_cron_v3335_v1.sh",
        repo / "scripts" / "activate_spot_forward_ready_consumers_v3335_v1.sh",
        repo / "scripts" / "run_spot_v4_forward_shadow_collector_p4_v1.sh",
    ]
    for script in scripts:
        result = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True, check=False)
        assert result.returncode == 0, f"{script}: {result.stderr}"

    launcher = scripts[0].read_text(encoding="utf-8")
    assert "flock -n" in launcher
    assert "producer.lock" in launcher
    assert "PRODUCER_LOCK=BUSY_SKIP" in launcher

    cron = scripts[1].read_text(encoding="utf-8")
    assert "*/15 * * * * /usr/bin/bash $LAUNCHER" in cron
    assert "install|check|remove" in cron

    activation = scripts[2].read_text(encoding="utf-8")
    assert "PRODUCER_MARKER_REQUIRED" in activation
    assert "LATEST_PRODUCER_CYCLE_NOT_PASS" in activation
    assert "PRODUCER_SUCCESS_STALE" in activation
    assert "SPOT_FORWARD_CUTOVER_MAX_AGE_MINUTES" in activation
    assert "zz-forward-producer-v1.conf" in activation


def test_p4_launcher_supports_pointer_without_changing_cron_contract() -> None:
    repo = Path(__file__).resolve().parents[1]
    launcher = (repo / "scripts" / "run_spot_v4_forward_shadow_collector_p4_v1.sh").read_text(encoding="utf-8")
    installer = (repo / "scripts" / "install_spot_v4_forward_shadow_collector_cron_p4_v1.sh").read_text(encoding="utf-8")
    assert "SPOT_V4_SHADOW_ROOT_POINTER" in launcher
    assert '$STATE_DIR/SHADOW_ROOT' in launcher
    assert 'SHADOW_ROOT="$TARGET/shadow_acceptance_v3335"' in launcher
    assert "*/2 * * * * /usr/bin/bash $LAUNCHER" in installer
