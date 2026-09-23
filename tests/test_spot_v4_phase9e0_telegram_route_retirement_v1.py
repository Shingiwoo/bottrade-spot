from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_deteksi_awal_route_is_hard_retired(monkeypatch, tmp_path):
    mod = _load(
        ROOT / "scripts" / "spot_v4_mtf_early_w3_telegram_v1.py",
        "phase9e0_mtf_v1",
    )
    monkeypatch.setattr(mod.hm, "load_env_file", lambda *a, **k: None)
    token, chat, thread = mod._route(tmp_path)
    assert mod.LEGACY_INITIAL_DETECTION_TOPIC_RETIRED is True
    assert (token, chat, thread) == ("", "", None)


def test_pemantauan_awal_route_is_hard_retired(monkeypatch):
    mod = _load(
        ROOT / "screener_v33" / "high_mover_telegram.py",
        "phase9e0_high_mover",
    )
    monkeypatch.setattr(mod, "load_env_file", lambda *a, **k: None)
    token, chat, thread = mod.route_for_family("HM_EARLY_WATCH")
    assert mod.LEGACY_EARLY_WATCH_TOPIC_RETIRED is True
    assert (token, chat, thread) == ("", "", None)


def test_non_legacy_route_family_not_forced_retired(monkeypatch):
    mod = _load(
        ROOT / "screener_v33" / "high_mover_telegram.py",
        "phase9e0_high_mover_other",
    )
    monkeypatch.setattr(mod, "load_env_file", lambda *a, **k: None)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    monkeypatch.setenv("TELEGRAM_CHAT_HM_SMC_CONFIRMED", "chat")
    monkeypatch.setenv("TELEGRAM_THREAD_HM_SMC_CONFIRMED", "123")
    token, chat, thread = mod.route_for_family("HM_SMC_CONFIRMED")
    assert (token, chat, thread) == ("token", "chat", 123)
