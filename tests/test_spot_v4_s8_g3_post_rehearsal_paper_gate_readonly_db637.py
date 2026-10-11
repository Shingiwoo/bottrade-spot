from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone, timedelta
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/ops/spot_v4_s8_g3_post_rehearsal_paper_gate_readonly_db637.py"


def load():
    spec = importlib.util.spec_from_file_location("s8_g3_root_paper_probe_test", SOURCE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sample():
    base = datetime(2026, 10, 11, 3, 40, tzinfo=timezone.utc)
    return {
        "release": "db63782bb5658ef19440df016475489493fd12c3",
        "result": "PASS_TWO_UID980_NATURAL_PUBLIC_MICRO_TO_ISOLATED_FAST_SAMPLES",
        "candidate_natural_scheduler": "NOT_PROVEN",
        "paper_ready_be_live_change": False,
        "samples": [
            {
                "round": n,
                "micro_utc": (base + timedelta(minutes=n)).isoformat(),
                "fast_utc": (base + timedelta(minutes=n, seconds=2)).isoformat(),
                "source_age_sec": 2.0,
                "micro_sha256": (str(n) * 64),
                "micro_rows": 320,
            } for n in (1, 2)
        ],
    }


def prepare(tmp_path, monkeypatch, data):
    m = load()
    path = tmp_path / "receipt.json"
    raw = (json.dumps(data, sort_keys=True) + "\n").encode()
    path.write_bytes(raw)
    monkeypatch.setattr(m, "G3", path)
    monkeypatch.setattr(m, "G3_SHA256", hashlib.sha256(raw).hexdigest())
    return m, path


def test_two_round_packet_rehearsal_provenance(monkeypatch, tmp_path):
    m, _ = prepare(tmp_path, monkeypatch, sample())
    d = m.receipt()
    assert d["status"] == "PASS_TWO_SAMPLES_RECEIPT_INTACT"
    assert d["fast_age_1_sec"] == 2.0


def test_tampered_receipt_hash_blocks(monkeypatch, tmp_path):
    m, path = prepare(tmp_path, monkeypatch, sample())
    path.write_bytes(path.read_bytes() + b"x")
    assert m.receipt()["status"] == "BLOCKED_RECEIPT_HASH_DRIFT"


@pytest.mark.parametrize("change", ["stale", "replay", "order_mutation", "no_proof", "bad_age", "backwards"])
def test_fail_closed_on_bad_continuity(monkeypatch, tmp_path, change):
    data = deepcopy(sample())
    if change == "stale":
        data["samples"][1]["source_age_sec"] = 181
    elif change == "replay":
        data["samples"][1]["micro_sha256"] = data["samples"][0]["micro_sha256"]
    elif change == "order_mutation":
        data["paper_ready_be_live_change"] = True
    elif change == "no_proof":
        data["candidate_natural_scheduler"] = "PROVEN"
    elif change == "bad_age":
        data["samples"][0]["source_age_sec"] = -1
    else:
        data["samples"][1]["fast_utc"] = "2026-10-11T03:00:00+00:00"
    m, _ = prepare(tmp_path, monkeypatch, data)
    assert m.receipt()["status"] != "PASS_TWO_SAMPLES_RECEIPT_INTACT"


def test_nonroot_readonly_rejected(monkeypatch, capsys):
    m = load()
    monkeypatch.setattr(m.os, "geteuid", lambda: 994)
    assert m.main() == 40
    packet = json.loads(capsys.readouterr().out)
    assert packet == {"cutover_authorized": False, "result": "BLOCKED_ROOT_REQUIRED"}


def test_no_process_does_not_claim_runtime_pass(monkeypatch):
    m = load()
    monkeypatch.setattr(m, "prop", lambda *args: "0")
    result = m.live_process("spot-v4-canonical-signal-dev-paper-v1.service")
    assert result["result"] == "INCONCLUSIVE_PID_NOT_RUNNING"
    assert result["live_capability"] == "NOT_ATTESTED"
