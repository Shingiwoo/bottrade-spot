from __future__ import annotations

from pathlib import Path

import pytest

from screener_v33.spot_v4.canonical_bs_plan_ready_v1 import build_ready_feed
from screener_v33.spot_v4.canonical_signal_dev_paper_v1 import (
    MODEL as SIGNAL_DEV_MODEL,
    validate_ready_feed,
)


@pytest.fixture
def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


READY_OWNER = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"


def _state():
    return {
        "evaluated_at": "2026-09-23T00:00:00Z",
        "active_ready_owner": READY_OWNER,
        "authority_mode": "CANONICAL_ACTIVE",
        "ready_authority": {"cutover_at": "2026-09-22T16:19:30Z"},
        "ready_registry": [],
    }


def test_connected_consumer_metadata_is_explicit():
    feed = build_ready_feed(
        _state(),
        consumer_state={
            "model": "SPOT_V4_PHASE9_CONSUMER_CUTOVER_V1",
            "ready_owner": READY_OWNER,
            "cutover_at": "2026-09-23T00:00:00Z",
            "paper_consumer_connected": True,
            "paper_consumer_owner": SIGNAL_DEV_MODEL,
            "telegram_consumer_connected": True,
            "telegram_consumer_owner": SIGNAL_DEV_MODEL,
            "be_consumer_connected": False,
            "be_consumer_owner": None,
        },
    )
    assert feed["paper_consumer_connected"] is True
    assert feed["paper_consumer_owner"] == SIGNAL_DEV_MODEL
    assert feed["telegram_consumer_connected"] is True
    assert feed["be_consumer_connected"] is False
    ok, failures = validate_ready_feed(feed)
    assert ok, failures


def test_untrusted_connection_state_is_ignored():
    feed = build_ready_feed(
        _state(),
        consumer_state={
            "model": "WRONG",
            "ready_owner": READY_OWNER,
            "paper_consumer_connected": True,
            "paper_consumer_owner": "LEGACY",
        },
    )
    assert feed["paper_consumer_connected"] is False
    assert feed["paper_consumer_owner"] is None


def test_wrong_paper_owner_fails_closed():
    feed = build_ready_feed(
        _state(),
        consumer_state={
            "model": "SPOT_V4_PHASE9_CONSUMER_CUTOVER_V1",
            "ready_owner": READY_OWNER,
            "paper_consumer_connected": True,
            "paper_consumer_owner": "LEGACY_SIGNAL_DEV",
        },
    )
    ok, failures = validate_ready_feed(feed)
    assert not ok
    assert "PAPER_CONSUMER_OWNER_MISMATCH" in failures


def test_new_units_use_only_canonical_owners(repo_root: Path):
    bs = (repo_root / "deploy" / "spot-v4-unified-bs-v1.service").read_text()
    paper = (
        repo_root
        / "deploy"
        / "spot-v4-canonical-signal-dev-paper-v1.service"
    ).read_text()
    assert "spot_v4_strategy_matrix_shadow_v1.py" in bs
    assert "spot_v4_canonical_signal_dev_paper_v1.py" in paper
    assert "fresh_rotation_signal_dev_v1.py" not in paper
    assert "spot_v4_multi_strategy_paper_telegram" not in paper


def run_all(repo_root: Path):
    test_connected_consumer_metadata_is_explicit()
    test_untrusted_connection_state_is_ignored()
    test_wrong_paper_owner_fails_closed()
    test_new_units_use_only_canonical_owners(repo_root)


if __name__ == "__main__":
    run_all(Path(__file__).resolve().parents[1])
    print("PHASE9C_CONSUMER_CONNECTION_TESTS=4/4 PASS")
