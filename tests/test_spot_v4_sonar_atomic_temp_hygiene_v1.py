from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]


def _load_script(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def _exercise_atomic_writer(module) -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        target = root / "state.json"

        stale = root / ".state.json.99999999.tmp"
        stale.write_text("orphan", encoding="utf-8")
        old = time.time() - 120
        os.utime(stale, (old, old))

        child = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(10)"]
        )
        try:
            live = root / f".state.json.{child.pid}.tmp"
            live.write_text("active", encoding="utf-8")
            os.utime(live, (old, old))

            foreign = root / ".state.json.not-a-pid.tmp"
            foreign.write_text("foreign", encoding="utf-8")
            os.utime(foreign, (old, old))

            module.atomic_json(target, {"alpha": 1, "nested": {"beta": 2}})

            assert json.loads(target.read_text(encoding="utf-8")) == {
                "alpha": 1,
                "nested": {"beta": 2},
            }
            assert not stale.exists()
            assert live.exists()
            assert foreign.exists()
        finally:
            child.terminate()
            child.wait(timeout=5)
        # Compact serialization is intentional: the large Sonar state should
        # not spend the 5-8s sidecar budget pretty-printing ~100 MB snapshots.
        assert "\n  \"" not in target.read_text(encoding="utf-8")


def test_forward_validation_atomic_writer_cleans_only_dead_pid_temp():
    module = _load_script(
        "_sonar_forward_atomic_test",
        "scripts/spot_v4_sonar_forward_validation_v1.py",
    )
    _exercise_atomic_writer(module)


def test_clean_forward_atomic_writer_cleans_only_dead_pid_temp():
    module = _load_script(
        "_sonar_clean_atomic_test",
        "scripts/spot_v4_sonar_clean_forward_cohort_v2.py",
    )
    _exercise_atomic_writer(module)


def test_large_state_sidecars_have_bounded_eight_second_budget():
    text = (ROOT / "scripts/spot_v4_canonical_signal_dev_paper_v1.py").read_text(
        encoding="utf-8"
    )
    assert "SONAR_LARGE_STATE_SIDECAR_TIMEOUT_SECONDS = 8" in text
    section = text.split(
        "def _run_sonar_forward_validation_sidecar()", 1
    )[1].split("def main()", 1)[0]
    assert section.count(
        "timeout=SONAR_LARGE_STATE_SIDECAR_TIMEOUT_SECONDS"
    ) == 2
