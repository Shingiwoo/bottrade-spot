from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUTOVER = ROOT / "deploy" / "fastapi_lifespan_v1" / "cutover.sh"
GUARD = ROOT / "deploy" / "fastapi_lifespan_v1" / "provenance_guard.py"


def _text() -> str:
    return CUTOVER.read_text(encoding="utf-8")


def test_lifespan_cutover_is_root_exact_sha_and_git_first() -> None:
    text = _text()
    assert "ROOT_REQUIRED" in text
    assert "EXACT_GIT_SHA_REQUIRED" in text
    assert "SOURCE_HEAD_MISMATCH" in text
    assert "--scope-tree spot_v4_web" in text
    assert "CUTOVER_SCRIPT_EXACT_SHA=PASS" in text
    assert GUARD.exists()


def test_lifespan_cutover_blocks_deprecated_event_wiring() -> None:
    text = _text()
    assert "FASTAPI_ON_EVENT_DECORATORS=0" in text
    assert "FASTAPI_LIFESPAN_PREFLIGHT=PASS" in text
    assert "-W error::DeprecationWarning" in text
    assert 'lifespan=_app_lifespan' in text
    assert '@app.on_event("startup")' in text
    assert '@app.on_event("shutdown")' in text


def test_lifespan_cutover_requires_natural_observer_after_restart() -> None:
    text = _text()
    assert "FOCUSED_OBSERVER_POST_LIFESPAN_CYCLE=PASS" in text
    assert "WOF4_DEMAND_POST_LIFESPAN=PASS" in text
    assert "FASTAPI_LIFESPAN_HTTP_ACCEPTANCE=PASS" in text
    assert "FASTAPI_ON_EVENT_DEPRECATION_WARNING=0" in text


def test_lifespan_cutover_preserves_trading_authority_boundaries() -> None:
    text = _text()
    for marker in (
        "READY_CHANGE=NO",
        "PAPER_CHANGE=NO",
        "CANONICAL_TELEGRAM_CHANGE=NO",
        "BE_CHANGE=NO",
        "LIVE_ORDER_CHANGE=NO",
        "NEW_SCHEDULER=NO",
        "NEW_MARKET_COLLECTOR=NO",
        "BE_TIMERS_ENABLED=0",
    ):
        assert marker in text


def test_lifespan_cutover_has_automatic_rollback_and_final_status() -> None:
    text = _text()
    assert "AUTO ROLLBACK" in text
    assert "FAIL_FASTAPI_LIFESPAN_V1_ROLLED_BACK" in text
    assert "ROLLBACK_FASTAPI_LIFESPAN_V1=PASS" in text
    assert "FINAL_STATUS=PASS_FASTAPI_LIFESPAN_V1_EXACT_SHA_CUTOVER" in text
