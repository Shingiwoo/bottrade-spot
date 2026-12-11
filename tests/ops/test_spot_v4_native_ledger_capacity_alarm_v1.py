"""Permanent end-to-end test of the 80 % capacity alarm (A4c -> 2048).

Port of `ops_scratch_20261125/capacity_alarm_real_20261206.py`. Each case builds
a throw-away synthetic native WATCH ledger at the boundary for either cap.
Every segment holds one genuinely sealed receipt (receipt_id = SHA-256 of the
canonical body), mode 0600, so the real scrub tool verifies real files instead
of mocks; the real scheduled wrapper then classifies the result with the same
`--segment-cap` it would use in production.

Expected (alarm = 80 % of cap):
  cap 512:  409 -> OK, 410/512 -> ALERT CAPACITY_ALARM
  cap 2048: 1637 -> OK, 1638/2048 -> ALERT CAPACITY_ALARM
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
WRAPPER = ROOT / "scripts/ops/spot_v4_native_ledger_scrub_scheduled_v1.py"
RELEASE = Path(os.environ.get(
    "SPOT_V4_RELEASE_ROOT",
    "/opt/bottrade-spot/releases/eb93c4885e8cd2b136fc2916d23448a85446ea60"))
PYTHON = RELEASE / "venv/bin/python"
# Use the repo scrub so the test exercises the capacity constants under test,
# not the older immutable release whose MAX_SEGMENTS is still 512.
SCRUB = ROOT / "scripts/ops/spot_v4_native_ledger_scrub_v1.py"
ACTIVE = "native_pattern_lane_watch_receipts.jsonl"
PREFIX = "native_pattern_lane_watch_receipts.part-"

pytestmark = pytest.mark.skipif(
    not (PYTHON.exists() and SCRUB.exists()),
    reason="release root with the real scrub tool is not available",
)


def receipt(number: int) -> bytes:
    body = {"i": number, "signal": "CAPACITY_TEST"}
    signature = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()
    row = dict(body, receipt_id=signature)
    return (json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def build_ledger(root: Path, segments: int) -> None:
    root.mkdir(mode=0o700)
    for number in range(1, segments + 1):
        path = root / f"{PREFIX}{number:06d}.jsonl"
        path.write_bytes(receipt(number))
        os.chmod(path, 0o600)
    active = root / ACTIVE
    active.write_bytes(receipt(segments + 1))
    os.chmod(active, 0o600)


def run_case(work: Path, segments: int, segment_cap: int) -> dict:
    work.mkdir()
    root = work / "ledger"
    anchor = work / "anchor"
    state = work / "state"
    build_ledger(root, segments)
    anchor.mkdir()
    # The wrapper resolves the scrub through the release root. Point it at the
    # repo tree so 2048 segments are evaluated with the constants under test.
    rel = work / "rel"
    rel.mkdir()
    (rel / "venv").symlink_to(RELEASE / "venv", target_is_directory=True)
    (rel / "app").symlink_to(ROOT, target_is_directory=True)

    init = subprocess.run(
        [str(PYTHON), str(SCRUB), "--root", str(root),
         "--anchor-dir", str(anchor), "--init-manifest"],
        capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": str(ROOT)}, timeout=600,
    )
    assert init.returncode == 0, init.stderr[-2000:]
    scrub_report = json.loads(init.stdout.strip().splitlines()[-1])

    wrapped = subprocess.run(
        [sys.executable, str(WRAPPER), "--root", str(root),
         "--anchor-dir", str(anchor), "--state-dir", str(state),
         "--release-root", str(rel), "--segment-cap", str(segment_cap),
         "--no-notify"],
        capture_output=True, text=True, timeout=600,
    )
    status = json.loads(wrapped.stdout.strip().splitlines()[-1])
    return {
        "segments": segments,
        "segments_on_disk": sum(1 for p in root.iterdir() if p.name.startswith(PREFIX)),
        "scrub": {"status": scrub_report["status"], "problems": scrub_report["problems"],
                  "record_count": scrub_report["record_count"],
                  "segment_count": scrub_report["segment_count"]},
        "wrapper": {"returncode": wrapped.returncode, "level": status["level"],
                    "reasons": status["reasons"], "status": status.get("status"),
                    "capacity_alarm_segments": status.get("capacity_alarm_segments"),
                    "notification": status.get("notification")},
    }


@pytest.mark.parametrize(
    "segment_cap,segments,level,reason,returncode",
    [(512, 409, "OK", None, 0),
     (512, 410, "ALERT", "CAPACITY_ALARM:410/512", 3),
     (512, 512, "ALERT", "CAPACITY_ALARM:512/512", 3),
     (2048, 1637, "OK", None, 0),
     (2048, 1638, "ALERT", "CAPACITY_ALARM:1638/2048", 3),
     (2048, 2048, "ALERT", "CAPACITY_ALARM:2048/2048", 3)],
)
def test_capacity_alarm_on_real_ledger(tmp_path, segment_cap, segments,
                                        level, reason, returncode):
    case = run_case(tmp_path / f"capalarm-{segment_cap}-{segments}",
                    segments, segment_cap)

    assert case["segments_on_disk"] == segments
    assert case["scrub"]["status"] == "PASS"
    assert case["scrub"]["problems"] == []
    assert case["scrub"]["segment_count"] == segments
    assert case["scrub"]["record_count"] == segments + 1

    wrapper = case["wrapper"]
    assert wrapper["level"] == level
    assert wrapper["returncode"] == returncode
    assert wrapper["capacity_alarm_segments"] == round(segment_cap * 0.8)
    if reason is None:
        assert wrapper["reasons"] == []
        assert wrapper["notification"]["notify"] is False
        assert wrapper["notification"]["reason"] == "SUPPRESSED_NO_CHANGE_OR_COOLDOWN"
    else:
        assert reason in wrapper["reasons"]
        # The decision to alert is real, but notifications are opt-in and this
        # run passes --no-notify, so delivery is never attempted.
        assert wrapper["notification"]["notify"] is True
        assert wrapper["notification"]["sent"] is False
        assert wrapper["notification"]["reason"] == "NOTIFY_DISABLED_DEFAULT"
