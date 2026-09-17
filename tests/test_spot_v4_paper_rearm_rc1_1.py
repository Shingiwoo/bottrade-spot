from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace


def load_script():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_paper_rearm_rc1_1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_paper_rearm_rc1_1_tested", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_live():
    def feed(**kwargs):
        return {
            "symbol": kwargs["symbol"],
            "generation_id": kwargs["generation_id"],
            "ready_at": kwargs["accepted_at"],
            "trigger_at": kwargs["accepted_at"],
            "status": "V4_SHADOW_READY",
            "canonical_ready": False,
        }

    return SimpleNamespace(
        MODEL="OLD",
        EXECUTION_EFFECT="NONE",
        DISCOVERY_SOURCE_POLICY="OLD",
        _generation_feed_record=feed,
        _format_alert=lambda event: "old debug formatter",
        send_stage_events=lambda events: {"sent": 0},
        atomic_json=lambda path, payload: None,
        ts=lambda value: value,
        fnum=lambda value: float(value) if value is not None else None,
        discovery_anchor=lambda observation, cutover: cutover,
    )


def test_rc1_1_is_operational_patch_not_strategy_version_change():
    mod = load_script()
    assert mod.RUNTIME_PATCH_VERSION == "4.0.0-rc1.1-paper"
    assert mod.STRATEGY_VERSION == "4.0.0-rc1-paper"
    assert mod.BASE.VERSION == "4.0.0-rc1-paper"
    assert str(mod.DEFAULT_RUNTIME_ROOT) == "/home/coin_screener_v4_0_0_rc1_1"


def test_rc1_1_patch_installs_hot_path_shadow_and_routes_delivery(monkeypatch):
    mod = load_script()
    live = fake_live()
    monkeypatch.setattr(mod, "_ORIGINAL_PATCH_LIVE_MODULE", lambda target: None)
    installed = []
    monkeypatch.setattr(mod.LIVE_HOT_PATH, "install", lambda target: installed.append(("hot", target)))
    monkeypatch.setattr(mod.INCREMENTAL_SHADOW, "install", lambda target: installed.append(("shadow", target)))
    monkeypatch.setattr(mod.PRESENTATION, "load_observations", lambda root: {
        "TUTUSDT": {
            "symbol": "TUTUSDT",
            "checkpoint_price": 0.02879,
            "last_price": 0.02931,
            "last_forward_return_pct": 1.8,
            "checkpoint_change_24h_pct": 4.2,
            "checkpoint_quote_volume_usdt": 2_000_000,
            "first_discovered_at": "2026-08-13T08:10:00+00:00",
        }
    })
    captured = {}
    monkeypatch.setattr(
        mod.DELIVERY_QUEUE,
        "deliver_stage_events",
        lambda events, **kwargs: (
            captured.update(kwargs)
            or {
                "sent": 1,
                "queue_model": mod.DELIVERY_QUEUE.MODEL,
                "presentation_contract": mod.PRESENTATION.PRESENTATION_CONTRACT,
            }
        ),
    )
    mod.patch_live_module(live)
    assert installed == [("hot", live), ("shadow", live)]
    text = live._format_alert({"state": "V4_ARMED", "symbol": "TUTUSDT", "generation_id": "GEN-2"})
    assert text.startswith("🚀 PEMANTAUAN AWAL")
    assert "V4 RC1 ARMED" not in text
    assert "Generation:" not in text
    result = live.send_stage_events([{"state": "V4_ARMED", "symbol": "TUTUSDT"}])
    assert result["sent"] == 1
    assert result["queue_model"] == mod.DELIVERY_QUEUE.MODEL
    assert captured["signal_id_factory"] is mod.BASE.signal_id


def test_normalized_status_declares_hot_path_and_phase_c_without_policy_change(monkeypatch, tmp_path):
    mod = load_script()
    live = fake_live()
    written = {}
    live.atomic_json = lambda path, payload: written.update({"path": path, "payload": payload})
    monkeypatch.setattr(mod, "_ORIGINAL_NORMALIZE_STATUS", lambda target, status, runtime_root: dict(status))
    result = mod.normalize_status(live, {"performance": {"existing": True}}, tmp_path)
    hot = result["performance"]["live_hot_path"]
    shadow = result["performance"]["incremental_generation_shadow"]
    assert result["performance"]["existing"] is True
    assert hot["model"] == mod.LIVE_HOT_PATH.MODEL
    assert hot["execution_effect"] == "PERFORMANCE_ONLY"
    assert hot["ordered_outcome_replay_in_live_qualification"] is False
    assert hot["strategy_qualification_changed"] is False
    assert shadow["model"] == mod.INCREMENTAL_SHADOW.MODEL
    assert shadow["execution_effect"] == "RESEARCH_SHADOW_ONLY"
    assert shadow["output_owner"] == "FULL_REPLAY"
    assert shadow["live_owner"] is False
    assert shadow["full_replay_source_of_truth"] is True
    for key in (
        "strategy_qualification_changed",
        "risk_policy_changed",
        "room_policy_changed",
        "smc_policy_changed",
        "anti_chase_policy_changed",
        "freshness_policy_changed",
        "scheduler_policy_changed",
        "max_symbols_changed",
    ):
        assert shadow[key] is False
    assert result["strategy_version"] == "4.0.0-rc1-paper"
    assert result["runtime_patch_version"] == "4.0.0-rc1.1-paper"
    assert result["incremental_generation_shadow_model"] == mod.INCREMENTAL_SHADOW.MODEL
    assert written["payload"] == result


def test_source_contains_no_new_user_facing_rc1_debug_template():
    src = (Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_paper_rearm_rc1_1.py").read_text(encoding="utf-8")
    for forbidden in (
        "V4 RC1 PEMANTAUAN",
        "V4 RC1 ARMED",
        "V4 RC1 PAPER READY",
        "paper signal owner aktif",
        "Generation:",
    ):
        assert forbidden not in src


def test_rc1_1_bootstraps_frozen_app_root_before_package_import():
    src = (Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_paper_rearm_rc1_1.py").read_text(encoding="utf-8")
    bootstrap = "sys.path.insert(0, str(ROOT))"
    package_import = "from screener_v33.spot_v4 import telegram_presentation as PRESENTATION"
    hot_path_import = "from screener_v33.spot_v4 import live_hot_path as LIVE_HOT_PATH"
    shadow_import = "from screener_v33.spot_v4 import incremental_generation_shadow as INCREMENTAL_SHADOW"
    base_load = 'BASE = _load(BASE_PATH, "spot_v4_paper_rearm_rc1_base_for_rc1_1")'
    assert bootstrap in src
    assert package_import in src
    assert hot_path_import in src
    assert shadow_import in src
    assert src.index(bootstrap) < src.index(base_load)
    assert src.index(bootstrap) < src.index(package_import)
    assert src.index(bootstrap) < src.index(hot_path_import)
    assert src.index(bootstrap) < src.index(shadow_import)


def test_rc1_1_imports_from_isolated_direct_script_context(tmp_path):
    script = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_paper_rearm_rc1_1.py"
    code = "\n".join([
        "import importlib.util",
        f"path = {str(script)!r}",
        "spec = importlib.util.spec_from_file_location('rc1_1_isolated_probe', path)",
        "assert spec and spec.loader",
        "module = importlib.util.module_from_spec(spec)",
        "spec.loader.exec_module(module)",
        "print('RC1_1_ISOLATED_IMPORT=PASS')",
        "print('PRESENTATION_CONTRACT=' + module.PRESENTATION.PRESENTATION_CONTRACT)",
        "print('LIVE_HOT_PATH=' + module.LIVE_HOT_PATH.MODEL)",
        "print('INCREMENTAL_SHADOW=' + module.INCREMENTAL_SHADOW.MODEL)",
    ])
    runtime_python = Path("/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python")
    isolated_python = str(runtime_python) if runtime_python.is_file() else sys.executable
    completed = subprocess.run(
        [isolated_python, "-I", "-c", code],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert "RC1_1_ISOLATED_IMPORT=PASS" in completed.stdout
    assert "INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1" in completed.stdout
    assert "SPOT_V4_LIVE_HOT_PATH_OUTCOME_REPLAY_BYPASS_V1" in completed.stdout
    assert "SPOT_V4_INCREMENTAL_GENERATION_NATURAL_SHADOW_V1" in completed.stdout
