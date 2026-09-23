from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_phase9e0_telegram_legacy_cleanup_v1.py"
_spec = importlib.util.spec_from_file_location("spot_v4_phase9e0_telegram_cleanup_test", SCRIPT)
assert _spec and _spec.loader
MOD = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = MOD
_spec.loader.exec_module(MOD)


def _route(path: Path, thread: int = 16642) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "topic_name": "Signal Dev",
                "chat_id": "-1001234567890",
                "message_thread_id": thread,
                "source": "PHASE9C_EXPLICIT_SIGNAL_DEV_ROUTE",
                "generic_general_fallback": False,
            }
        ),
        encoding="utf-8",
    )


def test_preflight_is_read_only(monkeypatch, tmp_path):
    route = tmp_path / "route.json"
    _route(route)
    before = route.read_text()

    monkeypatch.setattr(MOD, "_tokens", lambda: ["secret"])

    def fake_api(token, method, **params):
        if method == "getMe":
            return {"ok": True, "result": {"id": 1, "username": "bot"}}
        if method == "getChatMember":
            return {
                "ok": True,
                "result": {
                    "status": "administrator",
                    "can_manage_topics": True,
                    "can_delete_messages": True,
                },
            }
        if method == "getChat":
            return {"ok": True, "result": {"is_forum": True}}
        raise AssertionError(method)

    monkeypatch.setattr(MOD, "_api", fake_api)
    result = MOD.run(
        route_path=route,
        archive_dir=tmp_path / "archive",
        env_files=[],
        deteksi_thread=4787,
        pemantauan_thread=282,
        expected_old_signal_thread=16642,
        legacy_signal_route=tmp_path / "legacy-route.json",
        legacy_signal_messages=tmp_path / "legacy-messages.json",
        apply=False,
    )

    assert result["status"] == "PASS_PREFLIGHT"
    assert result["general_fallback"] is False
    assert route.read_text() == before
    assert not (tmp_path / "archive").exists()


def test_apply_rotates_signal_dev_and_deletes_legacy_topics(monkeypatch, tmp_path):
    route = tmp_path / "route.json"
    legacy_route = tmp_path / "legacy-route.json"
    legacy_messages = tmp_path / "legacy-messages.json"
    _route(route)
    legacy_route.write_text('{"topic_name":"Signal Dev"}\n', encoding="utf-8")
    legacy_messages.write_text('{"messages":{"x":1}}\n', encoding="utf-8")

    monkeypatch.setattr(MOD, "_tokens", lambda: ["secret"])
    deleted = []

    def fake_api(token, method, **params):
        if method == "getMe":
            return {"ok": True, "result": {"id": 1, "username": "bot"}}
        if method == "getChatMember":
            return {
                "ok": True,
                "result": {
                    "status": "administrator",
                    "can_manage_topics": True,
                    "can_delete_messages": True,
                },
            }
        if method == "getChat":
            return {"ok": True, "result": {"is_forum": True}}
        if method == "createForumTopic":
            return {"ok": True, "result": {"message_thread_id": 20000}}
        if method == "sendMessage":
            assert params["message_thread_id"] == 20000
            return {"ok": True, "result": {"message_id": 20001}}
        if method == "deleteForumTopic":
            deleted.append(params["message_thread_id"])
            return {"ok": True, "result": True}
        raise AssertionError(method)

    monkeypatch.setattr(MOD, "_api", fake_api)
    archive = tmp_path / "archive"
    result = MOD.run(
        route_path=route,
        archive_dir=archive,
        env_files=[],
        deteksi_thread=4787,
        pemantauan_thread=282,
        expected_old_signal_thread=16642,
        legacy_signal_route=legacy_route,
        legacy_signal_messages=legacy_messages,
        apply=True,
    )

    assert result["status"] == "PASS_PHASE9E0_TELEGRAM_LEGACY_CLEANUP"
    assert deleted == [4787, 282, 16642]
    current = json.loads(route.read_text())
    assert current["message_thread_id"] == 20000
    assert current["generic_general_fallback"] is False
    assert current["source"] == "PHASE9E0_CLEAN_SLATE_SIGNAL_DEV_ROUTE"
    assert (archive / "canonical_signal_dev_route.before.json").is_file()
    assert (archive / "legacy_signal_dev_route.json").is_file()
    assert (archive / "legacy_signal_dev_messages.json").is_file()
    marker = json.loads((archive / "cleanup.result.json").read_text())
    assert marker["legacy_sender_source_retired"] is True
    assert marker["be_mutation"] is False


def test_signal_dev_thread_mismatch_fails_before_api(monkeypatch, tmp_path):
    route = tmp_path / "route.json"
    _route(route, thread=99)
    monkeypatch.setattr(MOD, "_tokens", lambda: (_ for _ in ()).throw(AssertionError()))
    try:
        MOD.run(
            route_path=route,
            archive_dir=tmp_path / "archive",
            env_files=[],
            deteksi_thread=4787,
            pemantauan_thread=282,
            expected_old_signal_thread=16642,
            legacy_signal_route=tmp_path / "legacy-route.json",
            legacy_signal_messages=tmp_path / "legacy-messages.json",
            apply=False,
        )
    except RuntimeError as exc:
        assert "SIGNAL_DEV_THREAD_MISMATCH" in str(exc)
    else:
        raise AssertionError("expected mismatch failure")


def test_infer_pemantauan_from_delivery_state(monkeypatch, tmp_path):
    monkeypatch.delenv("TELEGRAM_THREAD_HM_EARLY_WATCH", raising=False)
    monkeypatch.delenv("TELEGRAM_HM_EARLY_WATCH_THREAD_ID", raising=False)
    state = tmp_path / "telegram_delivery_v4.json"
    state.write_text(
        json.dumps(
            {
                "delivered": {
                    "a": {
                        "family": "HM_EARLY_WATCH",
                        "message_thread_id": 280,
                        "delivered_at": "2026-09-20T00:00:00+00:00",
                    },
                    "b": {
                        "family": "HM_EARLY_WATCH",
                        "message_thread_id": 282,
                        "delivered_at": "2026-09-22T00:00:00+00:00",
                    },
                    "c": {
                        "family": "HM_SMC_CONFIRMED",
                        "message_thread_id": 999,
                        "delivered_at": "2026-09-23T00:00:00+00:00",
                    },
                }
            }
        ),
        encoding="utf-8",
    )
    assert MOD._infer_pemantauan_thread(state) == 282


def test_infer_pemantauan_prefers_explicit_env(monkeypatch, tmp_path):
    monkeypatch.setenv("TELEGRAM_THREAD_HM_EARLY_WATCH", "777")
    state = tmp_path / "missing.json"
    assert MOD._infer_pemantauan_thread(state) == 777


def test_canonical_env_bootstrap_matches_signal_dev_runtime():
    paths = [str(path) for path in MOD.CANONICAL_ENV_FILES]
    assert paths == [
        "/home/coin_screener_v4_0_0_rc1_1/.env",
        "/home/coin_screener_v4_0_0_rc1_1/app/.env",
        "/etc/spot-v4-major-mover-telegram-v1.env",
    ]
