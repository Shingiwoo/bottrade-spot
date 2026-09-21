from __future__ import annotations

import json
from pathlib import Path

from screener_v33.spot_v4.telegram_presentation_v2 import (
    build_copy_keyboard,
    render_ready_lifecycle,
)
from screener_v33.spot_v4.telegram_public_episode_v1 import bind_alias
from screener_v33.spot_v4.telegram_public_signal_id_v1 import (
    PublicSignalIdStore,
    is_short_public_id,
)


def decision(signal_id: str = "MSP-X"):
    return {
        "identity": {
            "signal_id": signal_id,
            "symbol": "TESTUSDT",
            "decision_at": "2026-09-21T00:00:00Z",
        },
        "state": {"strategy": "MACRO_SCALP_V1", "lane": "FAST"},
        "price": {"entry_reference": "1.234500"},
        "risk": {"invalidation": "1.200000"},
        "targets": [
            {"level": 1, "label": "TP1", "price": "1.280000", "return_pct": 3.68},
            {"level": 2, "label": "TP2", "price": "1.350000", "return_pct": 9.36},
            {"level": 3, "label": "TP3", "price": "1.420000", "return_pct": 15.03},
        ],
        "market": {"availability": "NOT_AVAILABLE_EXACT_CAUSAL_JOIN"},
    }


def test_public_signal_id_bootstrap_is_stable_monotonic_and_resolvable(tmp_path):
    store = PublicSignalIdStore(tmp_path / "public_signal_ids_v1.json")
    result = store.bootstrap(
        [
            {
                "signal_id": "MSP-B",
                "decision_at": "2026-09-21T00:02:00Z",
                "symbol": "BUSDT",
                "strategy_id": "B",
            },
            {
                "signal_id": "MSP-A",
                "decision_at": "2026-09-21T00:01:00Z",
                "symbol": "AUSDT",
                "strategy_id": "A",
            },
        ]
    )
    assert result["created"] == 2
    assert store.get("MSP-A") == "BS#400001"
    assert store.get("MSP-B") == "BS#400002"
    assert store.resolve("BS#400001") == "MSP-A"
    assert store.ensure("MSP-A") == "BS#400001"
    assert store.ensure("MSP-C", assigned_at="2026-09-21T00:03:00Z") == "BS#400003"

    state = json.loads((tmp_path / "public_signal_ids_v1.json").read_text())
    assert state["next_sequence"] == 400004
    assert len({row["public_signal_id"] for row in state["assignments"].values()}) == 3


def test_copy_keyboard_copies_public_id_symbol_and_trade_values():
    keyboard = build_copy_keyboard(decision(), public_signal_id="BS#400154")
    rows = keyboard["inline_keyboard"]
    flattened = [button for row in rows for button in row]

    copied = {button["text"]: button["copy_text"]["text"] for button in flattened}
    assert copied["📋 BS#400154"] == "BS#400154"
    assert copied["📋 TESTUSDT"] == "TESTUSDT"
    assert copied["📋 Entry 1.2345"] == "1.2345"
    assert copied["📋 SL 1.2"] == "1.2"
    assert copied["📋 TP1 1.28"] == "1.28"
    assert copied["📋 TP2 1.35"] == "1.35"
    assert copied["📋 TP3 1.42"] == "1.42"
    assert all(1 <= len(value) <= 256 for value in copied.values())

    text = render_ready_lifecycle(decision(), public_signal_id="BS#400154")
    assert text.startswith("🔥 SIAP ENTRY BS#400154")
    assert "MSP-X" not in text


def test_public_episode_alias_inherits_owner_public_id():
    owner = {
        "entry_message_id": 123,
        "public_signal_id": "BS#400154",
        "chat_id": "CHAT",
        "thread_id": 7,
        "schema_version": "3.1.0",
        "model": "SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V3_1",
        "contract": "ONE_PUBLIC_EPISODE_ONE_READY_MESSAGE_EDIT_IN_PLACE_COPY_V1",
    }
    payload = bind_alias(
        incoming={
            "signal_id": "MSP-ALIAS",
            "symbol": "TESTUSDT",
            "strategy_id": "CONTINUATION_V4",
        },
        owner_signal_id="MSP-OWNER",
        owner_mapping=owner,
        mapping_payload={"MSP-OWNER": owner},
    )
    assert payload["MSP-OWNER"]["public_signal_id"] == "BS#400154"
    assert payload["MSP-ALIAS"]["public_signal_id"] == "BS#400154"
    assert payload["MSP-ALIAS"]["public_entry_owner_signal_id"] == "MSP-OWNER"


def test_short_public_id_format():
    assert is_short_public_id("BS#400154")
    assert not is_short_public_id("MSP-abcdef")
    assert not is_short_public_id("BS#123")


def test_production_bootstrap_requires_root_guard_source():
    script = (
        Path(__file__).resolve().parents[1]
        / "scripts/spot_v4_public_signal_id_v1_bootstrap.py"
    ).read_text()
    assert "BOOTSTRAP_FATAL=ROOT_REQUIRED_FOR_PRODUCTION_STATE" in script
    assert "os.geteuid() != 0" in script
