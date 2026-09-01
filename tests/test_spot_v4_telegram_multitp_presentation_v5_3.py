from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_paper_rearm_rc1.py"


def load():
    spec = importlib.util.spec_from_file_location("paper_v53_test", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def live():
    mod = load()

    obj = SimpleNamespace(
        _generation_feed_record=lambda **kwargs: {},
        merge_stage_events=lambda previous, current, *, observed_at: list(current),
    )

    mod.patch_live_module(obj)
    return obj


def test_ready_renders_full_existing_ladder():
    msg = live()._format_alert({
        "state": "V4_SHADOW_READY",
        "symbol": "TESTUSDT",
        "generation_id": "G1",
        "tp1": 1.04,
        "targets": [
            {"price": 1.04},
            {"price": 1.08},
            {"price": 1.12},
            {"price": 1.20},
        ],
    })

    assert "TP1: 1.04" in msg
    assert "TP2: 1.08" in msg
    assert "TP3: 1.12" in msg
    assert "TP4: 1.2" in msg
    assert msg.count("TP1: 1.04") == 1


def test_old_event_keeps_tp1_fallback():
    msg = live()._format_alert({
        "state": "V4_SHADOW_READY",
        "symbol": "OLDUSDT",
        "generation_id": "G2",
        "tp1": 2.08,
    })

    assert "TP1: 2.08" in msg
    assert "TP2:" not in msg


def test_formatter_uses_existing_prices_verbatim():
    msg = live()._format_alert({
        "state": "V4_SHADOW_READY",
        "symbol": "RAWUSDT",
        "generation_id": "G3",
        "tp1": 10.4,
        "targets": [
            {"price": 10.4},
            {"price": 11.75},
            {"price": 13.125},
        ],
    })

    assert "TP1: 10.4" in msg
    assert "TP2: 11.75" in msg
    assert "TP3: 13.125" in msg
