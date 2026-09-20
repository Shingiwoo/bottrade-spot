from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVICE = ROOT / "ops/systemd/spot-v4-research-feed-v2.service"
TIMER = ROOT / "ops/systemd/spot-v4-research-feed-v2.timer"
DEPLOY = ROOT / "scripts/deploy_spot_v4_research_feed_v2_publisher.sh"

STABLE_FEED = "/mnt/spot/research/contracts/spot_v4_research_signal_feed_v2.json"
CUTOVER = "2026-09-09T05:52:09.803520Z"


def test_publisher_service_is_bs_owned_network_isolated_and_orderless() -> None:
    text = SERVICE.read_text(encoding="utf-8")
    assert "spot_v4_research_signal_feed_v2.py" in text
    assert STABLE_FEED in text
    assert "EnvironmentFile=/mnt/spot/research/publisher/source.env" in text
    assert "PrivateNetwork=true" in text
    assert "RestrictAddressFamilies=AF_UNIX" in text
    assert "ProtectSystem=strict" in text
    assert "ReadWritePaths=/mnt/spot/research/contracts" in text
    for forbidden in (
        "bottrade-execute",
        "/data/binance",
        "api.binance",
        "/api/v3/order",
        "LIVE_TRADING=true",
        "ready_feed.json",
        "spot_paper_signal_research_v1.json",
    ):
        assert forbidden not in text


def test_publisher_timer_is_independent_one_minute_nonpersistent() -> None:
    text = TIMER.read_text(encoding="utf-8")
    assert "OnCalendar=*-*-* *:*:35" in text
    assert "Persistent=false" in text
    assert "Unit=spot-v4-research-feed-v2.service" in text
    assert "WantedBy=timers.target" in text


def test_deploy_is_exact_sha_keeps_cutover_and_does_not_mutate_strategy_provenance() -> None:
    text = DEPLOY.read_text(encoding="utf-8")
    assert 'HEAD="$(git -C "$ROOT" rev-parse HEAD)"' in text
    assert "EXACT_SHA_MISMATCH" in text
    assert CUTOVER in text
    assert 'CONTRACTS="$BASE/contracts"' in text
    assert "spot_v4_research_signal_feed_v2.json" in text
    assert "SAHARA_EXACTLY_ONCE" in text
    assert "systemctl enable --now spot-v4-research-feed-v2.timer" in text
    assert "SOURCE_GIT_SHA" not in text
    for invariant in (
        "STRATEGY_CHANGE=NO",
        "READY_MUTATION=NO",
        "CANONICAL_READY_MUTATION=NO",
        "BINANCE_API_CALL=NO",
        "ORDER_ACTIVATION=NO",
        "LIVE_ORDER_CHANGE=NO",
        "FUTURES_CHANGE=NO",
    ):
        assert invariant in text
