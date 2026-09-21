from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
from pathlib import Path
import sys


def _load_wrapper():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_multi_strategy_paper_telegram_public_episode_v3.py"
    spec = importlib.util.spec_from_file_location("public_episode_v3_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_secondary_ready_never_rewrites_public_owner_message(monkeypatch, tmp_path):
    mod = _load_wrapper()
    signal = {
        "signal_id": "MSP-SECONDARY",
        "symbol": "TESTUSDT",
        "strategy_id": "MACRO_SCALP_V1",
        "decision_at": "2026-09-20T01:00:00Z",
        "state": "OPEN_PENDING_FILL",
        "highest_tp_hit": 0,
    }
    row = {
        "entry_message_id": 100,
        "public_episode_key": "TESTUSDT|LONG|100",
        "public_entry_owner_signal_id": "MSP-OWNER",
        "last_delivered_highest_tp_hit": 0,
    }

    class Mapping:
        path = tmp_path / "telegram_messages.json"

        def get(self, signal_id):
            return dict(row)

    monkeypatch.setattr(mod.BASE, "is_excluded_spot_symbol", lambda symbol: False)
    monkeypatch.setattr(
        mod.LEGACY,
        "_telegram_route",
        lambda: (True, "TOKEN", "CHAT", 7, "TEST"),
    )
    monkeypatch.setattr(
        mod,
        "_load_activation",
        lambda mapping: datetime(2026, 9, 20, 0, 0, tzinfo=UTC),
    )
    monkeypatch.setattr(
        mod,
        "_ensure_alias_first_publication",
        lambda signal, mapping: dict(row),
    )
    monkeypatch.setattr(
        mod,
        "_mapping_payload",
        lambda mapping: {
            "MSP-OWNER": {
                **row,
                "public_entry_owner_signal_id": "MSP-OWNER",
            },
            "MSP-SECONDARY": dict(row),
        },
    )
    monkeypatch.setattr(
        mod,
        "_packet_pair",
        lambda **kwargs: (_ for _ in ()).throw(
            AssertionError("SECONDARY_READY_MUST_NOT_RENDER_PACKET")
        ),
    )
    monkeypatch.setattr(
        mod,
        "_suppressed",
        lambda **kwargs: {"action": kwargs["action"]},
    )

    result = mod._notify(
        signal,
        mapping=Mapping(),
        now=datetime(2026, 9, 20, 1, 0, tzinfo=UTC),
    )
    assert result["action"] == "NOOP_SECONDARY_PUBLIC_OWNER_ACTIVE"
    assert mod._METRICS["duplicate_ready"] == 1


def test_pre_cutover_existing_episode_requires_post_cutover_material_event():
    mod = _load_wrapper()
    cutover = datetime(2026, 9, 20, 1, 0, tzinfo=UTC)

    assert mod._post_cutover_material_event(
        {
            "monitoring": {
                "invalid_at": None,
                "target_hits": [
                    {
                        "hit": True,
                        "hit_at": "2026-09-20T00:59:59Z",
                    }
                ],
            }
        },
        cutover=cutover,
    ) is False

    assert mod._post_cutover_material_event(
        {
            "monitoring": {
                "invalid_at": None,
                "target_hits": [
                    {
                        "hit": True,
                        "hit_at": "2026-09-20T01:00:00Z",
                    }
                ],
            }
        },
        cutover=cutover,
    ) is True

    assert mod._post_cutover_material_event(
        {
            "monitoring": {
                "invalid_at": "2026-09-20T01:01:00Z",
                "target_hits": [],
            }
        },
        cutover=cutover,
    ) is True
