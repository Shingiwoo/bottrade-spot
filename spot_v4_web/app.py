from contextlib import asynccontextmanager
from copy import deepcopy
from functools import lru_cache
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import json
import math
import os
from pathlib import Path
import threading
import time

from fastapi import Body, FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware

from .web_access import (
    PAGES as WEB_PAGES, authenticated as web_authenticated,
    private_path as web_private_path, is_html_asset as web_is_html_asset,
    deny_private as web_deny_private, render_page as web_render_page,
    noindex_headers as web_noindex_headers, login_html as web_login_html,
    verify_password as web_verify_password, issue_session as web_issue_session,
    safe_next as web_safe_next, blocked_by_rate_limit as web_rate_limited,
    record_failure as web_record_failure, reset_failures as web_reset_failures,
    COOKIE as WEB_PRIVATE_COOKIE, SESSION_SECONDS as WEB_SESSION_SECONDS,
)
from urllib.parse import urlsplit
from .cr_live_rs_observation_v1 import project_ui_rs
from .cr_data_freshness_v1 import project_quality
from .adapter import Unavailable, snapshot, _canonical_snapshot_paths
from .last_completed_cache import load_completed_snapshot, save_completed_snapshot
from .performance_daily import MODEL as DAILY_PERFORMANCE_MODEL, DailyDateError, validate_wib_date, build_daily_report
from .performance_accounting import MODEL as PAPER_ACCOUNTING_MODEL, AccountingQueryError, build_accounting_report
from .macro_roadmap import build_macro_roadmap, MacroRoadmapUnavailable
from .research_adapter import Unavailable as ResearchUnavailable, snapshot as research_snapshot
from .multi_strategy_panel import MODEL as MULTI_STRATEGY_PANEL_MODEL, build_multi_strategy_panel
from .snr_alerts_panel import MODEL as SNR_ALERTS_PANEL_MODEL, build_snr_alerts_panel
from .snr_watchlist import (
    WatchlistError as SnrWatchlistError,
    read_watchlist as read_snr_watchlist,
    update_watchlist as update_snr_watchlist,
)
from .sonar_notification_filter import (
    FILTER_MODEL as SONAR_NOTIFICATION_FILTER_MODEL,
    build_notification_filter as build_sonar_notification_filter,
)
from .evidence_registry import MODEL as EVIDENCE_MODEL, snapshot as evidence_snapshot
from .market_stream import MARKET_MOVER_STREAM
from .chart_data import ChartDataError, SPOT_KLINE_CACHE
from .resistance_break import build_resistance_break, drop_unclosed_candles
from .quick_radar_v2_shadow import (
    QuickRadarUnavailable,
    build_dual_radar,
    fetch_eth_btc_klines,
)
from .alert_data import AlertPriceError, SPOT_ALERT_PRICE_CACHE
from .custom_signal_store import (
    CustomSignalValidationError,
    enqueue as enqueue_custom_signal,
    feed as custom_signal_feed,
)
from .custom_focused_handoff_v1 import (
    ManualHandoffError,
    current_btc_watch_gate,
    handoff_candidates,
    link_manual_position,
    read_manual_links,
)
from .focused_position_store import (
    FocusedPositionStore,
    FocusedPositionStoreError,
    FocusedPositionValidationError,
)
from .focused_position_adapter import FocusedPositionEvidenceAdapter
from .focused_position_observer import (
    observe_once as focused_observe_once,
    project_shadow_packet,
    read_compact_snapshot,
)
from .focused_position_detail import (
    FocusedPositionDetailError,
    build_focused_position_detail,
)
from .focused_position_events import (
    focused_live_alert_feed,
    merge_live_alert_rows,
    record_material_events,
)

STATIC = Path(__file__).parent / "static"
RESEARCH = Path(os.environ.get("BS_PRESENTATION_RESEARCH_ROOT",
                             "/home/coin_screener_v4_0_0_rc1_1/research"))
DISCOVERY = Path(os.environ.get("BS_PRESENTATION_DISCOVERY_FILE",
                              "/home/market-intelligence-research/fresh_rotation_top10_latest.json"))
CUSTOM_SIGNAL_ROOT = Path(os.environ.get(
    "SPOT_V4_CUSTOM_SIGNAL_ROOT",
    str(RESEARCH / "spot_v4_custom_signal_v1"),
))
FOCUSED_POSITION_ROOT = Path(os.environ.get(
    "SPOT_V4_FOCUSED_POSITION_ROOT",
    str(RESEARCH / "spot_v4_focused_position_intelligence_v1"),
))
FOCUSED_INTELLIGENCE_SNAPSHOT = FOCUSED_POSITION_ROOT / "intelligence_latest.json"
FOCUSED_EVENT_PROJECTION = FOCUSED_POSITION_ROOT / "live_alert_events.json"
FOCUSED_MI_DEMAND = Path(os.environ.get(
    "SPOT_V4_FOCUSED_MI_DEMAND_FILE",
    str(FOCUSED_POSITION_ROOT / "mi_demand_latest.json"),
))
FOCUSED_OBSERVER_SECONDS = max(
    30,
    min(
        300,
        int(os.environ.get("SPOT_V4_FOCUSED_OBSERVER_SECONDS", "60")),
    ),
)
ACCOUNT_PERFORMANCE_ARTIFACT = Path(os.environ.get(
    "BS_ACCOUNT_PERFORMANCE_FILE",
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_binance_account_performance_v1/latest.json",
))
ACCOUNT_PERFORMANCE_V2_ARTIFACT = Path(os.environ.get(
    "BS_ACCOUNT_PERFORMANCE_V2_FILE",
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_binance_account_performance_v2/latest.json",
))
ACCOUNT_PERFORMANCE_V2_ENABLED = os.environ.get(
    "BS_ACCOUNT_PERFORMANCE_V2_ENABLED", "0"
).strip().lower() in {"1", "true", "yes", "on"}

CAPITAL_ROTATION_ROOT = Path(os.environ.get(
    "SPOT_V4_CAPITAL_ROTATION_ROOT",
    str(RESEARCH / "spot_v4_capital_rotation_v1"),
))
CAPITAL_ROTATION_REPLAY_ROOT = Path(os.environ.get(
    "SPOT_V4_CAPITAL_ROTATION_REPLAY_ROOT",
    "/mnt/bottrade-data/market/binance/spot/capital_rotation_v1/replay",
))

TRANSIENT_SNAPSHOT_REASON = "CONSUMER_SNAPSHOT_IN_PROGRESS"
TRANSIENT_SNAPSHOT_ATTEMPTS = 10
TRANSIENT_SNAPSHOT_DELAY_SECONDS = 2.0
SNAPSHOT_COMMIT_GRACE_SECONDS = 600
SNAPSHOT_CHANGED_DURING_READ_REASON = "PRODUCER_SNAPSHOT_CHANGED_DURING_READ"
CANONICAL_CYCLE_IN_PROGRESS_REASON = "CANONICAL_CYCLE_IN_PROGRESS"


@asynccontextmanager
async def _app_lifespan(_app: FastAPI):
    _start_focused_position_observer()
    try:
        yield
    finally:
        _stop_focused_position_observer()


app = FastAPI(
    title="Unified BS presentation",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=_app_lifespan,
)
app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=5)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.middleware("http")
async def response_headers(request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path in ("/static/macro.js", "/static/macro-summary-modal.js"):
        # These JavaScript modules are updated with every Macro UI release.
        # A stale immutable cache previously hid published PMI values even
        # when /api/v3/macro-roadmap already contained the correct data.
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    elif path.startswith("/static/"):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    elif path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    else:
        response.headers["Cache-Control"] = "no-cache"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.middleware("http")
async def web_private_access_and_navigation(request: Request, call_next):
    """Global presentation boundary, independent of signal and paper authority."""
    path = request.url.path
    if path == "/robots.txt":
        response = PlainTextResponse("User-agent: *\nDisallow: /\n", media_type="text/plain")
    elif web_is_html_asset(path):
        # Never let StaticFiles bypass the private HTML route gate.
        response = JSONResponse(status_code=404, content={"detail": "Not found"})
    elif ((web_private_path(path) or (path.startswith("/api/") and request.method not in {"GET", "HEAD", "OPTIONS"}
           and not (path == "/api/snr-alerts/watchlist" and request.method == "POST")))
          and not web_authenticated(request)):
        response = web_deny_private(request)
    elif request.method in {"GET", "HEAD"} and path in WEB_PAGES:
        # The same server-generated menu is used by every page.
        source = (STATIC / WEB_PAGES[path]).read_text(encoding="utf-8")
        response = HTMLResponse(web_render_page(source, path))
    else:
        response = await call_next(request)
    response = web_noindex_headers(response, path)
    if path in ("/", "/macro") and request.method in {"GET", "HEAD"}:
        # The navigation middleware serves these HTML pages directly, bypassing
        # the inner response_headers middleware. Keep the entry page fresh so
        # browsers discover the latest SHA-versioned Macro JS asset URLs.
        response.headers["Cache-Control"] = "private, no-store, max-age=0"
        response.headers["Pragma"] = "no-cache"
    return response


@app.get("/private/login")
def private_login_page():
    return HTMLResponse(web_login_html())


@app.post("/private/login")
async def private_login_action(request: Request):
    """Password stays on the VPS; only a signed HTTP-only cookie reaches the browser."""
    origin = request.headers.get("origin")
    if origin:
        parts = urlsplit(origin)
        if parts.scheme not in ("http", "https") or parts.netloc != request.headers.get("host"):
            return JSONResponse(status_code=403, content={"detail": "Origin rejected"})
    client_id = request.headers.get("cf-connecting-ip") if request.client and request.client.host in ("127.0.0.1", "::1") else None
    client_id = client_id or (request.client.host if request.client else "unknown")
    if web_rate_limited(client_id):
        return JSONResponse(status_code=429, content={"detail": "Try again later"})
    body = await request.body()
    if len(body) > 4096:
        return JSONResponse(status_code=413, content={"detail": "Invalid input"})
    try:
        payload = json.loads(body)
        password = payload.get("password", "")
    except (ValueError, AttributeError, TypeError):
        password = ""
        payload = {}
    if not web_verify_password(password):
        web_record_failure(client_id)
        return JSONResponse(status_code=401, content={"detail": "Invalid password"})
    session = web_issue_session()
    if not session:
        return JSONResponse(status_code=503, content={"detail": "Private access not configured"})
    web_reset_failures(client_id)
    response = JSONResponse({"ok": True, "redirect": web_safe_next(payload.get("next"))})
    response.set_cookie(
        WEB_PRIVATE_COOKIE, session, max_age=WEB_SESSION_SECONDS,
        httponly=True, secure=os.environ.get("BS_WEB_SECURE_COOKIES", "1") != "0",
        samesite="strict", path="/",
    )
    return response


@app.post("/private/logout")
async def private_logout_action(request: Request):
    origin = request.headers.get("origin")
    if origin and (urlsplit(origin).netloc != request.headers.get("host")):
        return JSONResponse(status_code=403, content={"detail": "Origin rejected"})
    response = JSONResponse({"ok": True})
    response.delete_cookie(WEB_PRIVATE_COOKIE, path="/")
    return response


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/macro")
def macro_forecast_page():
    """Standalone BS weekly forecast / official actual / correction view."""
    return FileResponse(STATIC / "macro.html")


@app.get("/api/v3/macro-roadmap")
def macro_roadmap_view():
    try:
        return build_macro_roadmap(RESEARCH)
    except (MacroRoadmapUnavailable, OSError, TypeError, ValueError):
        return JSONResponse(status_code=503, content={
            "model": "SPOT_V4_MACRO_ROADMAP_PRESENTATION_V1",
            "status": "UNAVAILABLE",
            "reason": "MACRO_PRESENTATION_SOURCE_INVALID",
            "baseline": None, "events": [], "daily_paths": [],
            "revision": None, "revision_status": "NONE",
            "decision_authority": "NONE", "ready_effect": "NONE",
            "execution_effect": "NONE", "presentation_only": True,
        })


@app.get("/candidate")
def candidate_workspace():
    return FileResponse(STATIC / "candidate.html")


@app.get("/performance")
def performance():
    return FileResponse(STATIC / "performance.html")


@app.get("/account")
def account_performance_page():
    return FileResponse(STATIC / "account.html")


@app.get("/observation")
def observation():
    return FileResponse(STATIC / "observation.html")


@app.get("/sonar")
def sonar():
    return FileResponse(STATIC / "sonar.html")


@app.get("/research")
def research():
    return FileResponse(STATIC / "research.html")


@app.get("/capital-rotation")
def capital_rotation():
    return FileResponse(STATIC / "capital-rotation.html")


@app.get("/sonar-v2")
def sonar_v2():
    return FileResponse(STATIC / "live-v2.html")


@app.get("/multi-strategy")
def multi_strategy_page():
    return FileResponse(STATIC / "multi-strategy.html")


@app.get("/api/multi-strategy/summary")
def multi_strategy_summary():
    """Read-only multi-strategy paper panel feed. No trading side effects."""
    try:
        return build_multi_strategy_panel()
    except Exception as exc:  # fail-safe: the panel must still render
        return JSONResponse(content={
            "model": MULTI_STRATEGY_PANEL_MODEL,
            "status": "ERROR",
            "read_only": True,
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "warnings": [f"Gagal membaca sumber multi-strategy: {type(exc).__name__}"],
            "totals": {"initial_capital_usd": 0.0, "equity_usd": 0.0, "net_pnl_usd": 0.0, "net_pnl_pct": 0.0, "active_positions": 0, "closed_trades": 0},
            "strategies": [], "monthly_evaluation": [], "open_positions": [], "recent_trades": [],
        })


@app.get("/snr-alerts")
def snr_alerts_page():
    return FileResponse(STATIC / "snr-alerts.html")


@app.get("/api/snr-alerts/summary")
def snr_alerts_summary():
    """Read-only Smarter SnR alerts panel feed. No trading side effects."""
    try:
        return build_snr_alerts_panel()
    except Exception as exc:  # fail-safe: the panel must still render
        return JSONResponse(content={
            "model": SNR_ALERTS_PANEL_MODEL,
            "status": "ERROR",
            "read_only": True,
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "warnings": [f"Gagal membaca sumber SnR alerts: {type(exc).__name__}"],
            "fixed_symbols": [],
            "config_symbols": [],
            "watchlist_max_symbols": 20,
            "watchlist_min_symbols": 1,
            "extra_tracking_symbols": [],
            "symbols": [],
            "timeframes": ["15m", "1h", "4h", "1d"],
            "thresholds": {"profit_pct": 3.0, "false_pct": 2.0, "max_bars": 24},
            "stats": {"overall": {}, "by_direction": {}, "by_timeframe": {}},
            "alerts": [],
            "last_cycle": {},
        })


@app.get("/api/snr-alerts/watchlist")
def snr_alerts_watchlist():
    """Read the SnR research notifier symbol watchlist."""
    return read_snr_watchlist()


@app.post("/api/snr-alerts/watchlist")
async def snr_alerts_watchlist_update(request: Request, body: dict[str, object] = Body(...)):
    """Add or remove one coin from the SnR research watchlist (max 20)."""
    if not _same_origin_manual_action(request):
        return JSONResponse(status_code=403, content={
            "status": "REJECTED",
            "detail": "SAME_ORIGIN_REQUIRED",
            "code": "SAME_ORIGIN_REQUIRED",
            "message": "Permintaan harus dari halaman yang sama.",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        })
    try:
        return update_snr_watchlist(body.get("action"), body.get("symbol"))
    except SnrWatchlistError as exc:
        return JSONResponse(status_code=exc.status_code, content={
            "status": "REJECTED",
            "code": exc.code,
            "message": exc.message,
            "detail": exc.message,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        })
    except OSError as exc:
        return JSONResponse(status_code=503, content={
            "status": "REJECTED",
            "code": "WRITE_FAILED",
            "message": "Daftar koin gagal disimpan.",
            "detail": type(exc).__name__,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        })


@app.get("/api/v2/quick-radar")
def quick_radar_v2_shadow(symbols: str = ""):
    """Read-only P8 dual radar. Not a READY, PAPER or execution producer."""
    model = "SPOT_V4_WEB_QUICK_RADAR_V2_SHADOW"
    try:
        # Use the same canonical research root as the live snapshot; in
        # S8 read-only mode the legacy RESEARCH root is stale (Oct 2026).
        research_root, _paper_root, _discovery = _canonical_snapshot_paths(
            RESEARCH, DISCOVERY)
        return build_dual_radar(
            symbols, SPOT_KLINE_CACHE,
            eth_btc_fetcher=fetch_eth_btc_klines,
            market_context_path=research_root / "spot_v4_unified_market_context_v1/latest.json")
    except QuickRadarUnavailable as exc:
        return JSONResponse(status_code=400, content={
            "model": model, "ui": {"status": "INVALID_INPUT",
                "decision_authority": "NONE", "execution_effect": "NONE",
                "presentation_only": True, "can_buy": False},
            "detail": str(exc), "candidates": []})
    except (ChartDataError, OSError, ValueError, TypeError, TimeoutError, KeyError):
        return JSONResponse(status_code=503, content={
            "model": model, "ui": {"status": "UNAVAILABLE",
                "decision_authority": "NONE", "execution_effect": "NONE",
                "presentation_only": True, "can_buy": False},
            "detail": "SPOT_PUBLIC_MARKET_DATA_UNAVAILABLE", "candidates": []})


@app.get("/live-v2")
def live_v2():
    return FileResponse(STATIC / "live-v2.html")


def _snapshot_with_transient_retry():
    last_exc = None
    for attempt in range(TRANSIENT_SNAPSHOT_ATTEMPTS):
        try:
            return snapshot(RESEARCH, DISCOVERY)
        except Unavailable as exc:
            last_exc = exc
            if str(exc) != TRANSIENT_SNAPSHOT_REASON:
                raise
            if attempt >= TRANSIENT_SNAPSHOT_ATTEMPTS - 1:
                raise
            time.sleep(TRANSIENT_SNAPSHOT_DELAY_SECONDS)
    raise last_exc or Unavailable(TRANSIENT_SNAPSHOT_REASON)


_SNAPSHOT_CACHE_LOCK = threading.Lock()
_SNAPSHOT_CACHE = {"fingerprint": None, "value": None}


def _stat_token(path: Path):
    try:
        stat = path.stat()
        return stat.st_mtime_ns, stat.st_size
    except OSError:
        return -1, -1


def _producer_fingerprint():
    primary, paper_root, discovery = _canonical_snapshot_paths(RESEARCH, DISCOVERY)
    ready_root = primary / "spot_v4_canonical_bs_plan_ready_v1"
    paths = (
        primary / "spot_v4_bs_pure_discovery_refresh_v1/latest.json",
        primary / "spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json",
        primary / "spot_v4_fast_strength_ingress_v1/latest.json",
        primary / "spot_v4_unified_opportunity_v1/latest.json",
        ready_root / "latest.json",
        ready_root / "ready_feed.json",
        paper_root / "latest_status.json",
        paper_root / "fast_admission_lifecycle.json",
        paper_root / "fast_ready_pending_decision.json",
        paper_root / "activation.json",
        paper_root / "telegram/public_signal_ids_v1.json",
        paper_root / "signals",
        primary / "spot_v4_bs_fresh_rotation_refresh_v1/latest_summary.json",
        primary / "spot_v4_unified_invalidation_research_v1/latest.json",
        primary / "spot_v4_unified_generation_requalification_v1/latest.json",
        primary / "spot_v4_final_entry_policy_v1/latest.json",
        primary / "spot_v4_unified_final_qualification_v1/latest.json",
        primary / "spot_v4_final_target_exit_plan_v1/latest.json",
        primary / "spot_v4_blocker_taxonomy_research_v1/latest.json",
        discovery,
    )
    return tuple(_stat_token(path) for path in paths)


def _canonical_cycle_coherence_state():
    """Detect a partially published Unified BS cycle without mutating state.

    Discovery inputs can advance before M08. Once M08 advances, the downstream
    authority-bearing projections must catch up to that exact boundary before
    presentation commits a new producer fingerprint.
    """
    primary, _paper_root, _discovery = _canonical_snapshot_paths(RESEARCH, DISCOVERY)
    specs = {
        "PURE": (
            primary / "spot_v4_bs_pure_discovery_refresh_v1/latest.json",
            ("observed_at",),
        ),
        "FRESH": (
            primary / "spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json",
            ("metadata", "captured_at_utc"),
        ),
        "FAST": (
            primary / "spot_v4_fast_strength_ingress_v1/latest.json",
            ("evaluated_at",),
        ),
        "M08": (
            primary / "spot_v4_unified_opportunity_v1/latest.json",
            ("evaluated_at",),
        ),
        "M10": (
            primary / "spot_v4_unified_invalidation_research_v1/latest.json",
            ("evaluated_at",),
        ),
        "M14": (
            primary / "spot_v4_unified_generation_requalification_v1/latest.json",
            ("evaluated_at",),
        ),
        "M18": (
            primary / "spot_v4_final_entry_policy_v1/latest.json",
            ("evaluated_at",),
        ),
        "M19": (
            primary / "spot_v4_unified_final_qualification_v1/latest.json",
            ("evaluated_at",),
        ),
        "M21": (
            primary / "spot_v4_canonical_bs_plan_ready_v1/ready_feed.json",
            ("evaluated_at",),
        ),
    }
    stamps = {}
    for name, (path, keys) in specs.items():
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
            raw = value
            for key in keys:
                raw = raw.get(key) if isinstance(raw, dict) else None
            stamp = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                return None
            stamps[name] = stamp.astimezone(timezone.utc)
        except (OSError, ValueError, TypeError):
            return None

    discovery_boundary = max(stamps["PURE"], stamps["FRESH"], stamps["FAST"])
    m08 = stamps["M08"]
    upstream_ahead = m08 < discovery_boundary
    lagging = [
        name
        for name in ("M10", "M14", "M18", "M19", "M21")
        if stamps[name] < m08
    ]
    blockers = (["M08"] if upstream_ahead else []) + lagging
    return {
        "coherent": not blockers,
        "discovery_boundary": discovery_boundary.isoformat().replace("+00:00", "Z"),
        "anchor": m08.isoformat().replace("+00:00", "Z"),
        "lagging": blockers,
        "timestamps": {
            name: stamp.isoformat().replace("+00:00", "Z")
            for name, stamp in stamps.items()
        },
    }


def _snapshot_source_age_seconds(value, *, now=None):
    if not isinstance(value, dict):
        return None
    ui = value.get("ui")
    if not isinstance(ui, dict):
        return None
    raw = ui.get("source_evaluated_at")
    if not raw:
        return None
    try:
        source_at = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if source_at.tzinfo is None:
        return None
    current = now or datetime.now(timezone.utc)
    return (current - source_at.astimezone(timezone.utc)).total_seconds()


def _last_completed_snapshot_during_update(cached, reason, *, now=None):
    value = cached.get("value") if isinstance(cached, dict) else None
    age_seconds = _snapshot_source_age_seconds(value, now=now)
    if age_seconds is None or age_seconds < -60:
        return None
    if age_seconds > SNAPSHOT_COMMIT_GRACE_SECONDS:
        return None

    result = deepcopy(value)
    ui = dict(result.get("ui") or {})
    ui.update({
        "status": "UPDATING",
        "message": (
            "Canonical producer sedang memperbarui generation; "
            "menampilkan last completed canonical snapshot sementara."
        ),
        "canonical_update_in_progress": True,
        "presentation_snapshot_mode": "LAST_COMPLETED_CANONICAL",
        "update_reason": str(reason),
        "last_completed_snapshot_age_seconds": round(max(0.0, age_seconds), 3),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
    })
    result["ui"] = ui
    return result


def _disk_completed_during_update(reason):
    # Disk recovery is reserved for a demonstrably transient producer cycle;
    # a schema/identity validation failure is not an updating generation.
    if not (
        str(reason).startswith(CANONICAL_CYCLE_IN_PROGRESS_REASON)
        or str(reason) == SNAPSHOT_CHANGED_DURING_READ_REASON
        or str(reason) == TRANSIENT_SNAPSHOT_REASON
    ):
        return None
    # Only a previous validated FRESH Web projection from this canonical root
    # can be re-presented as UPDATING. Never infer coherence from disk.
    try:
        primary, _paper_root, _discovery = _canonical_snapshot_paths(RESEARCH, DISCOVERY)
        recovered = load_completed_snapshot(primary)
        if recovered is not None:
            return _last_completed_snapshot_during_update({"value": recovered}, reason)
    except (Unavailable, OSError, TypeError, ValueError):
        pass
    return None


_SNAPSHOT_DISK_PERSIST_LOCK = threading.Lock()
_SNAPSHOT_DISK_PERSIST_STATE = {
    "saved_token": None,
    "attempt_token": None,
    "next_retry_at": 0.0,
}


def _persist_completed_web_snapshot(value, fingerprint):
    """Retry a missed completed-snapshot disk write on cache hits, at most
    once per 5 seconds for an identical producer fingerprint.

    No producer/READY/PAPER writes. Never persist an UPDATING or stale
    snapshot, and never turn a disk failure into an API error.
    """
    if not os.environ.get("BS_PRESENTATION_LAST_COMPLETED_SNAPSHOT_FILE"):
        return
    ui = value.get("ui") if isinstance(value, dict) else None
    if not isinstance(ui, dict) or ui.get("status") != "FRESH":
        return
    try:
        primary, _paper_root, _discovery = _canonical_snapshot_paths(RESEARCH, DISCOVERY)
        token = (fingerprint, str(primary))
        with _SNAPSHOT_DISK_PERSIST_LOCK:
            state = _SNAPSHOT_DISK_PERSIST_STATE
            if state["saved_token"] == token:
                return
            now = time.monotonic()
            if state["attempt_token"] == token and now < state["next_retry_at"]:
                return
            state["attempt_token"] = token
            state["next_retry_at"] = now + 5.0
            persisted = deepcopy(value)
            persisted_ui = dict(persisted.get("ui") or {})
            persisted_ui["presentation_only"] = True
            persisted["ui"] = persisted_ui
            if save_completed_snapshot(primary, persisted):
                state["saved_token"] = token
    except (Unavailable, OSError, TypeError, ValueError):
        return


def _snapshot_cached():
    fingerprint = _producer_fingerprint()
    cached = _SNAPSHOT_CACHE
    if cached["value"] is not None and cached["fingerprint"] == fingerprint:
        _persist_completed_web_snapshot(cached["value"], fingerprint)
        return cached["value"]

    with _SNAPSHOT_CACHE_LOCK:
        fingerprint = _producer_fingerprint()
        if cached["value"] is not None and cached["fingerprint"] == fingerprint:
            _persist_completed_web_snapshot(cached["value"], fingerprint)
            return cached["value"]

        coherence = _canonical_cycle_coherence_state()
        if (coherence is None
                and os.environ.get("BS_PRESENTATION_S8_CANONICAL_READ_ONLY") == "READ_ONLY"):
            # In the active S8 mode, missing/unreadable producer evidence
            # must not silently count as a coherent cycle.
            reason = "CANONICAL_CYCLE_EVIDENCE_UNAVAILABLE"
            if cached["value"] is not None and cached["fingerprint"] != fingerprint:
                stable = _last_completed_snapshot_during_update(cached, reason)
                if stable is not None:
                    return stable
            raise Unavailable(reason)
        if isinstance(coherence, dict) and coherence.get("coherent") is False:
            reason = CANONICAL_CYCLE_IN_PROGRESS_REASON + ":" + ",".join(coherence.get("lagging") or [])
            if cached["value"] is not None and cached["fingerprint"] != fingerprint:
                stable = _last_completed_snapshot_during_update(cached, reason)
                if stable is not None:
                    return stable
            # On a cold Web process, a short producer commit race may resolve
            # immediately. Retry the coherence read once before failing closed.
            # Never read partial artifacts or extend the last-completed TTL.
            if cached["value"] is None:
                time.sleep(0.25)
                coherence = _canonical_cycle_coherence_state()
                if not isinstance(coherence, dict) or coherence.get("coherent") is False:
                    stable = _disk_completed_during_update(reason)
                    if stable is not None:
                        return stable
                    raise Unavailable(CANONICAL_CYCLE_IN_PROGRESS_REASON)
                fingerprint = _producer_fingerprint()
            else:
                raise Unavailable(CANONICAL_CYCLE_IN_PROGRESS_REASON)

        try:
            value = _snapshot_with_transient_retry()
        except (Unavailable, KeyError, TypeError, ValueError) as exc:
            if isinstance(exc, Unavailable):
                reason = str(exc)
            else:
                reason = f"SOURCE_SCHEMA_INVALID:{type(exc).__name__}"
            if cached["value"] is not None and cached["fingerprint"] != fingerprint:
                stable = _last_completed_snapshot_during_update(cached, reason)
                if stable is not None:
                    return stable
            if cached["value"] is None:
                stable = _disk_completed_during_update(reason)
                if stable is not None:
                    return stable
            raise

        completed_fingerprint = _producer_fingerprint()
        if completed_fingerprint != fingerprint:
            if cached["value"] is not None and cached["fingerprint"] != completed_fingerprint:
                stable = _last_completed_snapshot_during_update(
                    cached, SNAPSHOT_CHANGED_DURING_READ_REASON
                )
                if stable is not None:
                    return stable
            if cached["value"] is None:
                stable = _disk_completed_during_update(SNAPSHOT_CHANGED_DURING_READ_REASON)
                if stable is not None:
                    return stable
            raise Unavailable(SNAPSHOT_CHANGED_DURING_READ_REASON)

        cached["fingerprint"] = completed_fingerprint
        cached["value"] = value
        _persist_completed_web_snapshot(value, completed_fingerprint)
        return value




_SONAR_CACHE_LOCK = threading.Lock()
_SONAR_CACHE = {
    "fingerprint": None,
    "latest": None,
    "forward_legacy": None,
    "forward_v2": None,
    "decision_forward_summary": None,
}


SONAR_RECENT_STRONG_WINDOW_HOURS = 24
SONAR_RECENT_STRONG_MIN_SCORE = 44
SONAR_RECENT_STRONG_DEFAULT_LIMIT = 12
SONAR_RECENT_STRONG_MAX_LIMIT = 30
SONAR_RECENT_CACHE_TTL_SECONDS = 60.0
_SONAR_RECENT_CACHE_LOCK = threading.Lock()
_SONAR_RECENT_CACHE = {
    "fingerprint": None,
    "expires_at": 0.0,
    "rows": None,
    "by_symbol": None,
    "source_evaluated_at": None,
}

_SONAR_LATEST_ONLY_LOCK = threading.Lock()
_SONAR_LATEST_ONLY_CACHE = {"fingerprint": None, "value": None}


def _sonar_latest_only_cached():
    path = RESEARCH / "spot_v4_unified_attention_sonar_v1" / "latest.json"
    fingerprint = _stat_token(path)
    cached = _SONAR_LATEST_ONLY_CACHE
    if cached["value"] is not None and cached["fingerprint"] == fingerprint:
        return cached["value"]
    with _SONAR_LATEST_ONLY_LOCK:
        fingerprint = _stat_token(path)
        if cached["value"] is not None and cached["fingerprint"] == fingerprint:
            return cached["value"]
        value = _load_json_file(path)
        if value.get("model") != "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1":
            raise ValueError("SONAR_MODEL_INVALID")
        cached["fingerprint"] = fingerprint
        cached["value"] = value
        return value


def _parse_utc(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _sonar_state_rank(value):
    return {
        "NORMAL": 0,
        "WATCH": 1,
        "BUILDING": 2,
        "ARMED": 3,
        "IGNITION": 4,
    }.get(str(value or "").upper(), -1)


def _build_recent_sonar_peaks(pulse_events_path: Path, current_rows, *, now_utc=None, window_hours=24):
    now_utc = now_utc or datetime.now(timezone.utc)
    cutoff = now_utc - timedelta(hours=max(1, int(window_hours or 24)))
    peaks = {}

    if pulse_events_path.is_file():
        with pulse_events_path.open("r", encoding="utf-8", errors="replace") as handle:
            for raw in handle:
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    event = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                observed_at = _parse_utc(event.get("observed_at"))
                if observed_at is None or observed_at < cutoff:
                    continue
                symbol = str(event.get("symbol") or "").upper()
                if not symbol:
                    continue
                score = int(event.get("attention_score") or 0)
                state = str(event.get("sonar_state") or "NORMAL").upper()
                if _sonar_state_rank(state) < _sonar_state_rank("BUILDING"):
                    continue
                candidate = {
                    "symbol": symbol,
                    "opportunity_id": event.get("opportunity_id"),
                    "peak_state": state,
                    "peak_score": score,
                    "peak_detected_at": event.get("observed_at"),
                    "peak_anchor_price": event.get("anchor_price"),
                    "peak_pulse_label": event.get("pulse_label"),
                    "peak_evidence_flags": list(event.get("evidence_flags") or []),
                    "peak_reason_keys": list(event.get("pulse_reason_keys") or []),
                }
                previous = peaks.get(symbol)
                if previous is None:
                    peaks[symbol] = candidate
                    continue
                previous_at = _parse_utc(previous.get("peak_detected_at")) or cutoff
                candidate_key = (
                    score,
                    _sonar_state_rank(state),
                    observed_at,
                )
                previous_key = (
                    int(previous.get("peak_score") or 0),
                    _sonar_state_rank(previous.get("peak_state")),
                    previous_at,
                )
                if candidate_key > previous_key:
                    peaks[symbol] = candidate

    current_rows = list(current_rows or [])
    current_by_symbol = {
        str(row.get("symbol") or "").upper(): row
        for row in current_rows
        if row.get("symbol")
    }
    current_top8 = {
        str(row.get("symbol") or "").upper()
        for row in sorted(
            [row for row in current_rows if int(row.get("sonar_pulse_count") or 0) > 0],
            key=lambda row: (
                -int(row.get("sonar_pulse_count") or 0),
                -int(row.get("attention_score") or 0),
                str(row.get("symbol") or ""),
            ),
        )[:8]
    }

    rows = []
    for symbol, peak in peaks.items():
        current = current_by_symbol.get(symbol) or {}
        rows.append({
            **peak,
            "current_state": current.get("sonar_state"),
            "current_score": current.get("attention_score"),
            "current_pulse_label": current.get("sonar_pulse_label"),
            "current_last_seen_at": current.get("last_seen_at"),
            "current_source_class": current.get("source_class"),
            "current_top8": symbol in current_top8,
        })

    rows.sort(
        key=lambda row: (
            _parse_utc(row.get("peak_detected_at")) or cutoff,
            int(row.get("peak_score") or 0),
            _sonar_state_rank(row.get("peak_state")),
            row.get("symbol") or "",
        ),
        reverse=True,
    )
    return rows


def _sonar_recent_cached(source):
    root = RESEARCH / "spot_v4_unified_attention_sonar_v1"
    pulse_events_path = root / "pulse_events.jsonl"
    latest_path = root / "latest.json"
    fingerprint = (_stat_token(pulse_events_path), _stat_token(latest_path))
    cached = _SONAR_RECENT_CACHE
    now_mono = time.monotonic()

    if cached["rows"] is not None and now_mono < float(cached["expires_at"] or 0):
        return cached["rows"], cached["by_symbol"] or {}

    with _SONAR_RECENT_CACHE_LOCK:
        now_mono = time.monotonic()
        fingerprint = (_stat_token(pulse_events_path), _stat_token(latest_path))
        if cached["rows"] is not None and now_mono < float(cached["expires_at"] or 0):
            return cached["rows"], cached["by_symbol"] or {}
        if cached["rows"] is not None and cached["fingerprint"] == fingerprint:
            cached["expires_at"] = now_mono + SONAR_RECENT_CACHE_TTL_SECONDS
            return cached["rows"], cached["by_symbol"] or {}

        rows = _build_recent_sonar_peaks(
            pulse_events_path,
            source.get("rows") or [],
            window_hours=SONAR_RECENT_STRONG_WINDOW_HOURS,
        )
        cached["fingerprint"] = fingerprint
        cached["expires_at"] = now_mono + SONAR_RECENT_CACHE_TTL_SECONDS
        cached["rows"] = rows
        cached["by_symbol"] = {row["symbol"]: row for row in rows}
        cached["source_evaluated_at"] = source.get("evaluated_at")
        return rows, cached["by_symbol"]


def _load_json_file(path: Path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("JSON_OBJECT_REQUIRED")
    return value


def _load_json_optional(path: Path):
    if not path.is_file():
        return {}
    return _load_json_file(path)


def _sonar_snapshot_cached():
    root = RESEARCH / "spot_v4_unified_attention_sonar_v1"
    latest_path = root / "latest.json"
    forward_legacy_path = root / "forward_latest.json"
    forward_v2_path = root / "forward_v2_latest.json"
    decision_summary_path = (
        RESEARCH / "spot_v4_sonar_forward_validation_v1" / "summary_latest.json"
    )
    fingerprint = (
        _stat_token(latest_path),
        _stat_token(forward_legacy_path),
        _stat_token(forward_v2_path),
        _stat_token(decision_summary_path),
    )
    cached = _SONAR_CACHE
    if (
        cached["latest"] is not None
        and cached["forward_legacy"] is not None
        and cached["fingerprint"] == fingerprint
    ):
        return (
            cached["latest"],
            cached["forward_legacy"],
            cached["forward_v2"] or {},
            cached["decision_forward_summary"] or {},
        )

    with _SONAR_CACHE_LOCK:
        fingerprint = (
            _stat_token(latest_path),
            _stat_token(forward_legacy_path),
            _stat_token(forward_v2_path),
            _stat_token(decision_summary_path),
        )
        if (
            cached["latest"] is not None
            and cached["forward_legacy"] is not None
            and cached["fingerprint"] == fingerprint
        ):
            return (
                cached["latest"],
                cached["forward_legacy"],
                cached["forward_v2"] or {},
                cached["decision_forward_summary"] or {},
            )
        latest = _load_json_file(latest_path)
        forward_legacy = _load_json_file(forward_legacy_path)
        forward_v2 = _load_json_optional(forward_v2_path)
        decision_forward_summary = _load_json_optional(decision_summary_path)
        if latest.get("model") != "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1":
            raise ValueError("SONAR_MODEL_INVALID")
        cached["fingerprint"] = fingerprint
        cached["latest"] = latest
        cached["forward_legacy"] = forward_legacy
        cached["forward_v2"] = forward_v2
        cached["decision_forward_summary"] = decision_forward_summary
        return latest, forward_legacy, forward_v2, decision_forward_summary


def _sonar_row_projection(row):
    features = row.get("features") or {}
    return {
        "symbol": row.get("symbol"),
        "opportunity_id": row.get("opportunity_id"),
        "attention_score": row.get("attention_score"),
        "sonar_state": row.get("sonar_state"),
        "sonar_pulse_count": row.get("sonar_pulse_count"),
        "sonar_pulse_label": row.get("sonar_pulse_label"),
        "raw_evidence_transition_count": row.get("raw_evidence_transition_count"),
        "pulse_qualified": bool(row.get("pulse_qualified")),
        "new_pulse": bool(row.get("new_pulse")),
        "new_pulse_reason_keys": list(row.get("new_pulse_reason_keys") or []),
        "current_price": row.get("current_price"),
        "price_source": row.get("price_source"),
        "source_class": row.get("source_class"),
        "identity_event": row.get("identity_event"),
        "appearance_cycles": row.get("appearance_cycles"),
        "reappearance_count": row.get("reappearance_count"),
        "extension_flag": row.get("extension_flag"),
        "change_1h_pct": features.get("change_1h_pct"),
        "change_4h_pct": features.get("change_4h_pct"),
        "change_24h_pct": features.get("change_24h_pct"),
        "gainer_rank_1h": features.get("gainer_rank_1h"),
        "gainer_rank_delta_1h": features.get("gainer_rank_delta_1h"),
        "gainer_rank_delta_4h": features.get("gainer_rank_delta_4h"),
        "window_alignment": features.get("window_alignment"),
        "rs_1h_vs_btc_pct": features.get("rs_1h_vs_btc_pct"),
        "breakout_volume_ratio": features.get("breakout_volume_ratio"),
        "last_seen_at": row.get("last_seen_at"),
    }


def _unavailable_response(reason):
    return JSONResponse(status_code=503, content={
        "detail": reason, "active_signals": [], "signal_history": [],
        "rotation_candidates": [], "ui": {
            "status": "UNAVAILABLE", "legacy_fallback": False,
            "served_at_utc": datetime.now(timezone.utc).isoformat(),
        },
    })


def _v2_unavailable_response(reason, model):
    return JSONResponse(status_code=503, content={
        "model": model,
        "detail": reason,
        "rows": [],
        "summary": {},
        "pagination": {"page": 1, "page_size": 25, "total": 0, "pages": 1},
        "ui": {
            "status": "UNAVAILABLE",
            "legacy_fallback": False,
            "served_at_utc": datetime.now(timezone.utc).isoformat(),
        },
    })


def _stamp_or_none(value):
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            return None
        return dt.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def _canonical_lane(row):
    lane = str(row.get("lane") or "").upper()
    return lane if lane in {"FAST", "MEDIUM", "SWING"} else None


def _page(rows, page, page_size):
    page_size = max(10, min(int(page_size or 25), 100))
    total = len(rows)
    pages = max(1, math.ceil(total / page_size))
    page = max(1, min(int(page or 1), pages))
    start = (page - 1) * page_size
    return rows[start:start + page_size], {
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": pages,
        "from": start + 1 if total else 0,
        "to": min(start + page_size, total),
    }


def _observation_age_hours(row, source_now):
    closed = _stamp_or_none(row.get("position_closed_at"))
    if closed is None:
        return None
    return max(0.0, (source_now - closed).total_seconds() / 3600.0)


def _observation_age_matches(row, filter_value, source_now):
    if filter_value == "all":
        return True
    hours = _observation_age_hours(row, source_now)
    if hours is None:
        return False
    return {
        "lt1": hours < 1,
        "1to6": 1 <= hours < 6,
        "6to12": 6 <= hours < 12,
        "12to24": 12 <= hours < 24,
        "gt24": hours >= 24,
    }.get(filter_value, True)


def _tp_at_close(row):
    return 1 if str(row.get("position_state") or "") == "CLOSED_TP1" else 0


def _counterfactual_matches(row, filter_value):
    if filter_value == "all":
        return True
    highest = int(row.get("highest_tp_hit") or 0)
    baseline = _tp_at_close(row)
    if filter_value == "no_extension":
        return highest <= baseline
    if filter_value == "tp1_after_early_close":
        return baseline == 0 and highest >= 1
    if filter_value == "tp2plus":
        return highest >= 2
    if filter_value == "tp3plus":
        return highest >= 3
    if filter_value == "tp4plus":
        return highest >= 4
    return True


RESEARCH_TRANSIENT_REASONS = {
    "A2_ROW_COUNT_MISMATCH",
    "A2_FILE_HASH_MISMATCH",
    "A2_CANONICAL_HASH_MISMATCH",
}
RESEARCH_TRANSIENT_ATTEMPTS = 5
RESEARCH_TRANSIENT_DELAY_SECONDS = 0.25


def _research_snapshot_with_transient_retry():
    last_exc = None
    for attempt in range(RESEARCH_TRANSIENT_ATTEMPTS):
        try:
            return research_snapshot(RESEARCH)
        except ResearchUnavailable as exc:
            last_exc = exc
            reason = str(exc).split(":", 1)[0]
            if reason not in RESEARCH_TRANSIENT_REASONS:
                raise
            if attempt >= RESEARCH_TRANSIENT_ATTEMPTS - 1:
                raise
            time.sleep(RESEARCH_TRANSIENT_DELAY_SECONDS)
    raise last_exc or ResearchUnavailable("RESEARCH_SOURCE_UNAVAILABLE")


_EVIDENCE_CACHE_LOCK = threading.Lock()
_EVIDENCE_CACHE = {"fingerprint": None, "value": None}


def _evidence_producer_fingerprint():
    paths = (
        RESEARCH / "spot_v4_signal_dev_paper_v1" / "fast_admission_forward_quality.json",
        RESEARCH / "spot_v4_fast_market_mover_false_negative_v1" / "latest.json",
        RESEARCH / "spot_v4_multi_horizon_outcome_dataset_v1" / "latest_summary.json",
        RESEARCH / "spot_v4_a3_2_expected_move_calibration_v1" / "summary.json",
        RESEARCH / "spot_v4_fast_consumed_plan_requalification_shadow_v1" / "latest.json",
        RESEARCH / "spot_v4_sgt3_forward_origin_strategy_shadow_v1" / "latest.json",
        RESEARCH / "spot_v4_r1_origin_strategy_preservation_v1" / "latest.json",
        RESEARCH / "spot_v4_r2_exact_lineage_bridge_v1" / "latest.json",
        RESEARCH / "spot_v4_r3_strategy_owner_v2" / "latest.json",
        RESEARCH / "spot_v4_r4_exact_forward_outcome_adjudicator_v1" / "latest.json",
        RESEARCH / "spot_v4_r4_1_target_depth_profile_evidence_v1" / "latest_summary.json",
        RESEARCH / "spot_v4_r5_rebuild_forward_promotion_cohort_v1" / "latest_summary.json",
    )
    return tuple(_stat_token(path) for path in paths)


def _evidence_snapshot_cached():
    fingerprint = _evidence_producer_fingerprint()
    cached = _EVIDENCE_CACHE
    if cached["value"] is not None and cached["fingerprint"] == fingerprint:
        return cached["value"]

    with _EVIDENCE_CACHE_LOCK:
        fingerprint = _evidence_producer_fingerprint()
        if cached["value"] is not None and cached["fingerprint"] == fingerprint:
            return cached["value"]
        value = evidence_snapshot(RESEARCH)
        cached["fingerprint"] = _evidence_producer_fingerprint()
        cached["value"] = value
        return value


@app.get("/api/v2/research/evidence")
def research_evidence_latest():
    try:
        return _evidence_snapshot_cached()
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        return JSONResponse(status_code=503, content={
            "model": EVIDENCE_MODEL,
            "schema_version": "1.1.0",
            "detail": f"EVIDENCE_REGISTRY_UNAVAILABLE:{type(exc).__name__}",
            "decision_authority": "NONE",
            "automatic_promotion": False,
            "market_fetch": False,
            "trading_mutation": False,
            "readiness_policy": "PRODUCER_CONTRACT_SPECIFIC_NO_UNIVERSAL_THRESHOLD",
            "counts": {
                "total": 0,
                "fresh": 0,
                "stale": 0,
                "broken": 1,
                "ready_for_review": 0,
                "near_review": 0,
                "collecting": 0,
                "wait_dependency": 1,
            },
            "project_progress": {
                "model": "SPOT_V4_PROJECT_PROGRESS_STATUS_V1",
                "counts": {},
                "runtime_focus": {},
                "items": [],
            },
            "items": [],
        })


@app.get("/api/research/latest")
def research_latest():
    try:
        return _research_snapshot_with_transient_retry()
    except (ResearchUnavailable, KeyError, TypeError, ValueError) as exc:
        reason = str(exc) if isinstance(exc, ResearchUnavailable) else "RESEARCH_SOURCE_SCHEMA_INVALID"
        return JSONResponse(status_code=503, content={
            "detail": reason,
            "a1": None,
            "a2": None,
            "a3": None,
            "predicted_vs_actual": {"rows": []},
            "ui": {
                "status": "UNAVAILABLE",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "market_fetch": False,
                "legacy_fallback": False,
                "served_at_utc": datetime.now(timezone.utc).isoformat(),
            },
        })


def _compact_market_mover_row(row):
    if not isinstance(row, dict):
        return {}
    keep = (
        "symbol",
        "price",
        "change_1h_pct",
        "change_4h_pct",
        "change_24h_pct",
        "gainer_rank",
        "gainer_rank_1h",
        "gainer_rank_4h",
        "gainer_rank_24h",
        "gainer_rank_delta",
        "gainer_rank_delta_1h",
        "gainer_rank_delta_4h",
        "gainer_rank_delta_24h",
        "gainer_state",
        "gainer_state_1h",
        "gainer_state_4h",
        "gainer_state_24h",
        "loser_rank",
        "loser_rank_1h",
        "loser_rank_4h",
        "loser_rank_24h",
        "loser_rank_delta",
        "loser_rank_delta_1h",
        "loser_rank_delta_4h",
        "loser_rank_delta_24h",
        "loser_state",
        "loser_state_1h",
        "loser_state_4h",
        "loser_state_24h",
        "window_alignment",
        "btc_resilience_badge",
    )
    return {key: row.get(key) for key in keep if key in row}


def _compact_market_movers(movers):
    if not isinstance(movers, dict):
        return {}
    windows = {}
    for window_name in ("1h", "4h", "24h"):
        source = (movers.get("windows") or {}).get(window_name) or {}
        windows[window_name] = {
            "window": source.get("window") or window_name,
            "available_count": source.get("available_count"),
            "complete": bool(source.get("complete")),
            "fetch_error": source.get("fetch_error"),
            "gainers": [
                _compact_market_mover_row(row)
                for row in (source.get("gainers") or [])[:10]
            ],
            "losers": [
                _compact_market_mover_row(row)
                for row in (source.get("losers") or [])[:10]
            ],
        }

    return {
        "model": movers.get("model"),
        "schema_version": movers.get("schema_version"),
        "captured_at_utc": movers.get("captured_at_utc"),
        "eligible_count": movers.get("eligible_count"),
        "top_n": min(int(movers.get("top_n") or 10), 10),
        "multi_window_complete": movers.get("multi_window_complete"),
        "rolling_fetch_errors": movers.get("rolling_fetch_errors"),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "windows": windows,
        "gainers": [
            _compact_market_mover_row(row)
            for row in (movers.get("gainers") or [])[:10]
        ],
        "losers": [
            _compact_market_mover_row(row)
            for row in (movers.get("losers") or [])[:10]
        ],
    }


def _compact_current_macro_context(value):
    """Bound M4 macro context for Live UI; never infer or promote authority."""
    if not isinstance(value, dict):
        value = {}
    safe = (
        value.get("schema") == "SPOT_V4_CURRENT_MACRO_CONTEXT_V1"
        and value.get("decision_authority") == "NONE"
        and value.get("ready_effect") == "NONE"
        and value.get("execution_effect") == "NONE"
    )
    if not safe:
        return {
            "schema": "SPOT_V4_CURRENT_MACRO_CONTEXT_V1",
            "schema_version": "1.0.0",
            "status": "UNAVAILABLE",
            "macro_context_id": None,
            "source_complete": False,
            "degraded_sources": ["PRESENTATION_SOURCE_UNAVAILABLE_OR_UNSAFE"],
            "decision_authority": "NONE",
            "ready_effect": "NONE",
            "execution_effect": "NONE",
            "presentation_only": True,
        }
    keep = (
        "schema", "schema_version", "macro_context_id", "status",
        "as_of_timestamp", "as_of_wib", "baseline_id", "active_revision_id",
        "event_state_id", "reaction_snapshot_id", "week_id", "sop_version",
        "weekly_regime", "macro_cluster_state", "macro_consistency",
        "financial_conditions", "liquidity_regime", "macro_confidence",
        "btc_path_state", "btc_bull_switch", "btc_bear_switch",
        "major_support", "major_resistance",
        "next_event_id", "next_event_name", "next_event_at_wib",
        "minutes_to_event", "event_cluster_id", "event_risk",
        "previous_original", "previous_revised", "consensus", "actual",
        "actual_verified", "surprise", "surprise_class",
        "pre_priced_state", "reaction_timing", "catalyst_state",
        "transmission_conflict_state", "US2Y", "US10Y", "DXY", "VIX", "oil",
        "equity_risk", "ETF_or_institutional_state", "btc_price",
        "btc_technical_acceptance", "btc_OI", "btc_funding", "btc_taker",
        "btc_spot_flow", "path_status", "reforecast_required", "rebase_reason",
        "macro_alignment", "macro_risk", "source_freshness",
        "source_complete", "degraded_sources",
        "reaction_source_status", "reaction_source_complete",
        "reaction_missing_sources", "reaction_expected_event_id",
        "reaction_latest_historical_event_id",
        "macro_path_review_status", "macro_path_review_required",
        "last_event_name", "last_event_observed_at_wib",
    )
    row = {key: deepcopy(value.get(key)) for key in keep if key in value}
    row.update({
        "decision_authority": "NONE",
        "ready_effect": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
    })
    return row


def _with_ready_plan_projections(reconciliation, plans):
    """Attach exact canonical READY plan projections to the live root read-model.

    Presentation only: selection, disposition, authority and PAPER state are
    not changed. Rows/slots are matched by symbol AND opportunity id.
    """
    if not isinstance(reconciliation, dict) or not plans:
        return reconciliation
    by_key = {
        (str(plan.get("symbol") or "").upper(), str(plan.get("opportunity_id") or "")): plan
        for plan in plans
        if isinstance(plan, dict)
    }
    result = deepcopy(reconciliation)
    for row in result.get("rows") or []:
        if not isinstance(row, dict):
            continue
        key = (str(row.get("symbol") or "").upper(), str(row.get("opportunity_id") or ""))
        plan = by_key.get(key)
        if not plan:
            continue
        row["ready_plan"] = plan
        paper_state = str(((plan.get("paper_position") or {}).get("position_state")) or "").upper()
        if row.get("signal_id") is None:
            row["canonical_ready_identity"] = {
                "signal_id": plan.get("signal_id"),
                "plan_hash": plan.get("plan_hash"),
                "source": "CANONICAL_READY_FEED_EXACT_IDENTITY",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            }
        explanation = row.get("operational_explanation")
        blocker = (explanation or {}).get("blocker") if isinstance(explanation, dict) else None
        if isinstance(blocker, dict) and blocker.get("code") == "CURRENT_READY_IDENTITY_UNVERIFIED":
            if paper_state in {"READY", "OPEN", ""}:
                blocker.update({
                    "code": None,
                    "normalized_code": "NO_CANONICAL_ENTRY_BLOCKER",
                    "text": "Plan READY canonical terverifikasi dari ready feed (identitas exact).",
                    "specific": True,
                })
                explanation["next"] = {
                    "condition": "FOLLOW_CURRENT_READY_PLAN",
                    "text": "Gunakan plan READY canonical; kewenangan eksekusi tetap di luar read-model ini.",
                }
            else:
                blocker.update({
                    "code": None,
                    "normalized_code": "PAPER_POSITION_NOT_ACTIVE",
                    "text": (
                        "Plan READY canonical terverifikasi dari ready feed. "
                        f"Posisi PAPER berstatus {paper_state} (bukan posisi aktif)."
                    ),
                    "specific": True,
                })
                explanation["next"] = {
                    "condition": "PAPER_POSITION_ALREADY_CLOSED",
                    "text": "Plan ini sudah ditutup di PAPER; tunggu plan READY berikutnya.",
                }
    for slot in ((result.get("selection") or {}).get("slots") or []):
        if not isinstance(slot, dict):
            continue
        key = (str(slot.get("symbol") or "").upper(), str(slot.get("opportunity_id") or ""))
        plan = by_key.get(key)
        if plan:
            slot["ready_plan"] = plan
    return result


def _live_root_payload(snapshot):
    if not isinstance(snapshot, dict):
        raise ValueError("ROOT_SOURCE_SCHEMA_INVALID")

    ui = dict(snapshot.get("ui") or {})
    ui.update({
        "root_read_model": "SPOT_V4_LIVE_ROOT_COMPACT_V1",
        "root_payload_target_bytes": 500000,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
    })

    payload = {
        "metadata": snapshot.get("metadata") or {},
        "ui": ui,
        "market_reference": snapshot.get("market_reference") or {},
        "market_pressure": snapshot.get("market_pressure") or {},
        "current_macro_context": _compact_current_macro_context(
            snapshot.get("current_macro_context") or {}
        ),
        "candidate_reconciliation": snapshot.get("candidate_reconciliation") or {},
        "unified_counts": snapshot.get("unified_counts") or {},
        "canonical_ready_count": snapshot.get("canonical_ready_count") or 0,
        "canonical_ready_plans": list(snapshot.get("canonical_ready_plans") or []),
        "rotation_candidates": list(snapshot.get("rotation_candidates") or [])[:10],
        "early_evidence_candidates": list(snapshot.get("early_evidence_candidates") or [])[:20],
        "ready_pending_positions": list(snapshot.get("ready_pending_positions") or []),
        "open_positions": list(snapshot.get("open_positions") or []),
        "market_movers": _compact_market_movers(snapshot.get("market_movers") or {}),
    }
    payload["candidate_reconciliation"] = _with_ready_plan_projections(
        payload["candidate_reconciliation"],
        snapshot.get("canonical_ready_plans") or [],
    )
    return payload


def _ensure_market_mover_stream_started(payload) -> None:
    """Idempotently start the existing singleton Web market stream."""
    if not isinstance(payload, dict):
        return
    producer_movers = payload.get("market_movers") or {}
    if not isinstance(producer_movers, dict):
        producer_movers = {}
    MARKET_MOVER_STREAM.ensure_started(producer_movers)


def _project_fresh_btc_usdt_price(payload):
    """Add presentation-only BTC spot price from the existing rolling WS."""
    if not isinstance(payload, dict):
        return payload
    quote = MARKET_MOVER_STREAM.fresh_btc_usdt_price()
    if not quote:
        return payload
    reference = dict(payload.get("market_reference") or {})
    if reference.get("btc_usdt_price") is not None:
        return payload
    result = dict(payload)
    reference.update(quote)
    result["market_reference"] = reference
    return result


@app.get("/api/latest")
def latest():
    try:
        # Web-only price projection from the existing singleton rolling market
        # stream. Starting it is idempotent and does not create a second feed.
        payload = _snapshot_cached()
        _ensure_market_mover_stream_started(payload)
        return _project_fresh_btc_usdt_price(payload)
    except (Unavailable, KeyError, TypeError, ValueError) as exc:
        reason = str(exc) if isinstance(exc, Unavailable) else "SOURCE_SCHEMA_INVALID"
        return _unavailable_response(reason)


@app.get("/api/v3/live-root")
def live_root():
    try:
        payload = _snapshot_cached()
        _ensure_market_mover_stream_started(payload)
        return _live_root_payload(
            _project_fresh_btc_usdt_price(payload)
        )
    except (Unavailable, KeyError, TypeError, ValueError) as exc:
        reason = str(exc) if isinstance(exc, Unavailable) else "ROOT_SOURCE_SCHEMA_INVALID"
        return _unavailable_response(reason)


_FALSE_NEGATIVE_CACHE_LOCK = threading.Lock()
_FALSE_NEGATIVE_CACHE = {"fingerprint": None, "value": None}


def _false_negative_snapshot_cached():
    path = RESEARCH / "spot_v4_fast_market_mover_false_negative_v1" / "latest.json"
    fingerprint = _stat_token(path)
    cached = _FALSE_NEGATIVE_CACHE
    if cached["value"] is not None and cached["fingerprint"] == fingerprint:
        return cached["value"]
    with _FALSE_NEGATIVE_CACHE_LOCK:
        fingerprint = _stat_token(path)
        if cached["value"] is not None and cached["fingerprint"] == fingerprint:
            return cached["value"]
        value = _load_json_file(path)
        if value.get("model") != "SPOT_V4_FAST_MARKET_MOVER_FALSE_NEGATIVE_V1":
            raise ValueError("FALSE_NEGATIVE_MODEL_MISMATCH")
        if value.get("decision_authority") != "NONE":
            raise ValueError("FALSE_NEGATIVE_AUTHORITY_VIOLATION")
        if value.get("automatic_promotion") is not False:
            raise ValueError("FALSE_NEGATIVE_AUTOMATIC_PROMOTION_VIOLATION")
        if value.get("outcome_feedback_to_selection") is not False:
            raise ValueError("FALSE_NEGATIVE_OUTCOME_FEEDBACK_VIOLATION")
        if value.get("execution_effect") != "NONE":
            raise ValueError("FALSE_NEGATIVE_EXECUTION_EFFECT_VIOLATION")
        for flag in (
            "quality_threshold_change",
            "sonar_capacity_change",
            "ready_mutation",
            "paper_mutation",
            "telegram_mutation",
            "be_mutation",
            "live_order_change",
        ):
            if value.get(flag) is not False:
                raise ValueError(f"FALSE_NEGATIVE_MUTATION_VIOLATION:{flag}")
        cached["fingerprint"] = fingerprint
        cached["value"] = value
        return value


def _false_negative_outcome(row, horizon):
    snapshot_key = {
        "120m": "snapshot_120m",
        "360m": "snapshot_360m",
        "720m": "snapshot_720m",
    }.get(horizon)
    resolved_key = {
        "120m": "resolved_120m",
        "360m": "resolved_360m",
        "720m": "resolved_720m",
    }.get(horizon)
    if snapshot_key is None or resolved_key is None:
        return "UNAVAILABLE"
    if not bool(row.get(resolved_key)):
        return "PENDING"
    snapshot = row.get(snapshot_key)
    if not isinstance(snapshot, dict):
        return "UNAVAILABLE"
    mfe = snapshot.get("mfe_pct")
    try:
        mfe = float(mfe)
    except (TypeError, ValueError):
        return "UNAVAILABLE"
    if mfe >= 10:
        return "HIT_10"
    if mfe >= 8:
        return "HIT_8"
    if mfe >= 6:
        return "HIT_6"
    if mfe >= 4:
        return "HIT_4"
    return "NO_4_HIT"


def _false_negative_projection(row, horizon):
    snapshot_key = {
        "120m": "snapshot_120m",
        "360m": "snapshot_360m",
        "720m": "snapshot_720m",
    }[horizon]
    resolved_key = {
        "120m": "resolved_120m",
        "360m": "resolved_360m",
        "720m": "resolved_720m",
    }[horizon]
    return {
        "registration_id": row.get("registration_id"),
        "symbol": row.get("symbol"),
        "lane": "FAST",
        "classification": row.get("classification"),
        "decision_action": row.get("decision_action"),
        "decision_id": row.get("decision_id"),
        "signal_id": row.get("signal_id"),
        "opportunity_id": row.get("opportunity_id"),
        "generation_id": row.get("generation_id"),
        "registered_at": row.get("registered_at"),
        "last_observed_at": row.get("last_observed_at"),
        "age_min": row.get("age_min"),
        "horizon": horizon,
        "resolved": bool(row.get(resolved_key)),
        "outcome": _false_negative_outcome(row, horizon),
        "snapshot": row.get(snapshot_key) if isinstance(row.get(snapshot_key), dict) else None,
        "gate_reason_codes": list(row.get("gate_reason_codes") or []),
        "fast_strength_reason_codes": list(row.get("fast_strength_reason_codes") or []),
        "mover_context": dict(row.get("mover_context") or {}),
        "btc_regime": None,
        "btc_regime_status": "NOT_RECORDED_IN_SOURCE_V1",
    }


@app.get("/api/v2/observation/false-negative")
def observation_false_negative_latest(
    page: int = 1,
    page_size: int = 25,
    lane: str = "all",
    classification: str = "all",
    btc_regime: str = "all",
    horizon: str = "120m",
    outcome: str = "all",
):
    model = "SPOT_V4_WEB_FALSE_NEGATIVE_OBSERVATION_V1"
    try:
        source = _false_negative_snapshot_cached()
        if horizon not in {"120m", "360m", "720m"}:
            horizon = "120m"
        rows = [_false_negative_projection(row, horizon) for row in (source.get("rows") or [])]
        rows = [
            row for row in rows
            if (lane in {"all", "FAST"})
            and (classification == "all" or row.get("classification") == classification)
            and (btc_regime in {"all", "NOT_RECORDED_IN_SOURCE_V1"})
            and (outcome == "all" or row.get("outcome") == outcome)
        ]
        rows.sort(key=lambda row: str(row.get("registered_at") or ""), reverse=True)
        resolved_rows = [row for row in rows if row.get("resolved") is True]
        def hit_count(threshold):
            count = 0
            for row in resolved_rows:
                snapshot = row.get("snapshot")
                if not isinstance(snapshot, dict):
                    continue
                try:
                    mfe = float(snapshot.get("mfe_pct"))
                except (TypeError, ValueError):
                    continue
                if mfe >= threshold:
                    count += 1
            return count
        resolved_count = len(resolved_rows)
        hits = {threshold: hit_count(threshold) for threshold in (4, 6, 8, 10)}
        filtered_horizon_summary = {
            "registered": len(rows),
            "resolved": resolved_count,
            "hit_4pct": hits[4],
            "hit_4pct_rate": (100.0 * hits[4] / resolved_count) if resolved_count else None,
            "hit_6pct": hits[6],
            "hit_6pct_rate": (100.0 * hits[6] / resolved_count) if resolved_count else None,
            "hit_8pct": hits[8],
            "hit_8pct_rate": (100.0 * hits[8] / resolved_count) if resolved_count else None,
            "hit_10pct": hits[10],
            "hit_10pct_rate": (100.0 * hits[10] / resolved_count) if resolved_count else None,
            "scope": "FILTERED_FALSE_NEGATIVE_ROWS",
        }
        classification_counts = {}
        for row in rows:
            key = str(row.get("classification") or "UNKNOWN")
            classification_counts[key] = classification_counts.get(key, 0) + 1
        rows, pagination = _page(rows, page, page_size)
        return {
            "model": model,
            "schema_version": "1.0.0",
            "source_model": source.get("model"),
            "source_schema_version": source.get("schema_version"),
            "horizon": horizon,
            "summary": {
                "registered": pagination.get("total"),
                "resolved": resolved_count,
                "horizon": filtered_horizon_summary,
                "classification_counts": classification_counts,
                "btc_regime_status": "NOT_RECORDED_IN_SOURCE_V1",
                "scope": "FILTERED_FALSE_NEGATIVE_ROWS",
            },
            "rows": rows,
            "pagination": pagination,
            "ui": {
                "status": "FRESH",
                "source_evaluated_at": source.get("evaluated_at"),
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "market_fetch": False,
                "automatic_promotion": False,
                "outcome_feedback_to_selection": False,
                "btc_regime_available": False,
                "btc_regime_status": "NOT_RECORDED_IN_SOURCE_V1",
            },
        }
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        return JSONResponse(status_code=503, content={
            "model": model,
            "schema_version": "1.0.0",
            "detail": f"FALSE_NEGATIVE_SOURCE_UNAVAILABLE:{type(exc).__name__}",
            "summary": {},
            "rows": [],
            "pagination": _page([], page, page_size)[1],
            "ui": {
                "status": "UNAVAILABLE",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "market_fetch": False,
                "automatic_promotion": False,
                "outcome_feedback_to_selection": False,
                "btc_regime_available": False,
                "btc_regime_status": "NOT_RECORDED_IN_SOURCE_V1",
            },
        })


@app.get("/api/v2/observation")
def observation_latest(
    page: int = 1,
    page_size: int = 25,
    state: str = "all",
    lane: str = "all",
    age: str = "all",
    counterfactual: str = "all",
):
    model = "SPOT_V4_WEB_OBSERVATION_READ_MODEL_V2"
    try:
        source = _snapshot_cached()
        all_rows = list(source.get("observation_monitoring") or [])
        source_now = (
            _stamp_or_none((source.get("ui") or {}).get("source_evaluated_at"))
            or _stamp_or_none((source.get("ui") or {}).get("served_at_utc"))
            or datetime.now(timezone.utc)
        )
        rows = [
            row for row in all_rows
            if (state == "all" or str(row.get("position_state") or "") == state)
            and (
                lane == "all"
                or (lane == "legacy" and _canonical_lane(row) is None)
                or _canonical_lane(row) == lane
            )
            and _observation_age_matches(row, age, source_now)
            and _counterfactual_matches(row, counterfactual)
        ]
        summary = {
            "observation_active": (source.get("ui") or {}).get(
                "observation_active_count", len(source.get("observation_active_signals") or [])
            ),
            "observation_active_scope": "GLOBAL_SIGNAL_DEV",
            "monitoring_rows": len(rows),
            "closed_tp1": sum(r.get("position_state") == "CLOSED_TP1" for r in rows),
            "closed_pre_tp1": sum(r.get("position_state") == "CLOSED_PRE_TP1_FAILURE" for r in rows),
            "reconciled": sum(
                r.get("position_state") == "CLOSED_DUPLICATE_OWNER_RECONCILIATION"
                for r in rows
            ),
            "counterfactual_tp2_plus": sum(int(r.get("highest_tp_hit") or 0) >= 2 for r in rows),
            "scope": "FILTERED_POST_EXIT_ROWS",
        }
        rows.sort(key=lambda row: str(row.get("position_closed_at") or ""), reverse=True)
        rows, pagination = _page(rows, page, page_size)
        return {
            "model": model,
            "schema_version": "2.0.0",
            "summary": summary,
            "rows": rows,
            "pagination": pagination,
            "ui": source.get("ui") or {},
        }
    except (Unavailable, KeyError, TypeError, ValueError) as exc:
        reason = str(exc) if isinstance(exc, Unavailable) else "SOURCE_SCHEMA_INVALID"
        return _v2_unavailable_response(reason, model)


def _performance_status_matches(row, status):
    if status == "all":
        return True
    if status == "active":
        return not bool(row.get("terminal"))
    if status == "ready":
        return row.get("ui_status") == "SIGNAL_READY"
    if status == "terminal":
        return bool(row.get("terminal"))
    if status == "invalid":
        return row.get("lifecycle_state") == "INVALID"
    if status.startswith("tp") and status[2:].isdigit():
        level = int(status[2:])
        return bool(row.get("execution_tp1_hit")) and int(row.get("highest_tp_hit") or 0) >= level
    return True


PERFORMANCE_WIB = ZoneInfo("Asia/Jakarta")
PERFORMANCE_CALENDAR_PERIOD_DAYS = {"24": 1, "168": 7, "720": 30}


def _performance_source_now(source):
    return (
        _stamp_or_none((source.get("ui") or {}).get("source_evaluated_at"))
        or datetime.now(timezone.utc)
    )


def _performance_period_window(source, period):
    if period == "all":
        return {
            "mode": "ALL",
            "basis": "ALL_SIGNAL_DEV",
            "timezone": "Asia/Jakarta",
            "start": None,
            "end": None,
        }
    source_now = _performance_source_now(source)
    days = PERFORMANCE_CALENDAR_PERIOD_DAYS.get(str(period))
    if days is not None:
        local_now = source_now.astimezone(PERFORMANCE_WIB)
        end_local = datetime(
            local_now.year,
            local_now.month,
            local_now.day,
            tzinfo=PERFORMANCE_WIB,
        ) + timedelta(days=1)
        start_local = end_local - timedelta(days=days)
        return {
            "mode": "CALENDAR_WIB",
            "basis": "FILL_AT",
            "timezone": "Asia/Jakarta",
            "start": start_local.astimezone(timezone.utc),
            "end": end_local.astimezone(timezone.utc),
        }
    try:
        hours = max(1, int(period))
    except (TypeError, ValueError):
        return {
            "mode": "ALL",
            "basis": "ALL_SIGNAL_DEV",
            "timezone": "Asia/Jakarta",
            "start": None,
            "end": None,
        }
    return {
        "mode": "ROLLING_HOURS_COMPAT",
        "basis": "DECISION_AT",
        "timezone": "UTC",
        "start": source_now - timedelta(hours=hours),
        "end": source_now,
    }


def _performance_period_rows(source, period):
    rows = list(source.get("signal_history") or [])
    window = _performance_period_window(source, period)
    if window["mode"] == "ALL":
        return rows
    anchor = "fill_at" if window["basis"] == "FILL_AT" else "decision_at"
    start = window["start"]
    end = window["end"]
    return [
        row for row in rows
        if (stamp := _stamp_or_none(row.get(anchor))) is not None
        and start <= stamp < end
    ]


def _performance_period_metadata(source, period):
    window = _performance_period_window(source, period)
    def iso(value):
        return value.isoformat().replace("+00:00", "Z") if value is not None else None
    start = window["start"]
    end = window["end"]
    start_wib = start.astimezone(PERFORMANCE_WIB).isoformat() if start is not None else None
    end_wib = end.astimezone(PERFORMANCE_WIB).isoformat() if end is not None else None
    return {
        "requested": period,
        "mode": window["mode"],
        "cohort_basis": window["basis"],
        "timezone": window["timezone"],
        "start_utc": iso(start),
        "end_utc_exclusive": iso(end),
        "start_wib": start_wib,
        "end_wib_exclusive": end_wib,
    }


def _performance_lane_metric(rows, lane):
    lane_rows = [row for row in rows if _canonical_lane(row) == lane]
    filled = [row for row in lane_rows if row.get("fill_at") is not None]
    tp1_plus = sum(bool(row.get("execution_tp1_hit")) for row in lane_rows)
    invalid_before_tp1 = sum(
        (row.get("economic_position_state") or row.get("position_state")) == "CLOSED_INVALID"
        and int(row.get("highest_tp_hit") or 0) == 0
        for row in lane_rows
    )
    pre_tp1_failure = sum(
        row.get("position_state") == "CLOSED_PRE_TP1_FAILURE"
        for row in lane_rows
    )
    decisive = tp1_plus + invalid_before_tp1
    return {
        "lane": lane,
        "signals": len(lane_rows),
        "filled": len(filled),
        "decisive": decisive,
        "tp1_plus": tp1_plus,
        "invalid_before_tp1": invalid_before_tp1,
        "pre_tp1_failure": pre_tp1_failure,
        "decisive_tp1_rate_pct": (100.0 * tp1_plus / decisive) if decisive else None,
    }


def _performance_regime_rows(rows):
    result = []
    buckets = {}
    for row in rows:
        lane = _canonical_lane(row)
        if lane not in {"FAST", "MEDIUM", "SWING"}:
            continue
        regime = str(row.get("macro_regime") or "UNKNOWN")
        buckets.setdefault((lane, regime), []).append(row)
    for (lane, regime), group in sorted(buckets.items()):
        tp1_plus = sum(bool(row.get("execution_tp1_hit")) for row in group)
        invalid_before_tp1 = sum(
            (row.get("economic_position_state") or row.get("position_state")) == "CLOSED_INVALID"
            and int(row.get("highest_tp_hit") or 0) == 0
            for row in group
        )
        pre_tp1_failure = sum(
            row.get("position_state") == "CLOSED_PRE_TP1_FAILURE"
            for row in group
        )
        decisive = tp1_plus + invalid_before_tp1
        result.append({
            "lane": lane,
            "macro_regime": regime,
            "signals": len(group),
            "decisive": decisive,
            "tp1_plus": tp1_plus,
            "invalid_before_tp1": invalid_before_tp1,
            "pre_tp1_failure": pre_tp1_failure,
            "decisive_tp1_rate_pct": (100.0 * tp1_plus / decisive) if decisive else None,
        })
    return result


@app.get("/api/v2/performance/daily")
def performance_daily_latest(date: str, page: int = 1, page_size: int = 25):
    """Calendar-WIB canonical Signal Dev events. Private via existing /api/v2/performance prefix."""
    try:
        validate_wib_date(date)
    except DailyDateError as exc:
        return JSONResponse(status_code=422, content={
            "model": DAILY_PERFORMANCE_MODEL,
            "schema_version": "1.0.0",
            "detail": str(exc),
            "ui": {"status": "INVALID_REQUEST", "decision_authority": "NONE"},
        })
    try:
        source = _snapshot_cached()
        return build_daily_report(source, date, page=page, page_size=page_size)
    except (Unavailable, KeyError, TypeError, ValueError, OverflowError) as exc:
        reason = str(exc) if isinstance(exc, Unavailable) else "SOURCE_SCHEMA_INVALID"
        return _v2_unavailable_response(reason, DAILY_PERFORMANCE_MODEL)


@app.get("/api/v2/performance/accounting")
def performance_accounting_latest(
    date: str, period: str = "day", lane: str = "all",
    page: int = 1, page_size: int = 25,
):
    """Private PAPER normalized ledger cohort by fill WIB, read-only."""
    try:
        validate_wib_date(date)
        if period not in {"day", "week", "month"} or lane not in {"all", "FAST", "MEDIUM", "SWING"}:
            raise AccountingQueryError("INVALID_PERIOD_OR_LANE")
    except (DailyDateError, AccountingQueryError) as exc:
        return JSONResponse(status_code=422, content={
            "model": PAPER_ACCOUNTING_MODEL,
            "schema_version": "1.0.0",
            "detail": str(exc),
            "ui": {"status": "INVALID_REQUEST", "decision_authority": "NONE"},
        })
    try:
        source = _snapshot_cached()
        return build_accounting_report(source, date, period=period, lane=lane, page=page, page_size=page_size)
    except (Unavailable, KeyError, TypeError, ValueError, OverflowError) as exc:
        reason = str(exc) if isinstance(exc, Unavailable) else "SOURCE_SCHEMA_INVALID"
        return _v2_unavailable_response(reason, PAPER_ACCOUNTING_MODEL)


@app.get("/api/v2/performance/evidence")
def performance_evidence_latest(period: str = "all"):
    model = "SPOT_V4_WEB_PERFORMANCE_EVIDENCE_V1"
    try:
        source = _snapshot_cached()
        research = _research_snapshot_with_transient_retry()
        rows = _performance_period_rows(source, period)
        a2 = research.get("a2") or {}
        if a2.get("model") != "SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1":
            raise ValueError("A2_MODEL_MISMATCH")
        refresh = a2.get("refresh_attempt") or {}
        if refresh and refresh.get("decision_authority") != "NONE":
            raise ValueError("A2_AUTHORITY_VIOLATION")
        return {
            "model": model,
            "schema_version": "1.0.0",
            "period": _performance_period_metadata(source, period),
            "signal_dev": {
                "cohort": "POST_ACTIVATION_CANONICAL_SIGNAL_DEV",
                "lane_metrics": [
                    _performance_lane_metric(rows, lane)
                    for lane in ("FAST", "MEDIUM", "SWING")
                ],
                "btc_regime_metrics": _performance_regime_rows(rows),
            },
            "multi_horizon": {
                "cohort": "A2_CANONICAL_READY_RESEARCH_OUTCOME_INDEPENDENT_OF_EXIT",
                "model": a2.get("model"),
                "evaluated_at": a2.get("evaluated_at"),
                "dataset_row_count": a2.get("dataset_row_count"),
                "dataset_sha256": a2.get("dataset_sha256"),
                "lane_counts": a2.get("lane_counts") or {},
                "horizons": a2.get("horizons") or {},
            },
            "ui": {
                "status": "FRESH",
                "source_evaluated_at": (source.get("ui") or {}).get("source_evaluated_at"),
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "market_fetch": False,
                "automatic_promotion": False,
                "cohort_mixing": False,
            },
        }
    except (Unavailable, ResearchUnavailable, OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        return JSONResponse(status_code=503, content={
            "model": model,
            "schema_version": "1.0.0",
            "detail": f"PERFORMANCE_EVIDENCE_UNAVAILABLE:{type(exc).__name__}",
            "signal_dev": {"lane_metrics": [], "btc_regime_metrics": []},
            "multi_horizon": {"horizons": {}, "lane_counts": {}},
            "ui": {
                "status": "UNAVAILABLE",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "market_fetch": False,
                "automatic_promotion": False,
                "cohort_mixing": False,
            },
        })


@app.get("/api/v2/performance")
def performance_latest(
    page: int = 1,
    page_size: int = 25,
    period: str = "all",
    status: str = "all",
    lane: str = "all",
):
    model = "SPOT_V4_WEB_PERFORMANCE_READ_MODEL_V2"
    try:
        source = _snapshot_cached()
        period_rows = _performance_period_rows(source, period)
        rows = [
            row for row in period_rows
            if _performance_status_matches(row, status)
            and (
                lane == "all"
                or (lane == "legacy" and _canonical_lane(row) is None)
                or _canonical_lane(row) == lane
            )
        ]
        filled = [row for row in rows if row.get("fill_at") is not None]
        tp1_count = sum(bool(row.get("execution_tp1_hit")) for row in filled)
        economic_closed = [
            row for row in rows if row.get("economic_terminal") is True
        ]
        economic_tp1_count = sum(
            bool(row.get("execution_tp1_hit")) for row in economic_closed
        )
        legacy_derived_count = sum(
            row.get("economic_projection_source") == "LEGACY_DERIVED"
            for row in rows
        )
        summary = {
            "total": len(rows),
            "filled": len(filled),
            "active": sum(not bool(row.get("terminal")) for row in rows),
            "terminal": sum(bool(row.get("terminal")) for row in rows),
            "tp1_count": tp1_count,
            "tp1_rate_pct": (100.0 * tp1_count / len(filled)) if filled else None,
            "economic_history_denominator": len(economic_closed),
            "economic_open_or_ready": len(rows) - len(economic_closed),
            "economic_tp1_count": economic_tp1_count,
            "economic_tp1_rate_pct": (
                100.0 * economic_tp1_count / len(economic_closed)
                if economic_closed else None
            ),
            "legacy_derived_count": legacy_derived_count,
            "scope": "FILTERED_COHORT",
        }
        rows, pagination = _page(rows, page, page_size)
        return {
            "model": model,
            "schema_version": "2.0.0",
            "activation_watermark": source.get("activation_watermark"),
            "summary": summary,
            "integrity": source.get("performance_integrity") or {},
            "period": _performance_period_metadata(source, period),
            "rows": rows,
            "pagination": pagination,
            "ui": source.get("ui") or {},
        }
    except (Unavailable, KeyError, TypeError, ValueError) as exc:
        reason = str(exc) if isinstance(exc, Unavailable) else "SOURCE_SCHEMA_INVALID"
        return _v2_unavailable_response(reason, model)






def _capital_rotation_read(filename: str):
    path = CAPITAL_ROTATION_ROOT / filename
    payload = _load_json_file(path)
    authority = payload.get("authority") if isinstance(payload.get("authority"), dict) else {}
    if authority and str(authority.get("decision_authority") or "NONE").upper() != "NONE":
        raise ValueError("CAPITAL_ROTATION_AUTHORITY_INVALID")
    return payload


def _capital_rotation_observe_rs(candidates):
    """UI-only current observation; never changes research score or historical T0."""
    try:
        umc = _load_json_file(RESEARCH / "spot_v4_unified_market_context_v1" / "latest.json")
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        umc = None
    return project_ui_rs(candidates, umc)


def _capital_rotation_ui(payload):
    projected = deepcopy(payload)
    evaluated_at = _parse_utc(projected.get("evaluated_at"))
    age_seconds = None
    if evaluated_at is not None:
        age_seconds = max(
            0.0,
            (datetime.now(timezone.utc) - evaluated_at).total_seconds(),
        )
    if age_seconds is None:
        status = "UNKNOWN"
    elif age_seconds <= 300:
        status = "FRESH"
    elif age_seconds <= 900:
        status = "DEGRADED"
    else:
        status = "STALE"
    if isinstance(projected.get("candidates"), list):
        projected["rs_ui_observation"] = _capital_rotation_observe_rs(projected["candidates"])
    if projected.get("model") == "SPOT_V4_CAPITAL_ROTATION_SHADOW_V1":
        projected["data_quality"] = project_quality(projected)
    projected["ui"] = {
        "status": status,
        "source_age_seconds": age_seconds,
        "presentation_only": True,
        "market_fetch": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "rotation_score_is_entry_authority": False,
    }
    return projected


@app.get("/api/v2/capital-rotation")
def capital_rotation_latest():
    model = "SPOT_V4_WEB_CAPITAL_ROTATION_READ_MODEL_V1"
    try:
        payload = _capital_rotation_read("latest.json")
        if payload.get("model") != "SPOT_V4_CAPITAL_ROTATION_SHADOW_V1":
            raise ValueError("CAPITAL_ROTATION_MODEL_INVALID")
        return _capital_rotation_ui(payload)
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": model,
                "schema_version": "1.0.0",
                "detail": f"CAPITAL_ROTATION_UNAVAILABLE:{type(exc).__name__}",
                "candidates": [],
                "sectors": [],
                "ui": {
                    "status": "UNAVAILABLE",
                    "presentation_only": True,
                    "market_fetch": False,
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                },
            },
        )


@app.get("/api/v2/capital-rotation/sectors")
def capital_rotation_sectors():
    try:
        return _capital_rotation_ui(_capital_rotation_read("sector_map.json"))
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "detail": f"CAPITAL_ROTATION_SECTORS_UNAVAILABLE:{type(exc).__name__}",
                "sectors": [],
                "ui": {"status": "UNAVAILABLE", "decision_authority": "NONE"},
            },
        )


@app.get("/api/v2/capital-rotation/candidates")
def capital_rotation_candidates():
    try:
        return _capital_rotation_ui(_capital_rotation_read("candidates.json"))
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "detail": f"CAPITAL_ROTATION_CANDIDATES_UNAVAILABLE:{type(exc).__name__}",
                "candidates": [],
                "ui": {"status": "UNAVAILABLE", "decision_authority": "NONE"},
            },
        )


@app.get("/api/v2/capital-rotation/health")
def capital_rotation_health():
    try:
        return _capital_rotation_ui(_capital_rotation_read("health.json"))
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "detail": f"CAPITAL_ROTATION_HEALTH_UNAVAILABLE:{type(exc).__name__}",
                "status": "UNAVAILABLE",
                "ui": {"status": "UNAVAILABLE", "decision_authority": "NONE"},
            },
        )


@app.get("/api/v2/capital-rotation/candidate/{symbol}")
def capital_rotation_candidate(symbol: str):
    model = "SPOT_V4_WEB_CAPITAL_ROTATION_CANDIDATE_V1"
    try:
        source = _capital_rotation_read("candidates.json")
        wanted = str(symbol or "").strip().upper()
        if not wanted.endswith("USDT"):
            wanted += "USDT"
        row = next(
            (
                item for item in (source.get("candidates") or [])
                if isinstance(item, dict)
                and str(item.get("symbol") or "").upper() == wanted
            ),
            None,
        )
        if row is None:
            return JSONResponse(
                status_code=404,
                content={
                    "model": model,
                    "detail": "CAPITAL_ROTATION_CANDIDATE_NOT_FOUND",
                    "symbol": wanted,
                },
            )
        row = deepcopy(row)
        rs_ui = _capital_rotation_observe_rs([row])
        return {
            "model": model,
            "schema_version": "1.0.0",
            "evaluated_at": source.get("evaluated_at"),
            "row": row,
            "rs_ui_observation": rs_ui,
            "ui": {
                "status": "FRESH",
                "presentation_only": True,
                "market_fetch": False,
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            },
        }
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": model,
                "detail": f"CAPITAL_ROTATION_CANDIDATE_UNAVAILABLE:{type(exc).__name__}",
                "symbol": str(symbol or "").upper(),
            },
        )


@app.get("/api/v2/capital-rotation/replay")
def capital_rotation_replay(day: str):
    model = "SPOT_V4_WEB_CAPITAL_ROTATION_REPLAY_V2"
    try:
        parsed = datetime.strptime(str(day), "%Y-%m-%d").date()
        if parsed < datetime(2026, 1, 1).date():
            raise ValueError("REPLAY_BEFORE_PRIMARY_WINDOW")
        path = CAPITAL_ROTATION_REPLAY_ROOT / "summary" / f"{parsed.isoformat()}.json"
        payload = _load_json_file(path)
        if not payload:
            return JSONResponse(
                status_code=404,
                content={
                    "model": model,
                    "detail": "CAPITAL_ROTATION_REPLAY_NOT_FOUND",
                    "day": parsed.isoformat(),
                },
            )

        evaluation_rows = []
        validation_meta = {
            "available": False,
            "source_model": None,
            "validation_type": None,
            "outcome_horizon_hours": None,
            "future_outcome_feedback_into_score": False,
            "mature_only": True,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
        validation_path = CAPITAL_ROTATION_ROOT / "validation" / "holdout_latest.json"
        if validation_path.is_file():
            validation = _load_json_file(validation_path)
            if validation:
                if str(validation.get("decision_authority") or "NONE").upper() != "NONE":
                    raise ValueError("CAPITAL_ROTATION_VALIDATION_AUTHORITY_INVALID")
                if bool(validation.get("future_outcome_feedback_into_score")):
                    raise ValueError("CAPITAL_ROTATION_VALIDATION_FEEDBACK_INVALID")
                validation_meta.update({
                    "available": True,
                    "source_model": validation.get("model"),
                    "validation_type": validation.get("validation_type"),
                    "outcome_horizon_hours": validation.get("outcome_horizon_hours"),
                })
                for raw in validation.get("detection_rows") or []:
                    if not isinstance(raw, dict):
                        continue
                    if str(raw.get("snapshot_day") or "") != parsed.isoformat():
                        continue
                    outcome = raw.get("outcome") if isinstance(raw.get("outcome"), dict) else {}
                    if not bool(outcome.get("mature")):
                        continue
                    evaluation_rows.append({
                        "symbol": raw.get("symbol"),
                        "snapshot_at": raw.get("snapshot_at"),
                        "rotation_potential": raw.get("rotation_potential"),
                        "rotation_state": raw.get("rotation_state"),
                        "component_coverage": raw.get("component_coverage"),
                        "outcome": {
                            "entry_price": outcome.get("entry_price"),
                            "horizon_hours": outcome.get("horizon_hours"),
                            "mfe_72h_pct": outcome.get("mfe_72h_pct"),
                            "mae_72h_pct": outcome.get("mae_72h_pct"),
                            "plus_5": outcome.get("plus_5"),
                            "plus_10": outcome.get("plus_10"),
                            "plus_20": outcome.get("plus_20"),
                            "mature": True,
                        },
                    })

        projected = deepcopy(payload)
        projected["model"] = model
        projected["evaluation"] = {
            **validation_meta,
            "detection_count": len(evaluation_rows),
            "rows": evaluation_rows,
        }
        projected["ui"] = {
            "status": "HISTORICAL",
            "presentation_only": True,
            "market_fetch": False,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "no_lookahead": bool(payload.get("no_lookahead")),
            "future_outcome_read": bool(payload.get("future_outcome_read")),
            "evaluation_outcome_is_post_t0_only": True,
            "evaluation_outcome_feedback_into_score": False,
        }
        return projected
    except ValueError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "model": model,
                "detail": str(exc),
                "day": str(day),
            },
        )
    except (OSError, json.JSONDecodeError, TypeError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": model,
                "detail": f"CAPITAL_ROTATION_REPLAY_UNAVAILABLE:{type(exc).__name__}",
                "day": str(day),
            },
        )


@app.get("/api/v2/account/performance")
def account_performance_latest():
    model = "SPOT_V4_WEB_ACCOUNT_PERFORMANCE_READ_MODEL_V1"
    try:
        if ACCOUNT_PERFORMANCE_V2_ENABLED:
            source = json.loads(
                ACCOUNT_PERFORMANCE_V2_ARTIFACT.read_text(encoding="utf-8")
            )
            if source.get("status") != "PASS_ACCOUNT_PERFORMANCE_V2_READ_MODEL":
                raise ValueError("ACCOUNT_PERFORMANCE_V2_NOT_PASS")
            projected = {
                "model": model,
                "schema_version": "2.0.0",
                "source_model": source.get("model"),
                "source_schema_version": source.get("schema_version"),
                "report_end_wib": source.get("report_end_wib"),
                "account_snapshot": source.get("account_snapshot") or {},
                "trade_scope": source.get("trade_scope") or {},
                "periods": source.get("periods") or {},
                "daily_trade_series": source.get("daily_trade_series") or [],
                "included_realized_pnl_symbols": source.get("included_realized_pnl_symbols") or [],
                "blocked_realized_pnl_symbols": source.get("blocked_realized_pnl_symbols") or [],
                "result_scope": source.get("result_scope") or {},
                "ui": source.get("ui") or {},
            }
            projected["ui"].update({
                "presentation_only": True,
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "source_gate": "V2_SHADOW_GATED",
            })
            return projected

        source = json.loads(ACCOUNT_PERFORMANCE_ARTIFACT.read_text(encoding="utf-8"))
        if source.get("status") != "PASS_ACCOUNT_PERFORMANCE_V1":
            raise ValueError("ACCOUNT_PERFORMANCE_NOT_PASS")
        return {
            "model": model,
            "schema_version": "1.0.0",
            "source_model": source.get("model"),
            "source_schema_version": source.get("schema_version"),
            "report_end_wib": source.get("report_end_wib"),
            "account_snapshot": source.get("account_snapshot") or {},
            "trade_scope": source.get("trade_scope") or {},
            "periods": source.get("periods") or {},
            "daily_trade_series": source.get("daily_trade_series") or [],
            "included_realized_pnl_symbols": source.get("included_realized_pnl_symbols") or [],
            "blocked_realized_pnl_symbols": source.get("blocked_realized_pnl_symbols") or [],
            "result_scope": source.get("result_scope") or {},
            "ui": {
                "status": "FRESH",
                "timezone": "Asia/Jakarta",
                "presentation_only": True,
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "source_gate": "V1_DEFAULT",
            },
        }
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        return JSONResponse(status_code=503, content={
            "model": model,
            "schema_version": "2.0.0" if ACCOUNT_PERFORMANCE_V2_ENABLED else "1.0.0",
            "detail": f"ACCOUNT_PERFORMANCE_UNAVAILABLE:{type(exc).__name__}",
            "account_snapshot": {},
            "trade_scope": {},
            "periods": {},
            "daily_trade_series": [],
            "included_realized_pnl_symbols": [],
            "blocked_realized_pnl_symbols": [],
            "result_scope": {},
            "ui": {
                "status": "UNAVAILABLE",
                "timezone": "Asia/Jakarta",
                "presentation_only": True,
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "source_gate": "V2_SHADOW_GATED" if ACCOUNT_PERFORMANCE_V2_ENABLED else "V1_DEFAULT",
            },
        })


def _sonar_fast_evidence_public_projection() -> dict[str, object]:
    """Only publish reviewed display fields, never the private registry payload.

    The backend reads producer artifacts directly, independently of Web login.
    Private /api/v2/research/evidence and its session gate stay unchanged.
    A broken/stale research registry may not blank the public Sonar queue.
    """
    unavailable = {
        "status": "UNAVAILABLE",
        "decision_authority": "NONE",
        "counts": {"ready_for_review": 0},
        "items": [],
    }
    try:
        source = _evidence_snapshot_cached()
        fields = (
            "evidence_id", "label", "purpose", "technical_health", "maturity",
            "sample_count", "decisive_count", "mature_count", "review_ready",
            "promotion_ready", "next_action",
        )
        projected = []
        for item in source.get("items") or []:
            if not isinstance(item, dict):
                continue
            if not str(item.get("evidence_id") or "").startswith("FAST_"):
                continue
            projected.append({field: item.get(field) for field in fields})
            if len(projected) >= 32:
                break
        return {
            "status": "AVAILABLE",
            "decision_authority": "NONE",
            "counts": {
                "ready_for_review": sum(row.get("review_ready") is True for row in projected),
                "total": len(projected),
                "stale": sum(row.get("technical_health") == "STALE" for row in projected),
            },
            "items": projected,
        }
    except (OSError, ValueError, TypeError, KeyError):
        return unavailable


def _sonar_source_freshness(source_timestamp, *, now=None):
    """Read-model freshness is an age check, not an HTTP success status."""
    reference = now if now is not None else datetime.now(timezone.utc)
    if reference.tzinfo is None:
        raise ValueError("timezone-aware reference required")
    try:
        stamp = datetime.fromisoformat(str(source_timestamp).replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError("timezone-less source")
        age = (reference.astimezone(timezone.utc) -
               stamp.astimezone(timezone.utc)).total_seconds()
        if age < -120:
            raise ValueError("source timestamp in future")
    except (TypeError, ValueError, OverflowError):
        return {"status": "SOURCE_TIME_INVALID", "source_age_seconds": None}
    return {
        "status": "STALE" if age > 1800 else "FRESH",
        "source_age_seconds": max(0, round(age)),
    }


@app.get("/api/v2/sonar")
def sonar_latest(
    page: int = 1,
    page_size: int = 25,
    state: str = "all",
    min_score: int = 0,
    pulse_only: bool = False,
):
    model = "SPOT_V4_WEB_SONAR_READ_MODEL_V1"
    try:
        source, forward_legacy, forward_v2, decision_forward = _sonar_snapshot_cached()
        min_score = max(0, min(int(min_score or 0), 100))
        rows = [
            row for row in (source.get("rows") or [])
            if int(row.get("attention_score") or 0) >= min_score
            and (state == "all" or str(row.get("sonar_state") or "").lower() == state.lower())
            and (not pulse_only or int(row.get("sonar_pulse_count") or 0) > 0)
        ]
        rows.sort(
            key=lambda row: (
                -int(row.get("sonar_pulse_count") or 0),
                -int(row.get("attention_score") or 0),
                str(row.get("symbol") or ""),
            )
        )
        projected = [_sonar_row_projection(row) for row in rows]
        projected, pagination = _page(projected, page, page_size)
        return {
            "model": model,
            "schema_version": "1.0.0",
            "source_schema_version": source.get("schema_version"),
            "source_evaluated_at": source.get("evaluated_at"),
            "pulse_tracking_activation_watermark": source.get(
                "pulse_tracking_activation_watermark"
            ),
            "summary": {
                **(source.get("counts") or {}),
                "forward": forward_v2.get("counts") or {},
                "forward_legacy": forward_legacy.get("counts") or {},
                "decision_forward": decision_forward.get("summary") or {},
                "decision_calibration_version": decision_forward.get("calibration_version"),
            },
            "rows": projected,
            "pagination": pagination,
            "fast_evidence": _sonar_fast_evidence_public_projection(),
            "ui": {
                **_sonar_source_freshness(source.get("evaluated_at")),
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "market_fetch": False,
            },
        }
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        return _v2_unavailable_response(
            f"SONAR_SOURCE_UNAVAILABLE:{type(exc).__name__}",
            model,
        )


@app.get("/api/v2/sonar/recent-strong")
def sonar_recent_strong(
    limit: int = SONAR_RECENT_STRONG_DEFAULT_LIMIT,
    min_peak_score: int = SONAR_RECENT_STRONG_MIN_SCORE,
    exclude_current_top: bool = True,
):
    model = "SPOT_V4_WEB_SONAR_RECENT_STRONG_V1"
    try:
        source = _sonar_latest_only_cached()
        rows, _ = _sonar_recent_cached(source)
        limit = max(1, min(int(limit or SONAR_RECENT_STRONG_DEFAULT_LIMIT), SONAR_RECENT_STRONG_MAX_LIMIT))
        min_peak_score = max(0, min(int(min_peak_score or 0), 100))
        selected = [
            row for row in rows
            if int(row.get("peak_score") or 0) >= min_peak_score
            and (not exclude_current_top or not bool(row.get("current_top8")))
        ][:limit]
        return {
            "model": model,
            "schema_version": "1.0.0",
            "source_schema_version": source.get("schema_version"),
            "source_evaluated_at": source.get("evaluated_at"),
            "window_hours": SONAR_RECENT_STRONG_WINDOW_HOURS,
            "min_peak_score": min_peak_score,
            "exclude_current_top": bool(exclude_current_top),
            "rows": selected,
            "summary": {
                "available_recent_peaks": len(rows),
                "returned": len(selected),
            },
            "ui": {
                "status": "FRESH",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "market_fetch": False,
                "bounded_memory": True,
                "exhaustive": False,
            },
        }
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        return _v2_unavailable_response(
            f"SONAR_RECENT_SOURCE_UNAVAILABLE:{type(exc).__name__}",
            model,
        )


@app.get("/api/v2/sonar/notification-filter")
def sonar_notification_filter():
    """Read-only Sonar notification candidate filter (no authority)."""
    try:
        source = _sonar_latest_only_cached()
        payload = build_sonar_notification_filter(source)
        payload["source_schema_version"] = source.get("schema_version")
        return payload
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        return _v2_unavailable_response(
            f"SONAR_NOTIFICATION_FILTER_SOURCE_UNAVAILABLE:{type(exc).__name__}",
            SONAR_NOTIFICATION_FILTER_MODEL,
        )


@app.get("/api/v2/sonar/{symbol}")
def sonar_symbol(symbol: str):
    model = "SPOT_V4_WEB_SONAR_SYMBOL_READ_MODEL_V1"
    try:
        source, forward_legacy, forward_v2, decision_forward = _sonar_snapshot_cached()
        wanted = str(symbol or "").upper()
        row = next(
            (
                item for item in (source.get("rows") or [])
                if str(item.get("symbol") or "").upper() == wanted
            ),
            None,
        )
        _, recent_by_symbol = _sonar_recent_cached(source)
        peak = recent_by_symbol.get(wanted)
        if row is None and peak is None:
            return JSONResponse(
                status_code=404,
                content={
                    "model": model,
                    "detail": "SONAR_SYMBOL_NOT_FOUND",
                    "symbol": wanted,
                },
            )
        if row is None:
            row = {
                "symbol": wanted,
                "opportunity_id": peak.get("opportunity_id"),
                "sonar_state": None,
                "attention_score": None,
                "sonar_pulse_count": 0,
                "sonar_pulse_label": None,
                "first_seen_at": None,
                "last_seen_at": None,
                "source_class": None,
                "features": {},
            }
        forward_rows = [
            item for item in (forward_v2.get("rows") or [])
            if str(item.get("symbol") or "").upper() == wanted
        ]
        return {
            "model": model,
            "schema_version": "1.0.0",
            "source_schema_version": source.get("schema_version"),
            "source_evaluated_at": source.get("evaluated_at"),
            "row": row,
            "peak": peak,
            "forward": {
                "rows": forward_rows,
                "counts": {
                    "pulse_registrations": len(forward_rows),
                    "hit_3pct": sum(bool(item.get("first_3pct_at")) for item in forward_rows),
                    "hit_5pct": sum(bool(item.get("first_5pct_at")) for item in forward_rows),
                    "hit_8pct": sum(bool(item.get("first_8pct_at")) for item in forward_rows),
                    "hit_10pct": sum(bool(item.get("first_10pct_at")) for item in forward_rows),
                },
                "legacy_v1_counts": forward_legacy.get("counts") or {},
                "decision_summary": decision_forward.get("summary") or {},
            },
            "ui": {
                "status": "FRESH",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "market_fetch": False,
            },
        }
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": model,
                "detail": f"SONAR_SOURCE_UNAVAILABLE:{type(exc).__name__}",
                "symbol": str(symbol or "").upper(),
            },
        )


def _candidate_deep_detail_payload(symbol: str):
    wanted = str(symbol or "").strip().upper()
    if not wanted:
        raise ValueError("SYMBOL_REQUIRED")

    payload = _snapshot_cached()
    candidates = payload.get("rotation_candidates") or []
    candidate = next(
        (row for row in candidates if str(row.get("symbol") or "").upper() == wanted),
        None,
    )
    open_plan = next(
        (
            row for row in (payload.get("open_positions") or [])
            if str(row.get("symbol") or "").upper() == wanted
        ),
        None,
    )
    ready_plan = next(
        (
            row for row in (payload.get("ready_pending_positions") or [])
            if str(row.get("symbol") or "").upper() == wanted
            and str(row.get("position_state") or "").upper() == "READY"
        ),
        None,
    )
    plan = open_plan or ready_plan
    current_plan_state = str((plan or {}).get("position_state") or "").upper()

    sonar_source = _sonar_latest_only_cached()
    sonar_row = next(
        (
            row for row in (sonar_source.get("rows") or [])
            if str(row.get("symbol") or "").upper() == wanted
        ),
        None,
    )
    _, recent_by_symbol = _sonar_recent_cached(sonar_source)
    peak = recent_by_symbol.get(wanted)

    early_row = next(
        (
            row for row in (payload.get("early_evidence_candidates") or [])
            if str(row.get("symbol") or "").upper() == wanted
        ),
        None,
    )
    early_persistence = (early_row or {}).get("external_persistence") or {}
    early_internal_current = (early_row or {}).get("internal_current_state") or {}
    consumer_state = (early_row or {}).get("consumer_state") or {}

    bs_dev = (candidate or {}).get("bs_dev") or {}
    root_blocker = bs_dev.get("root_blocker")
    blocker_chain = list(bs_dev.get("blocker_chain") or [])[:8]
    reasons = list((candidate or {}).get("reasons") or [])[:24]
    structure_reasons = [
        reason for reason in reasons
        if any(token in str(reason).upper() for token in ("STRUCTURE", "BOS", "HL", "LH", "RECLAIM"))
    ][:12]

    mover = ((payload.get("market_movers") or {}).get("rank_index") or {}).get(wanted) or {}
    source_evaluated_at = (payload.get("ui") or {}).get("source_evaluated_at")
    opportunity_id = (
        (candidate or {}).get("opportunity_id")
        or (plan or {}).get("opportunity_id")
        or (early_row or {}).get("current_opportunity_id")
    )
    generation_id = (
        (candidate or {}).get("generation_id")
        or (plan or {}).get("generation_id")
        or (early_row or {}).get("current_generation_id")
    )
    plan_hash = (plan or {}).get("plan_hash") or consumer_state.get("plan_hash")
    signal_id = (plan or {}).get("signal_id") or consumer_state.get("signal_id")
    if generation_id is None:
        generation_id = consumer_state.get("generation_id")
    if opportunity_id is None:
        opportunity_id = consumer_state.get("opportunity_id")

    # P3 presentation extension: use a canonical READY plan only when its
    # exact identity (symbol + opportunity + generation + signal + plan hash)
    # matches this detail. Never join by symbol alone.
    canonical_ready_plan = None
    for candidate_plan in payload.get("canonical_ready_plans") or []:
        if not isinstance(candidate_plan, dict):
            continue
        if str(candidate_plan.get("symbol") or "").upper() != wanted:
            continue
        if (
            str(candidate_plan.get("opportunity_id") or "") == str(opportunity_id or "")
            and str(candidate_plan.get("generation_id") or "") == str(generation_id or "")
            and str(candidate_plan.get("signal_id") or "") == str(signal_id or "")
            and str(candidate_plan.get("plan_hash") or "") == str(plan_hash or "")
            and candidate_plan.get("entry_reference")
            and candidate_plan.get("invalid_below")
            and candidate_plan.get("targets")
        ):
            canonical_ready_plan = candidate_plan
            break

    if plan:
        geometry_plan = plan
        plan_state = current_plan_state
        geometry_source = "PAPER_POSITION_RECORD"
    elif canonical_ready_plan is not None:
        geometry_plan = canonical_ready_plan
        plan_state = "READY"
        geometry_source = "CANONICAL_READY_FEED_EXACT_IDENTITY"
    else:
        geometry_plan = None
        plan_state = ""
        geometry_source = None

    plan_has_identity = bool(
        (geometry_plan or {}).get("signal_id")
        or (geometry_plan or {}).get("plan_hash")
        or (geometry_plan or {}).get("generation_id")
        or (geometry_plan or {}).get("opportunity_id")
    )
    entry_reference = (geometry_plan or {}).get("entry_reference")
    invalid_below = (geometry_plan or {}).get("invalid_below")
    try:
        entry_valid = float(entry_reference) > 0
        invalid_valid = float(invalid_below) > 0
    except (TypeError, ValueError):
        entry_valid = False
        invalid_valid = False
    raw_targets = list((geometry_plan or {}).get("targets") or [])
    valid_targets = [
        target for target in raw_targets
        if isinstance(target, dict)
        and isinstance(target.get("price"), (int, float))
        and float(target.get("price")) > 0
    ]
    plan_is_current = plan_state in {"READY", "OPEN"} and plan_has_identity
    plan_has_geometry = plan_is_current and entry_valid and invalid_valid and bool(valid_targets)
    targets = valid_targets if plan_has_geometry else []
    extended_targets = [
        {
            "label": target.get("label"),
            "level": target.get("level"),
            "price": target.get("price"),
            "return_pct": target.get("return_pct"),
            "net_return_pct": target.get("net_return_pct"),
            "rr": target.get("rr"),
        }
        for target in targets[:10]
    ]
    early_episode_id = (early_row or {}).get("episode_id")
    cache_identity = "|".join(
        [
            "SPOT_V4_WEB_CANDIDATE_DEEP_DETAIL_V1",
            wanted,
            str(source_evaluated_at or "NO_SOURCE_TIME"),
            str(opportunity_id or "NO_OPPORTUNITY"),
            str(generation_id or "NO_GENERATION"),
            str(plan_hash or "NO_PLAN"),
            str(signal_id or "NO_SIGNAL"),
            str(early_episode_id or "NO_EARLY_EPISODE"),
        ]
    )

    return {
        "model": "SPOT_V4_WEB_CANDIDATE_DEEP_DETAIL_V1",
        "schema_version": "1.0.0",
        "symbol": wanted,
        "source_evaluated_at": source_evaluated_at,
        "cache_identity": cache_identity,
        "identity": {
            "symbol": wanted,
            "opportunity_id": opportunity_id,
            "generation_id": generation_id,
            "plan_hash": plan_hash,
            "signal_id": signal_id,
            "episode_id": early_episode_id,
            "presentation_rank": (candidate or {}).get("presentation_rank"),
        },
        "detection_evidence": {
            "candidate_present": candidate is not None,
            "reasons": reasons,
            "early_spot_expansion_state": (candidate or {}).get("early_spot_expansion_state"),
            "early_spot_expansion_candidate": (candidate or {}).get("early_spot_expansion_candidate"),
            "early_spot_expansion_evidence": (candidate or {}).get("early_spot_expansion_evidence"),
            "early_evidence": {
                "available": early_row is not None,
                "episode_id": early_episode_id,
                "attention_scope": (early_row or {}).get("attention_scope"),
                "freshness_state": (early_row or {}).get("freshness_state"),
                "external_detected": early_row is not None,
                "external_first_seen_at": (early_row or {}).get("external_first_seen_at"),
                "external_last_seen_at": (early_row or {}).get("external_last_seen_at"),
                "external_peak_at": (early_row or {}).get("external_peak_at"),
                "external_runtime_first_ingested_at": (early_row or {}).get("external_runtime_first_ingested_at"),
                "external_runtime_last_ingested_at": (early_row or {}).get("external_runtime_last_ingested_at"),
                "external_event_count": int((early_row or {}).get("external_event_count") or 0),
                "external_persistent": bool(early_persistence.get("persistent")),
                "external_multi_hit": bool(early_persistence.get("multi_hit")),
                "external_sources": list((early_row or {}).get("external_sources") or [])[:8],
                "external_event_types": list((early_row or {}).get("external_event_types") or [])[:8],
                "external_peak": {
                    "micro_move_pct": (early_row or {}).get("external_peak_micro_move_pct"),
                    "alerts_this_hour": (early_row or {}).get("external_peak_alerts_this_hour"),
                    "dominant_side": (early_row or {}).get("external_peak_dominant_side"),
                    "dominant_pct": (early_row or {}).get("external_peak_dominant_pct"),
                },
                "external_current_state": (early_row or {}).get("external_current_state") or {},
                "internal_detected_now": (early_row or {}).get("internal_detected_now"),
                "internal_first_seen_at": (early_row or {}).get("internal_first_seen_at"),
                "internal_first_seen_status": (early_row or {}).get("internal_first_seen_status"),
                "internal_bridge_first_seen_at": (early_row or {}).get("internal_bridge_first_seen_at"),
                "internal_peak_at": (early_row or {}).get("internal_peak_at"),
                "internal_peak_state": (early_row or {}).get("internal_peak_state"),
                "internal_current_state": {
                    "micro_state": early_internal_current.get("micro_state"),
                    "micro_rank_1m": early_internal_current.get("micro_rank_1m"),
                    "micro_volume_ratio": early_internal_current.get("micro_volume_ratio"),
                    "micro_persistent_up": early_internal_current.get("micro_persistent_up"),
                    "sonar_state": early_internal_current.get("sonar_state"),
                    "activity_state": early_internal_current.get("activity_state"),
                    "attention_score": early_internal_current.get("attention_score"),
                    "extension_flag": early_internal_current.get("extension_flag"),
                },
                "current_bs_present": (early_row or {}).get("current_bs_present"),
                "current_bs_joined": bool((early_row or {}).get("current_bs_joined")),
                "current_opportunity_id": (early_row or {}).get("current_opportunity_id"),
                "current_generation_id": (early_row or {}).get("current_generation_id"),
                "current_generation_instance_id": (early_row or {}).get("current_generation_instance_id"),
                "current_bs_status": (early_row or {}).get("current_bs_status"),
                "current_blocker": (early_row or {}).get("current_blocker"),
                "current_blockers": list((early_row or {}).get("current_blockers") or [])[:8],
                "current_plan_available": bool((early_row or {}).get("current_plan_available")),
                "current_ready": bool((early_row or {}).get("current_ready")),
                "join_relation": (early_row or {}).get("join_relation"),
                "generation_binding_status": (early_row or {}).get("generation_binding_status"),
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "consumer_state": {
                    "available": bool(consumer_state),
                    "model": consumer_state.get("model"),
                    "exact_identity_complete": consumer_state.get("exact_identity_complete"),
                    "exact_identity_match": consumer_state.get("exact_identity_match"),
                    "signal_id": consumer_state.get("signal_id"),
                    "opportunity_id": consumer_state.get("opportunity_id"),
                    "generation_id": consumer_state.get("generation_id"),
                    "plan_hash": consumer_state.get("plan_hash"),
                    "canonical_plan_status": consumer_state.get("canonical_plan_status"),
                    "canonical_ready": consumer_state.get("canonical_ready"),
                    "canonical_plan_geometry_available": consumer_state.get(
                        "canonical_plan_geometry_available"
                    ),
                    "paper_signal_present": consumer_state.get("paper_signal_present"),
                    "paper_admission_state": consumer_state.get("paper_admission_state"),
                    "paper_position_state": consumer_state.get("paper_position_state"),
                    "paper_rejection_reasons": list(
                        consumer_state.get("paper_rejection_reasons") or []
                    )[:16],
                    "fast_admission_lifecycle_state": consumer_state.get(
                        "fast_admission_lifecycle_state"
                    ),
                    "current_fast_strength_episode_id": consumer_state.get(
                        "current_fast_strength_episode_id"
                    ),
                    "pending_decision_state": consumer_state.get(
                        "pending_decision_state"
                    ),
                    "consumer_actionability_state": consumer_state.get(
                        "consumer_actionability_state"
                    ),
                    "source_errors": list(consumer_state.get("source_errors") or [])[:4],
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "presentation_only": True,
                },
            },
            "sonar": {
                "current_state": (sonar_row or {}).get("sonar_state"),
                "current_score": (sonar_row or {}).get("attention_score"),
                "current_pulse": (sonar_row or {}).get("sonar_pulse_label"),
                "first_seen_at": (sonar_row or {}).get("first_seen_at"),
                "last_seen_at": (sonar_row or {}).get("last_seen_at"),
                "peak_state": (peak or {}).get("peak_state"),
                "peak_score": (peak or {}).get("peak_score"),
                "peak_detected_at": (peak or {}).get("peak_detected_at"),
                "peak_evidence_flags": list((peak or {}).get("peak_evidence_flags") or [])[:12],
            },
            "market_mover": {
                "gainer_rank_1h": mover.get("gainer_rank_1h"),
                "gainer_rank_4h": mover.get("gainer_rank_4h"),
                "gainer_rank_24h": mover.get("gainer_rank_24h"),
                "gainer_rank_delta_1h": mover.get("gainer_rank_delta_1h"),
                "gainer_rank_delta_4h": mover.get("gainer_rank_delta_4h"),
                "gainer_rank_delta_24h": mover.get("gainer_rank_delta_24h"),
                "window_alignment": mover.get("window_alignment"),
            },
        },
        "full_structure": {
            "structure_4h": (candidate or {}).get("structure_4h"),
            "structure_1h": (candidate or {}).get("structure_1h"),
            "score_structure": (candidate or {}).get("score_structure"),
            "score_flow": (candidate or {}).get("score_flow"),
            "score_freshness": (candidate or {}).get("score_freshness"),
            "score_relative_strength": (candidate or {}).get("score_relative_strength"),
            "score_room": (candidate or {}).get("score_room"),
            "score_liquidity": (candidate or {}).get("score_liquidity"),
            "rs_24h_vs_btc_pct": (candidate or {}).get("rs_24h_vs_btc_pct"),
            "rs_7d_vs_btc_pct": (candidate or {}).get("rs_7d_vs_btc_pct"),
            "flow_state": (candidate or {}).get("flow_state"),
            "freshness_state": (candidate or {}).get("freshness_state"),
            "room_to_30d_high_pct": (candidate or {}).get("room_to_30d_high_pct"),
            "volume_accel_1h": (candidate or {}).get("volume_accel_1h"),
            "volume_accel_4h": (candidate or {}).get("volume_accel_4h"),
            "taker_buy_ratio_1h": (candidate or {}).get("taker_buy_ratio_1h"),
            "structure_reasons": structure_reasons,
            "root_blocker": root_blocker,
            "blocker_chain": blocker_chain,
        },
        "extended_targets": {
            "available": bool(plan_has_geometry and extended_targets),
            # Independent plan source identity: top-level detail.identity may
            # preferentially follow a Rotation candidate of another generation.
            # Consumers must not join target geometry to that mixed identity.
            "plan_identity": {
                "opportunity_id": (geometry_plan or {}).get("opportunity_id"),
                "generation_id": (geometry_plan or {}).get("generation_id"),
                "signal_id": (geometry_plan or {}).get("signal_id"),
                "plan_hash": (geometry_plan or {}).get("plan_hash"),
            } if plan_has_geometry else None,
            "geometry_source": geometry_source if plan_has_geometry else None,
            "reason": None if plan_has_geometry and extended_targets else "NO_CURRENT_PLAN_GEOMETRY",
            "plan_state": plan_state if plan_is_current else None,
            "entry_reference": entry_reference if plan_has_geometry else None,
            "invalid_below": invalid_below if plan_has_geometry else None,
            "risk_pct": (geometry_plan or {}).get("risk_pct") if plan_has_geometry else None,
            "highest_tp_hit": (geometry_plan or {}).get("highest_tp_hit") if plan_has_geometry else None,
            "target_count": (geometry_plan or {}).get("target_count") if plan_has_geometry else None,
            "targets": extended_targets,
            "truncated": len(targets) > len(extended_targets),
        },
        "canonical_ready_plan": canonical_ready_plan,
        "ui": {
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "presentation_only": True,
            "lazy_loaded": True,
            "max_sections": 3,
            "deep_actions": ["detection", "structure", "targets"],
            "history_dump": False,
            "research_dump": False,
        },
    }


def _normalize_workspace_symbol(symbol: str) -> str:
    raw = "".join(str(symbol or "").strip().upper().split())
    if not raw or not raw.isalnum() or len(raw) > 32:
        raise ValueError("INVALID_SYMBOL")
    normalized = raw if raw.endswith("USDT") else f"{raw}USDT"
    if normalized == "USDT" or len(normalized) <= 4:
        raise ValueError("INVALID_SYMBOL")
    return normalized


# P4 existing Candidate Workspace: bounded, GET-only operator-requested history.
# Source authority is unchanged. Never scan these journals during live-root polling.
_P4_HISTORY_SOURCES = {
    "FAST_STRENGTH": "spot_v4_fast_strength_ingress_v1",
    "SONAR_DECISION": "spot_v4_sonar_entry_decision_v1",
    "SONAR_QUALIFICATION": "spot_v4_sonar_fast_qualification_v1",
    "UNIFIED_OPPORTUNITY": "spot_v4_unified_opportunity_v1",
    "GENERATION": "spot_v4_unified_generation_requalification_v1",
    "CANONICAL_PLAN": "spot_v4_canonical_bs_plan_ready_v1",
}
_P4_HISTORY_MAX_BYTES_PER_SOURCE = 32 * 1024 * 1024
_P4_HISTORY_MAX_EVENTS_PER_SOURCE = 3000


def _p4_history_files(research_root: Path):
    """Fixed, audited event-journal allowlist; no user-controlled file paths."""
    return tuple(
        (name, research_root / folder / "events.jsonl")
        for name, folder in _P4_HISTORY_SOURCES.items()
    )


def _p4_history_fingerprint(research_root: Path):
    files = _p4_history_files(research_root)
    result = []
    for name, path in files:
        try:
            st = path.stat()
            result.append((name, st.st_size, st.st_mtime_ns))
        except OSError:
            result.append((name, None, None))
    return tuple(result)


@lru_cache(maxsize=10)
def _p4_history_project(symbol: str, research_root: str, fingerprint: tuple):
    import collections
    import time as _time
    source_coverage = []
    results = []
    for name, path in _p4_history_files(Path(research_root)):
        matches = collections.deque(maxlen=_P4_HISTORY_MAX_EVENTS_PER_SOURCE)
        total_matches = 0
        truncated = False
        status = "AVAILABLE"
        earliest = None
        latest = None
        try:
            with path.open("rb") as handle:
                size = handle.seek(0, 2)
                start = max(0, size - _P4_HISTORY_MAX_BYTES_PER_SOURCE)
                if start:
                    handle.seek(start)
                    handle.readline()  # incomplete first line: not a valid event
                    truncated = True
                else:
                    handle.seek(0)
                for raw in handle:
                    try:
                        event = json.loads(raw)
                    except (ValueError, UnicodeDecodeError):
                        truncated = True
                        continue
                    if event.get("symbol") != symbol:
                        continue
                    at = str(event.get("observed_at") or "")
                    if not at:
                        truncated = True
                        continue
                    earliest = min(earliest, at) if earliest else at
                    latest = max(latest, at) if latest else at
                    total_matches += 1
                    if total_matches > _P4_HISTORY_MAX_EVENTS_PER_SOURCE:
                        truncated = True
                    # Keep original source identity only; never attach a
                    # historical Sonar decision to a generation by symbol.
                    matches.append({
                        "source": name,
                        "observed_at": at,
                        "event": str(event.get("event") or event.get("event_type") or "OBSERVED")[:85],
                        "from": str(event.get("from") or "")[:85] or None,
                        "to": str(event.get("to") or event.get("sonar_state") or "")[:85] or None,
                        "fast_episode_id": event.get("episode_id") if name == "FAST_STRENGTH" else None,
                        "sonar_decision_id": event.get("decision_id") if name == "SONAR_DECISION" else None,
                        "opportunity_id": event.get("opportunity_id") if name in ("UNIFIED_OPPORTUNITY", "GENERATION", "CANONICAL_PLAN") else None,
                        "generation_id": event.get("generation_id") if name in ("GENERATION", "CANONICAL_PLAN") else None,
                        "signal_id": event.get("signal_id") if name == "CANONICAL_PLAN" else None,
                        "plan_hash": event.get("plan_hash") if name == "CANONICAL_PLAN" else None,
                        "historical_detection_price": None,
                        "price_source": "HISTORICAL_PRICE_UNAVAILABLE",
                        "exact_cross_source_link": False,
                        "authority": "HISTORICAL_CANONICAL_EVENT_ONLY" if name == "CANONICAL_PLAN" else "OBSERVATION_ONLY",
                    })
        except OSError:
            status = "EVIDENCE_UNAVAILABLE"
            truncated = True
        source_coverage.append({
            "source": name, "status": status,
            "oldest_observed_at_in_inspected_bytes": earliest,
            "latest_observed_at_in_inspected_bytes": latest,
            "events_for_symbol_in_inspected_bytes": total_matches,
            "scan_truncated_or_limited": truncated,
        })
        results.extend(matches)
    results.sort(key=lambda x: (x["observed_at"], x["source"], x["event"]), reverse=True)
    return tuple(results), tuple(source_coverage)


def _p4_recent_observed_status_timeline(events, max_days=5, max_events=15):
    """Small cross-day *historical* source excerpt, not a priority/READY engine.

    The UI's main summary previously selected 3 records from only the latest
    paginated 40-event window. Repetitive minute Sonar/FAST journal rows could
    hide earlier reclaim/WAIT transitions. This projection selects up to three
    source events per WIB day from the existing bounded retained journal
    projection, without combining identities, computing prices, or authorizing
    trading. The full original history stays paginated and unchanged.
    """
    from collections import defaultdict
    from datetime import datetime, timedelta, timezone

    WIB = timezone(timedelta(hours=7))
    now = datetime.now(timezone.utc)
    valid = []
    for row in events:
        if not isinstance(row, dict):
            continue
        try:
            at = datetime.fromisoformat(str(row.get("observed_at", "")).replace("Z", "+00:00"))
            if at.tzinfo is None or at > now + timedelta(minutes=1):
                continue
        except (ValueError, TypeError, OverflowError):
            continue
        valid.append((at.astimezone(timezone.utc), row))
    if not valid:
        return []

    last_day = max(at for at, _ in valid).astimezone(WIB).date()
    first_day = last_day - timedelta(days=max_days-1)
    groups = defaultdict(list)
    for at, row in valid:
        day = at.astimezone(WIB).date()
        if first_day <= day <= last_day:
            groups[day].append((at, row))

    chosen = []
    for day in sorted(groups):
        items = sorted(groups[day], key=lambda pair: pair[0])
        sonar = [r for _, r in items if r.get("source") == "SONAR_DECISION"
                 and r.get("event") == "ENTRY_DECISION_CHANGED" and r.get("to")]
        non_sonar = [
            r for _, r in items
            if (r.get("source") == "FAST_STRENGTH" and "OPENED" in str(r.get("event")))
            or (r.get("source") == "UNIFIED_OPPORTUNITY" and r.get("event") == "OPPORTUNITY_CREATED")
            or (r.get("source") == "GENERATION" and r.get("event") == "GENERATION_LIFECYCLE_INITIALIZED")
        ]
        daily = []
        def add(row):
            if row is not None and not any(row is already for already in daily):
                daily.append(row)

        if sonar:
            add(sonar[0])
            changed = next((r for r in sonar[1:]
                            if r.get("to") != sonar[0].get("to")
                            and r.get("from") != r.get("to")), None)
            add(changed or (non_sonar[0] if non_sonar else None))
            add(sonar[-1])
        else:
            add(non_sonar[0] if non_sonar else items[0][1])
            add(non_sonar[-1] if len(non_sonar) > 1 else None)
            add(items[-1][1])
        chosen.extend(daily[:3])

    # Source-labeled, timestamped events only. No invented market price,
    # reconstructed lineage, inferred MEDIUM lane or BUY/READY status.
    chosen.sort(key=lambda row: str(row["observed_at"]))
    return chosen[-max_events:]


def _p4_reconciliation_current_membership(snapshot: dict, symbol: str):
    """Current reconciliation membership is NOT equivalent to READY/admission.

    Fail closed with unknown when the reconciliation source is absent/malformed.
    The Workspace's older `bs.current_candidate` means another narrower
    consumer's membership and must not be used as a proxy for this source.
    """
    reconciliation = snapshot.get("candidate_reconciliation")
    rows = reconciliation.get("rows") if isinstance(reconciliation, dict) else None
    if not isinstance(rows, list):
        return None
    return any(isinstance(row, dict) and row.get("symbol") == symbol for row in rows)


@app.get("/api/v2/candidate-workspace/{symbol}/history")
def candidate_workspace_detection_history(symbol: str, offset: int = 0, limit: int = 40, source: str = "ALL", day: str = ""):
    try:
        normalized = _normalize_workspace_symbol(symbol)
    except ValueError:
        return JSONResponse(status_code=400, content={"detail": "INVALID_SYMBOL"})
    if offset < 0 or offset > 18000 or limit < 1 or limit > 60:
        return JSONResponse(status_code=400, content={"detail": "INVALID_BOUNDED_PAGE"})
    if source not in ("ALL", *_P4_HISTORY_SOURCES.keys()):
        return JSONResponse(status_code=400, content={"detail": "INVALID_SOURCE_FILTER"})
    if day:
        from datetime import date
        try:
            if len(day) != 10 or date.fromisoformat(day).isoformat() != day:
                raise ValueError("INVALID_DAY")
        except (ValueError, TypeError):
            return JSONResponse(status_code=400, content={"detail": "INVALID_WIB_DAY"})
    fingerprint = _p4_history_fingerprint(RESEARCH)
    events, coverage = _p4_history_project(normalized, str(RESEARCH), fingerprint)
    historical_timeline = _p4_recent_observed_status_timeline(events)
    if source != "ALL":
        events = tuple(row for row in events if row["source"] == source)
        coverage = tuple(row for row in coverage if row["source"] == source)
    if day:
        from datetime import datetime, timedelta, timezone
        WIB = timezone(timedelta(hours=7))
        def in_wib_day(row):
            try:
                t = datetime.fromisoformat(str(row["observed_at"]).replace("Z", "+00:00"))
                return t.tzinfo is not None and t.astimezone(WIB).date().isoformat() == day
            except (ValueError, TypeError, OverflowError, KeyError):
                return False
        events = tuple(row for row in events if in_wib_day(row))
    matches = len(events) if day else sum(row["events_for_symbol_in_inspected_bytes"] for row in coverage)
    any_truncated = any(x["scan_truncated_or_limited"] for x in coverage)
    return {
        "model": "SPOT_V4_CANDIDATE_WORKSPACE_DISCOVERY_HISTORY_P4_V1",
        "symbol": normalized,
        "scope": "RETAINED_EVENT_JOURNALS_ONLY",
        "history_status": "EVIDENCE_UNAVAILABLE" if not matches else "PARTIAL" if any_truncated else "AVAILABLE_WITHIN_RETAINED_JOURNALS",
        "historical_timeline": historical_timeline,
        "historical_timeline_scope": "SOURCE_EVENT_EXCERPT_LAST_5_WIB_DAYS",
        "historical_timeline_authority": "OBSERVATION_ONLY",
        "cross_source_identity_join": "UNLINKED_UNLESS_EXACT_SOURCE_IDS",
        "historical_price_status": "HISTORICAL_PRICE_UNAVAILABLE",
        "current_ready_authority": "NONE",
        "execution_effect": "NONE",
        "read_only": True,
        "coverage": coverage,
        "selected_source": source,
        "selected_wib_day": day or None,
        "events": events[offset:offset+limit],
        "returned": len(events[offset:offset+limit]),
        "total_retained_in_projection": len(events),
        "offset": offset,
        "limit": limit,
        "has_more": offset + limit < len(events),
        "notice": "Earliest means earliest recorded in scanned retained source, not first-ever. Historical Sonar/FAST events do not prove actionable current entry or price.",
    }


def _p1_workspace_detection_from_reconciliation(snapshot: dict, detail: dict, symbol: str) -> dict:
    """Read one already-validated BS reconciliation owner, never a symbol-only join."""
    unavailable = {"status": "UNAVAILABLE_EXACT_CURRENT_OWNER", "first_seen_at": None,
                   "movement_stage_current": None, "movement_stage_previous": None,
                   "movement_stage_as_of": None, "movement_stage_status": "UNAVAILABLE",
                   "movement_stage_history": [], "current_structure": {},
                   "current_qualification": {},
                   "native_pattern_lane_watch": None, "next_trigger": None,
                   "decision_authority": "NONE", "canonical_ready": False}
    root = snapshot.get("candidate_reconciliation") or {}
    if not isinstance(root, dict) or (snapshot.get("ui") or {}).get("status") != "FRESH":
        return unavailable
    # Source freshness is independent from the older genuine first-seen time.
    asof = root.get("evaluated_at")
    try:
        from datetime import datetime, timezone
        parsed = datetime.fromisoformat(str(asof).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return unavailable
        elapsed = (datetime.now(timezone.utc) - parsed.astimezone(timezone.utc)).total_seconds()
        if not 0 <= elapsed <= 900:
            return unavailable
    except (ValueError, TypeError, OverflowError):
        return unavailable
    identity = detail.get("identity") or {}
    if not isinstance(identity, dict):
        return unavailable
    detail_oid = identity.get("opportunity_id")
    rows = root.get("rows") or []
    if not isinstance(rows, list):
        return unavailable
    # Select exactly ONE *already-reconciled current BS row* for browsing.
    # This is not a cross-source symbol join: original Unified BS binds its
    # own Opportunity + episode in candidate_reconciliation before this point.
    matching = [row for row in rows if isinstance(row, dict) and row.get("symbol") == symbol]
    if len(matching) != 1:
        return unavailable
    row = matching[0]
    oid = row.get("opportunity_id")
    if not isinstance(oid, str) or not oid:
        return unavailable
    if detail_oid:
        # A claimed deep-detail identity must match, never silently fall back.
        if detail_oid != oid:
            return unavailable
    else:
        # Non-Primary may lack a deep-detail identity even while original BS
        # current Opportunity and native receipt are fully verified. Only use
        # this scoped fallback with exact Unified BS owner + positive episode.
        # Refuse orphaned plan identity, rotation-only, or shadow/symbol-only.
        if (identity.get("signal_id") or identity.get("plan_hash") or
            row.get("identity_quality") != "EXACT_OPPORTUNITY" or
            "PURE_BS" not in (row.get("source_membership") or []) or
            type(row.get("episode_index")) is not int or row["episode_index"] < 1 or
            row.get("first_seen_scope") != "UNIFIED_BS_OBSERVED_WINDOW"):
            return unavailable
    detail_gen = identity.get("generation_id")
    native = row.get("native_pattern_lane_watch") if (
        row.get("native_watch_status") == "EXACT_CURRENT_OWNER_WATCH_ONLY") else None
    if (not isinstance(native, dict) or native.get("opportunity_id") != oid or
        type(row.get("episode_index")) is not int or
        native.get("episode_index") != row.get("episode_index") or
        (row.get("generation_id") is not None and
         native.get("generation_id") != row.get("generation_id")) or
        (detail_gen is not None and native.get("generation_id") != detail_gen)):
        native = None
    # The broad reconciliation row may have generation_id=null while its
    # already four-source-verified Native receipt and the deep-detail source
    # agree on the active Generation. Permit that exact pair for WATCH only;
    # reject any positive conflicting generation, missing Native or mismatch.
    if detail_gen is not None and row.get("generation_id") != detail_gen:
        if row.get("generation_id") is not None or native is None:
            return unavailable
    valid_first = (row.get("first_seen_scope") == "UNIFIED_BS_OBSERVED_WINDOW"
                   and isinstance(row.get("first_seen_at"), str))
    history = row.get("movement_stage_history")
    explanation = row.get("operational_explanation") or {}
    next_evidence = explanation.get("next") if isinstance(explanation, dict) else {}
    return {"status": "EXACT_CURRENT_BS_OBSERVATIONAL",
            "opportunity_id": oid, "generation_id": row.get("generation_id"),
            "episode_index": row.get("episode_index"),
            "identity_source": ("CURRENT_DEEP_DETAIL_EXACT_BS" if detail_oid
                                else "CURRENT_UNIFIED_BS_EXACT_OPPORTUNITY_EPISODE"),
            "source_evaluated_at": asof,
            "first_seen_at": row.get("first_seen_at") if valid_first else None,
            "first_seen_scope": row.get("first_seen_scope"),
            "movement_stage_current": row.get("movement_stage_current"),
            "movement_stage_previous": row.get("movement_stage_previous"),
            "movement_stage_as_of": row.get("movement_stage_as_of"),
            "movement_stage_status": row.get("movement_stage_status"),
            "movement_stage_source_close_time": row.get("movement_stage_source_close_time"),
            "movement_stage_history": history[-6:] if isinstance(history, list) else [],
            "movement_stage_history_scope": row.get("movement_stage_history_scope"),
            "current_structure": deepcopy(row.get("current_structure") or {}),
            "current_qualification": deepcopy(row.get("current_qualification") or {}),
            "current_disposition": row.get("current_disposition"),
            "current_blocker": row.get("current_blocker"),
            "current_blockers": list(row.get("current_blockers") or []),
            "pure_bs_current_move_pct": row.get("pure_bs_current_move_pct"),
            "pure_bs_peak_move_pct": row.get("pure_bs_peak_move_pct"),
            "pure_bs_move_as_of": row.get("pure_bs_move_as_of"),
            "native_pattern_lane_watch": native, "native_watch_status": (
                "EXACT_CURRENT_OWNER_WATCH_ONLY" if native else "UNAVAILABLE"),
            "next_trigger": next_evidence.get("text") if isinstance(next_evidence, dict) else None,
            "decision_authority": "NONE", "canonical_ready": False}


@app.get("/api/v2/candidate-workspace/{symbol}")
def candidate_workspace_context(symbol: str):
    model = "SPOT_V4_CANDIDATE_WORKSPACE_SHELL_V1"
    try:
        normalized = _normalize_workspace_symbol(symbol)
        payload = _snapshot_cached()
        _ensure_market_mover_stream_started(payload)
        payload = _project_fresh_btc_usdt_price(payload)
        # Background mover stream already fetches Binance exchangeInfo.
        # Empty validated universe stays fail-closed (503), no slow sync duplicate.
        symbol_status = MARKET_MOVER_STREAM.symbol_status(normalized, refresh_if_empty=False)

        if not symbol_status.get("universe_ready"):
            return JSONResponse(
                status_code=503,
                content={
                    "model": model,
                    "symbol": normalized,
                    "detail": "SPOT_SYMBOL_UNIVERSE_UNAVAILABLE_FAIL_CLOSED",
                    "symbol_status": symbol_status,
                    "ui": {
                        "decision_authority": "NONE",
                        "execution_effect": "NONE",
                        "presentation_only": True,
                        "browser_binance_connections": 0,
                    },
                },
            )
        if not symbol_status.get("supported"):
            return JSONResponse(
                status_code=404,
                content={
                    "model": model,
                    "symbol": normalized,
                    "detail": "UNSUPPORTED_OR_INVALID_SPOT_USDT_SYMBOL",
                    "symbol_status": symbol_status,
                    "ui": {
                        "decision_authority": "NONE",
                        "execution_effect": "NONE",
                        "presentation_only": True,
                        "browser_binance_connections": 0,
                    },
                },
            )

        detail = _candidate_deep_detail_payload(normalized)
        detection = detail.get("detection_evidence") or {}
        early = detection.get("early_evidence") or {}
        plan = detail.get("extended_targets") or {}
        stream = MARKET_MOVER_STREAM.snapshot(top_n=1)
        freshness = stream.get("freshness") or {}
        candidate_present = bool(
            detection.get("candidate_present")
            or early.get("current_bs_present") is True
        )
        plan_available = bool(
            plan.get("available")
            or detail.get("identity", {}).get("plan_hash")
            or detail.get("identity", {}).get("signal_id")
        )
        # P4: derive current membership only from this snapshot's reconciliation.
        # Never infer it from the narrower BS candidate flag or old journal rows.
        reconciliation_root = payload.get("candidate_reconciliation")
        reconciliation_asof = (
            reconciliation_root.get("evaluated_at")
            if isinstance(reconciliation_root, dict)
            else None
        )
        detection_lifecycle = _p1_workspace_detection_from_reconciliation(
            payload, detail, normalized
        )
        return {
            "model": model,
            "schema_version": "1.0.0",
            "symbol": normalized,
            "source_evaluated_at": detail.get("source_evaluated_at"),
            "symbol_status": symbol_status,
            "market_reference": payload.get("market_reference") or {},
            "market_stream": {
                "status": "LIVE" if freshness.get("ready") and not freshness.get("stale") else "WARNING",
                "freshness": freshness,
            },
            "bs": {
                "current_candidate": candidate_present,
                "current_reconciliation_member": _p4_reconciliation_current_membership(
                    payload, normalized
                ),
                "current_reconciliation_evaluated_at": reconciliation_asof,
                "detection_lifecycle": detection_lifecycle,
                "current_plan": "AVAILABLE" if plan_available else "NONE",
                "source_status": (payload.get("ui") or {}).get("status"),
                "source_evaluated_at": (payload.get("ui") or {}).get("source_evaluated_at"),
            },
            "open_count": len(payload.get("open_positions") or []),
            "candidate_detail": detail,
            "ui": {
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "charts_active": False,
                "alerts_active": True,
                "alerts_model": "SPOT_V4_BROWSER_LOCAL_ALERT1_V1",
                "custom_plan_active": True,
                "custom_plan_model": "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1",
                "custom_plan_supported_schemas": [
                    "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1",
                    "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V2",
                ],
                "browser_binance_connections": 0,
            },
        }
    except ValueError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "model": model,
                "symbol": str(symbol or "").upper(),
                "detail": str(exc),
                "ui": {
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "presentation_only": True,
                    "browser_binance_connections": 0,
                },
            },
        )
    except (Unavailable, OSError, json.JSONDecodeError, TypeError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": model,
                "symbol": str(symbol or "").upper(),
                "detail": f"CANDIDATE_WORKSPACE_UNAVAILABLE:{type(exc).__name__}",
                "ui": {
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "presentation_only": True,
                    "browser_binance_connections": 0,
                },
            },
        )


@app.get("/api/v2/candidate-alert-snapshot/{symbol}")
def candidate_alert_snapshot(symbol: str, opportunity_id: str | None = None, reconciliation_only: bool = False):
    model = "SPOT_V4_CANDIDATE_ALERT_SNAPSHOT_V1"
    try:
        normalized = _normalize_workspace_symbol(symbol)
        payload = _snapshot_cached()
        if not reconciliation_only:
            producer_movers = payload.get("market_movers") or {}
            if not isinstance(producer_movers, dict):
                producer_movers = {}
            MARKET_MOVER_STREAM.ensure_started(producer_movers)
            symbol_status = MARKET_MOVER_STREAM.symbol_status(normalized, refresh_if_empty=True)
            if not symbol_status.get("universe_ready"):
                return JSONResponse(status_code=503, content={
                    "model": model,
                    "symbol": normalized,
                    "detail": "SPOT_SYMBOL_UNIVERSE_UNAVAILABLE_FAIL_CLOSED",
                    "ui": {
                        "decision_authority": "NONE",
                        "execution_effect": "NONE",
                        "presentation_only": True,
                        "browser_binance_connections": 0,
                    },
                })
            if not symbol_status.get("supported"):
                return JSONResponse(status_code=404, content={
                    "model": model,
                    "symbol": normalized,
                    "detail": "UNSUPPORTED_OR_INVALID_SPOT_USDT_SYMBOL",
                    "ui": {
                        "decision_authority": "NONE",
                        "execution_effect": "NONE",
                        "presentation_only": True,
                        "browser_binance_connections": 0,
                    },
                })

        if reconciliation_only:
            market = {
                "model": "SPOT_V4_CANDIDATE_ALERT_PRICE_V1",
                "schema_version": "1.0.0",
                "symbol": normalized,
                "price": None,
                "observed_at_utc": None,
                "age_ms": None,
                "stale": True,
                "fetch_error": "SKIPPED_RECONCILIATION_ONLY",
                "source": "NOT_REQUESTED",
                "source_endpoint_class": "NONE",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "browser_binance_connections": 0,
                "cache": {
                    "hit": False,
                    "ttl_seconds": 2.0,
                    "stale_after_seconds": 10.0,
                },
            }
        else:
            try:
                market = SPOT_ALERT_PRICE_CACHE.snapshot(normalized)
            except AlertPriceError as exc:
                market = {
                    "model": "SPOT_V4_CANDIDATE_ALERT_PRICE_V1",
                    "schema_version": "1.0.0",
                    "symbol": normalized,
                    "price": None,
                    "observed_at_utc": None,
                    "age_ms": None,
                    "stale": True,
                    "fetch_error": str(exc),
                    "source": "BINANCE_SPOT_REST_SYMBOL_PRICE_TICKER",
                    "source_endpoint_class": "GET_API_V3_TICKER_PRICE",
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "browser_binance_connections": 0,
                    "cache": {
                        "hit": False,
                        "ttl_seconds": 2.0,
                        "stale_after_seconds": 10.0,
                    },
                }
        candidates = payload.get("rotation_candidates") or []
        ready_rows = payload.get("ready_pending_positions") or []
        open_rows = payload.get("open_positions") or []
        candidate = next(
            (row for row in candidates if str(row.get("symbol") or "").upper() == normalized),
            None,
        )
        ready = next(
            (
                row for row in ready_rows
                if str(row.get("symbol") or "").upper() == normalized
                and str(row.get("position_state") or "").upper() == "READY"
            ),
            None,
        )
        opened = next(
            (
                row for row in open_rows
                if str(row.get("symbol") or "").upper() == normalized
            ),
            None,
        )
        current = opened or ready or candidate or {}
        state = (
            str((opened or {}).get("position_state") or "OPEN").upper()
            if opened
            else "READY" if ready else "CANDIDATE" if candidate else "NONE"
        )
        source_ui = payload.get("ui") or {}
        source_status = str(source_ui.get("status") or "").upper()

        requested_opportunity_id = str(opportunity_id or "").strip()
        reconciliation_root = payload.get("candidate_reconciliation") or {}
        reconciliation_rows = reconciliation_root.get("rows") or []
        symbol_reconciliation = [
            row for row in reconciliation_rows
            if isinstance(row, dict)
            and str(row.get("symbol") or "").upper() == normalized
        ]
        if requested_opportunity_id:
            reconciliation = next(
                (
                    row for row in symbol_reconciliation
                    if str(row.get("opportunity_id") or "") == requested_opportunity_id
                ),
                None,
            )
        elif len(symbol_reconciliation) == 1:
            reconciliation = symbol_reconciliation[0]
        else:
            reconciliation = None
        reconciliation_snapshot = {
            "available": reconciliation is not None,
            "exact_identity": bool(
                reconciliation is not None
                and requested_opportunity_id
                and str(reconciliation.get("opportunity_id") or "") == requested_opportunity_id
            ),
            "requested_opportunity_id": requested_opportunity_id or None,
            "opportunity_id": reconciliation.get("opportunity_id") if reconciliation else None,
            "generation_id": reconciliation.get("generation_id") if reconciliation else None,
            "current_disposition": reconciliation.get("current_disposition") if reconciliation else None,
            "operational_explanation": deepcopy(reconciliation.get("operational_explanation") or {}) if reconciliation else {},
            "identity_quality": reconciliation.get("identity_quality") if reconciliation else None,
            "evaluated_at": reconciliation.get("evaluated_at") if reconciliation else None,
            "stale": source_status != "FRESH" or reconciliation is None,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
        return {
            "model": model,
            "schema_version": "1.0.0",
            "symbol": normalized,
            "captured_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "market": market,
            "reconciliation": reconciliation_snapshot,
            "bs": {
                "state": state,
                "candidate_present": candidate is not None,
                "ready_present": ready is not None,
                "open_present": opened is not None,
                "source_status": source_status or "UNKNOWN",
                "source_evaluated_at": source_ui.get("source_evaluated_at"),
                "stale": source_status != "FRESH",
                "signal_id": current.get("signal_id"),
                "plan_hash": current.get("plan_hash"),
                "generation_id": current.get("generation_id"),
                "opportunity_id": current.get("opportunity_id"),
                "entry_reference": current.get("entry_reference") if ready else None,
                "invalid_below": current.get("invalid_below") if ready else None,
            },
            "ui": {
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "alert_storage": "BROWSER_LOCAL_ONLY",
                "supported_bs_alert_states": ["READY"],
                "browser_binance_connections": 0,
                "bs_mutation": False,
                "ready_mutation": False,
                "paper_mutation": False,
                "telegram_mutation": False,
                "be_mutation": False,
                "live_order_mutation": False,
            },
        }
    except ValueError as exc:
        return JSONResponse(status_code=400, content={
            "model": model,
            "symbol": str(symbol or "").upper(),
            "detail": str(exc),
            "ui": {
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "browser_binance_connections": 0,
            },
        })
    except (AlertPriceError, Unavailable, OSError, json.JSONDecodeError, TypeError) as exc:
        return JSONResponse(status_code=503, content={
            "model": model,
            "symbol": str(symbol or "").upper(),
            "detail": f"CANDIDATE_ALERT_SNAPSHOT_UNAVAILABLE:{type(exc).__name__}",
            "ui": {
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "browser_binance_connections": 0,
            },
        })


def _same_origin_manual_action(request: Request) -> bool:
    origin = str(request.headers.get("origin") or "").strip()
    if not origin:
        return True
    host = str(request.headers.get("host") or "").strip()
    return origin in {f"http://{host}", f"https://{host}"}


@app.post("/api/v2/custom-signal/manual-event")
async def custom_signal_manual_event(
    request: Request,
    body: dict[str, object] = Body(...),
):
    if not _same_origin_manual_action(request):
        return JSONResponse(
            status_code=403,
            content={
                "model": "SPOT_V4_CUSTOM_SIGNAL_INTAKE_V1",
                "status": "REJECTED",
                "detail": "SAME_ORIGIN_REQUIRED",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            },
        )
    try:
        event = enqueue_custom_signal(
            CUSTOM_SIGNAL_ROOT,
            action=str(body.get("action") or ""),
            raw_alert=body.get("alert"),
        )
        return {
            "model": event["model"],
            "schema_version": event["schema_version"],
            "status": "QUEUED",
            "event_id": event["event_id"],
            "action": event["action"],
            "symbol": event["alert"]["symbol"],
            "alert_type": event["alert"]["alert_type"],
            "telegram_topic": "Custom Signal",
            "evaluation_scope": "CUSTOM_SIGNAL_ONLY",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "canonical_bs_mutation": False,
            "canonical_signal_dev_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
    except CustomSignalValidationError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "model": "SPOT_V4_CUSTOM_SIGNAL_INTAKE_V1",
                "status": "REJECTED",
                "detail": str(exc),
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            },
        )


@app.get("/api/v2/custom-signal/feed")
def custom_signal_notifications(limit: int = 20):
    try:
        custom_payload = custom_signal_feed(CUSTOM_SIGNAL_ROOT, limit=limit)
        try:
            active_focused = _focused_position_store().read_active()
            active_focused_ids = {
                str(row.get("focused_position_id") or "")
                for row in active_focused
                if str(row.get("focused_position_id") or "")
            }
            active_filter_status = "ACTIVE_REGISTRY_FRESH"
        except (
            FocusedPositionStoreError,
            FocusedPositionValidationError,
            OSError,
            json.JSONDecodeError,
            TypeError,
            ValueError,
        ):
            # Fail closed for Focused presentation only. Custom Signal rows
            # remain available even if the manual-position registry is unreadable.
            active_focused_ids = set()
            active_filter_status = "ACTIVE_REGISTRY_UNAVAILABLE_FAIL_CLOSED"
        focused_payload = focused_live_alert_feed(
            event_path=FOCUSED_EVENT_PROJECTION,
            compact_snapshot_path=FOCUSED_INTELLIGENCE_SNAPSHOT,
            limit=limit,
            active_position_ids=active_focused_ids,
            active_position_filter_status=active_filter_status,
        )
        return merge_live_alert_rows(
            custom_payload,
            focused_payload,
            limit=limit,
        )
    except (CustomSignalValidationError, OSError, TypeError, ValueError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": "SPOT_V4_CUSTOM_SIGNAL_FEED_V1",
                "status": "UNAVAILABLE",
                "detail": f"CUSTOM_SIGNAL_FEED_UNAVAILABLE:{type(exc).__name__}",
                "rows": [],
                "evaluation": {},
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "signal_dev_mixed": False,
            },
        )



@app.get("/api/v2/custom-signal/revalidation/{custom_alert_id}")
def custom_signal_post_alert_revalidation(custom_alert_id: str):
    """Fail-closed manual pre-BUY review; historical macro != current market."""
    try:
        # Resolve the actual immutable server record, not a browser-only trigger.
        from .custom_focused_handoff_v1 import _read_signal, _triggered_custom_plan, macro_at_trigger
        signal = _read_signal(CUSTOM_SIGNAL_ROOT, custom_alert_id)
        if not _triggered_custom_plan(signal):
            raise ManualHandoffError("ALERT_NOT_TRIGGERED_CUSTOM_PLAN")
        current_btc = current_btc_watch_gate(
            read_compact_snapshot(FOCUSED_INTELLIGENCE_SNAPSHOT)
        )
        at_trigger = macro_at_trigger(signal)
        btc_status = current_btc["status"]
        # Neither fresh BTC nor an old historical snapshot proves alt entry quality.
        return {
            "model": "SPOT_V4_CUSTOM_POST_ALERT_REVALIDATION_V1",
            "custom_alert_id": signal["custom_signal_id"],
            "symbol": signal["symbol"],
            "triggered_at": signal["triggered_at"],
            "historical_btc": at_trigger,
            "current_btc": current_btc,
            "status": "DATA_STALE" if btc_status == "DATA_STALE" else (
                "WAIT_BTC" if btc_status == "WAIT_BTC"
                else "COIN_REVALIDATION_REQUIRED"
            ),
            "historical_risk_retained": at_trigger["btc_gate_at_trigger"] in {
                "WAIT_BTC", "BLOCKED", "DATA_STALE"
            },
            "coin_revalidation": "REQUIRED_NOT_COMPUTED",
            "coin_checks_missing": [
                "LIVE_STRUCTURE", "FORWARD_RS_VS_BTC",
                "IMMEDIATE_BUYER_FLOW", "OI_IMPULSE_OR_UNAVAILABLE",
                "REMAINING_TARGET_ROOM", "INVALIDATION",
            ],
            "entry_authorized": False,
            "manual_buy_only": True,
            "decision_authority": "NONE_CANONICAL",
            "execution_effect": "NONE",
            "be_mutation": False,
            "live_order_change": False,
        }
    except ManualHandoffError as exc:
        return JSONResponse(status_code=400, content={
            "status": "REJECTED", "detail": str(exc),
            "entry_authorized": False, "execution_effect": "NONE",
            "be_mutation": False,
        })


@app.get("/api/v2/custom-signal/focused-candidates/{focused_position_id}")
def custom_signal_focused_candidates(focused_position_id: str):
    """Triggered CUSTOM_PLAN candidates for an actual manually entered position.

    Returns a historical BTC-at-trigger review, never a BUY instruction.
    """
    try:
        position = _focused_position_store().get(focused_position_id)
        if position is None:
            raise ManualHandoffError("FOCUSED_POSITION_NOT_FOUND")
        rows = handoff_candidates(CUSTOM_SIGNAL_ROOT, position)
        btc_watch = current_btc_watch_gate(
            read_compact_snapshot(FOCUSED_INTELLIGENCE_SNAPSHOT)
        )
        return {
            "model": "SPOT_V4_CUSTOM_FOCUSED_MANUAL_HANDOFF_V1",
            "btc_watch_current": btc_watch,
            "status": "REVIEW_REQUIRED",
            "focused_position_id": focused_position_id,
            "symbol": position["symbol"],
            "rows": rows,
            "linked": [
                dict(link)
                for link in read_manual_links(FOCUSED_POSITION_ROOT)
                if link.get("focused_position_id") == focused_position_id
            ],
            "btc_current_revalidation_required": True,
            "coin_current_revalidation_required": True,
            "manual_entry_confirmation_required": True,
            "decision_authority": "NONE_CANONICAL",
            "execution_effect": "NONE",
            "be_mutation": False,
            "live_order_change": False,
        }
    except (ManualHandoffError, FocusedPositionValidationError, FocusedPositionStoreError) as exc:
        return JSONResponse(status_code=400, content={
            "status": "REJECTED", "detail": str(exc),
            "execution_effect": "NONE", "be_mutation": False,
        })


@app.post("/api/v2/custom-signal/focused-link")
async def custom_signal_focused_link(request: Request, body: dict[str, object] = Body(...)):
    """Explicit manual-provenance link; never an order or a Focused Position creation."""
    if not _same_origin_manual_action(request):
        return JSONResponse(status_code=403, content={
            "status": "REJECTED", "detail": "SAME_ORIGIN_REQUIRED",
            "execution_effect": "NONE",
        })
    try:
        position_id = str(body.get("focused_position_id") or "")
        position = _focused_position_store().get(position_id)
        if position is None:
            raise ManualHandoffError("FOCUSED_POSITION_NOT_FOUND")
        link, reused = link_manual_position(
            CUSTOM_SIGNAL_ROOT,
            FOCUSED_POSITION_ROOT,
            position,
            str(body.get("custom_alert_id") or ""),
            confirmed_manual_entry=body.get("confirmed_manual_entry") is True,
        )
        return {
            "model": "SPOT_V4_CUSTOM_FOCUSED_MANUAL_HANDOFF_V1",
            "status": "ALREADY_LINKED" if reused else "LINKED",
            "link": link,
            "created_new_position": False,
            "exchange_fill_verified": False,
            "decision_authority": "USER_MANUAL_ADVISORY",
            "execution_effect": "NONE",
            "canonical_ready_mutation": False,
            "paper_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
    except (ManualHandoffError, FocusedPositionValidationError, FocusedPositionStoreError) as exc:
        return JSONResponse(status_code=400, content={
            "status": "REJECTED", "detail": str(exc),
            "execution_effect": "NONE", "be_mutation": False,
        })


def _focused_position_store():
    return FocusedPositionStore(FOCUSED_POSITION_ROOT)


_FOCUSED_OBSERVER_STOP = threading.Event()
_FOCUSED_OBSERVER_THREAD = None
_FOCUSED_OBSERVER_LOCK = threading.Lock()


def _focused_market_price_provider(symbol: str):
    try:
        return SPOT_ALERT_PRICE_CACHE.snapshot(symbol)
    except (AlertPriceError, OSError, TypeError, ValueError):
        return None


def _focused_observer_cycle():
    adapter = FocusedPositionEvidenceAdapter(
        RESEARCH.parent,
        state_root=FOCUSED_POSITION_ROOT,
        kline_cache=SPOT_KLINE_CACHE,
    )
    while not _FOCUSED_OBSERVER_STOP.is_set():
        started = time.monotonic()
        try:
            focused_snapshot = focused_observe_once(
                store=_focused_position_store(),
                adapter=adapter,
                output_path=FOCUSED_INTELLIGENCE_SNAPSHOT,
                market_price_provider=_focused_market_price_provider,
                demand_output_path=FOCUSED_MI_DEMAND,
            )
            record_material_events(
                FOCUSED_EVENT_PROJECTION,
                focused_snapshot,
            )
        except Exception:
            # Fail-open relative to Unified BS and the Web root. The compact
            # endpoint will disclose warming/stale state rather than crash.
            pass
        elapsed = time.monotonic() - started
        wait_for = max(1.0, FOCUSED_OBSERVER_SECONDS - elapsed)
        _FOCUSED_OBSERVER_STOP.wait(wait_for)


def _start_focused_position_observer():
    global _FOCUSED_OBSERVER_THREAD
    with _FOCUSED_OBSERVER_LOCK:
        if _FOCUSED_OBSERVER_THREAD is not None and _FOCUSED_OBSERVER_THREAD.is_alive():
            return
        _FOCUSED_OBSERVER_STOP.clear()
        _FOCUSED_OBSERVER_THREAD = threading.Thread(
            target=_focused_observer_cycle,
            name="spot-v4-focused-position-observer",
            daemon=True,
        )
        _FOCUSED_OBSERVER_THREAD.start()


def _stop_focused_position_observer():
    _FOCUSED_OBSERVER_STOP.set()
    thread = _FOCUSED_OBSERVER_THREAD
    if thread is not None and thread.is_alive():
        thread.join(timeout=3.0)


def _focused_position_compact_row(row):
    projected = {
        "focused_position_id": row.get("focused_position_id"),
        "position_type": row.get("position_type"),
        "symbol": row.get("symbol"),
        "actual_entry": row.get("actual_entry"),
        "entry_at": row.get("entry_at"),
        "mode": row.get("mode"),
        "quantity": row.get("quantity"),
        "initial_invalidation": row.get("initial_invalidation"),
        "targets": list(row.get("targets") or []),
        "note": row.get("note"),
        "manual_tag": row.get("manual_tag"),
        "status": row.get("status"),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
        "current_price": None,
        "return_pct": None,
        "price_status": "NOT_APPLICABLE"
        if row.get("position_type") == "WATCH_ONLY"
        else "UNAVAILABLE",
        "price_source": None,
        "monitor_status": "MONITORING",
        "intelligence_status": "SHADOW_WARMING_UP",
        "shadow_internal_state": None,
        "shadow_ui_state": "WATCH" if row.get("position_type") == "WATCH_ONLY" else None,
        "shadow_confidence": None,
        "shadow_intelligence_summary": "WATCH ONLY" if row.get("position_type") == "WATCH_ONLY" else "WARMING UP",
        "shadow_sonar_state": None,
        "shadow_continuation": None,
        "shadow_snapshot_observed_at": None,
        "shadow_snapshot_age_seconds": None,
        "shadow_only": True,
        "deep_evidence_loaded": False,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
    }
    if row.get("position_type") != "ACTIVE_MANUAL_POSITION":
        return projected

    try:
        price = SPOT_ALERT_PRICE_CACHE.snapshot(str(row.get("symbol") or ""))
        current_price = float(price.get("price"))
        entry = float(row.get("actual_entry"))
        if current_price <= 0 or entry <= 0:
            raise ValueError("PRICE_OR_ENTRY_INVALID")
        projected["current_price"] = current_price
        projected["return_pct"] = (current_price / entry - 1.0) * 100.0
        projected["price_status"] = "STALE" if price.get("stale") else "FRESH"
        projected["price_source"] = price.get("source")
        projected["price_observed_at"] = price.get("observed_at_utc")
    except (AlertPriceError, TypeError, ValueError, OSError) as exc:
        projected["price_status"] = "UNAVAILABLE"
        projected["price_error"] = type(exc).__name__
    return projected


@app.get("/api/v2/focused-positions")
def focused_positions_compact():
    try:
        store = _focused_position_store()
        rows = [_focused_position_compact_row(row) for row in store.read_active()]

        try:
            active_links = {
                str(link.get("focused_position_id")): link
                for link in read_manual_links(FOCUSED_POSITION_ROOT)
            }
            for row in rows:
                link = active_links.get(str(row.get("focused_position_id")))
                if link and row.get("position_type") == "ACTIVE_MANUAL_POSITION":
                    row["manual_custom_signal_link"] = {
                        "custom_alert_id": link["custom_alert_id"],
                        "triggered_at": link["triggered_at"],
                        "btc_gate_at_trigger": link["market_review"]["btc_gate_at_trigger"],
                    }
        except ManualHandoffError:
            for row in rows:
                row["manual_custom_signal_link_status"] = "UNAVAILABLE"

        intelligence = read_compact_snapshot(FOCUSED_INTELLIGENCE_SNAPSHOT)
        intelligence_rows = {}
        intelligence_fresh = bool(intelligence and intelligence.get("snapshot_fresh"))
        if intelligence:
            intelligence_rows = {
                str(item.get("focused_position_id")): item
                for item in list(intelligence.get("rows") or [])
                if isinstance(item, dict) and item.get("focused_position_id")
            }

        for row in rows:
            item = intelligence_rows.get(str(row.get("focused_position_id")))
            if item is None:
                continue
            row["shadow_internal_state"] = item.get("internal_state")
            row["shadow_ui_state"] = item.get("ui_state_shadow")
            row["shadow_confidence"] = item.get("confidence")
            row["shadow_intelligence_summary"] = item.get("intelligence_summary")
            row["shadow_sonar_state"] = item.get("sonar_state")
            row["shadow_continuation"] = item.get("continuation")
            if row.get("position_type") == "WATCH_ONLY":
                row["current_price"] = item.get("current_price")
                row["price_status"] = item.get("price_status") or "UNAVAILABLE"
                row["price_source"] = item.get("price_source")
                row["price_observed_at"] = item.get("price_observed_at")
                row["watch_evidence_status"] = item.get("watch_evidence_status")
                row["watch_timeframes"] = item.get("watch_timeframes")
                row["watch_bs_context"] = item.get("watch_bs_context")
                row["watch_sonar"] = item.get("watch_sonar")
                row["return_pct"] = None
            row["shadow_snapshot_observed_at"] = item.get("observed_at")
            row["shadow_snapshot_age_seconds"] = intelligence.get("age_seconds")
            row["shadow_only"] = True
            row["intelligence_status"] = (
                "SHADOW_FRESH" if intelligence_fresh else "SHADOW_STALE"
            )

        unavailable_prices = sum(
            1
            for row in rows
            if row.get("position_type") == "ACTIVE_MANUAL_POSITION"
            and row.get("price_status") != "FRESH"
        )
        status = "EMPTY" if not rows else ("PARTIAL" if unavailable_prices else "FRESH")
        return {
            "model": "SPOT_V4_FOCUSED_POSITION_LIST_V1",
            "schema_version": "1.0.0",
            "status": status,
            "updated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "active_count": len(rows),
            "rows": rows,
            "intelligence_snapshot_status": (
                "FRESH"
                if intelligence_fresh
                else "STALE"
                if intelligence
                else "WARMING_UP"
            ),
            "intelligence_snapshot_age_seconds": (
                intelligence.get("age_seconds") if intelligence else None
            ),
            "observer_cadence_seconds": FOCUSED_OBSERVER_SECONDS,
            "shadow_only": True,
            "automatic_promotion": False,
            "deep_evidence_loaded": False,
            "browser_binance_connections": 0,
            "decision_authority": "MANUAL_ADVISORY",
            "execution_effect": "NONE",
            "canonical_ready_mutation": False,
            "paper_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
    except (FocusedPositionStoreError, FocusedPositionValidationError, OSError, TypeError, ValueError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_LIST_V1",
                "schema_version": "1.0.0",
                "status": "UNAVAILABLE",
                "detail": f"FOCUSED_POSITION_LIST_UNAVAILABLE:{type(exc).__name__}",
                "rows": [],
                "active_count": 0,
                "deep_evidence_loaded": False,
                "browser_binance_connections": 0,
                "decision_authority": "MANUAL_ADVISORY",
                "execution_effect": "NONE",
                "canonical_ready_mutation": False,
                "paper_mutation": False,
                "be_mutation": False,
                "live_order_change": False,
            },
        )


@app.get("/api/v2/focused-positions/{focused_position_id}")
def focused_position_detail(focused_position_id: str):
    try:
        store = _focused_position_store()
        position = store.get(focused_position_id)
        price_snapshot = None
        raw = _focused_market_price_provider(str(position.get("symbol") or ""))
        if isinstance(raw, dict):
            price_snapshot = {
                "symbol": position.get("symbol"),
                "price": raw.get("price"),
                "source": raw.get("source"),
                "observed_at": (
                    raw.get("observed_at")
                    or raw.get("observed_at_utc")
                    or raw.get("captured_at")
                    or raw.get("updated_at")
                ),
            }

        now = datetime.now(timezone.utc)
        adapter = FocusedPositionEvidenceAdapter(
            RESEARCH.parent,
            state_root=FOCUSED_POSITION_ROOT,
            kline_cache=SPOT_KLINE_CACHE,
        )
        packet = adapter.build(
            position,
            market_price_snapshot=price_snapshot,
            now=now,
            include_candles=True,
        )
        compact_shadow = project_shadow_packet(packet)
        return build_focused_position_detail(
            position=position,
            packet=packet,
            compact_shadow=compact_shadow,
            now=now,
        )
    except FocusedPositionValidationError as exc:
        detail = str(exc)
        return JSONResponse(
            status_code=404 if detail == "FOCUSED_POSITION_NOT_FOUND" else 400,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_DETAIL_SHADOW_V1",
                "schema_version": "1.0.0",
                "status": "UNAVAILABLE",
                "detail": detail,
                "shadow_only": True,
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )
    except (
        FocusedPositionDetailError,
        OSError,
        TypeError,
        ValueError,
    ) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_DETAIL_SHADOW_V1",
                "schema_version": "1.0.0",
                "status": "UNAVAILABLE",
                "detail": f"FOCUSED_POSITION_DETAIL_UNAVAILABLE:{type(exc).__name__}",
                "shadow_only": True,
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )


@app.post("/api/v2/focused-positions")
async def focused_positions_add(
    request: Request,
    body: dict[str, object] = Body(...),
):
    if not _same_origin_manual_action(request):
        return JSONResponse(
            status_code=403,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_INTAKE_V1",
                "status": "REJECTED",
                "detail": "SAME_ORIGIN_REQUIRED",
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )
    try:
        row = _focused_position_store().add(body)
        return JSONResponse(
            status_code=201,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_INTAKE_V1",
                "schema_version": "1.0.0",
                "status": "ADDED",
                "row": row,
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
                "canonical_ready_mutation": False,
                "paper_mutation": False,
                "be_mutation": False,
                "live_order_change": False,
            },
        )
    except FocusedPositionValidationError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_INTAKE_V1",
                "schema_version": "1.0.0",
                "status": "REJECTED",
                "detail": str(exc),
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )
    except (FocusedPositionStoreError, OSError, TypeError, ValueError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_INTAKE_V1",
                "schema_version": "1.0.0",
                "status": "UNAVAILABLE",
                "detail": f"FOCUSED_POSITION_STORE_UNAVAILABLE:{type(exc).__name__}",
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )


@app.patch("/api/v2/focused-positions/{focused_position_id}")
async def focused_positions_edit(
    focused_position_id: str,
    request: Request,
    body: dict[str, object] = Body(...),
):
    if not _same_origin_manual_action(request):
        return JSONResponse(
            status_code=403,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_EDIT_V1",
                "status": "REJECTED",
                "detail": "SAME_ORIGIN_REQUIRED",
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )
    try:
        row = _focused_position_store().edit_metadata(focused_position_id, body)
        return {
            "model": "SPOT_V4_FOCUSED_POSITION_EDIT_V1",
            "schema_version": "1.0.0",
            "status": "UPDATED",
            "row": row,
            "history_preserved": True,
            "exchange_position_changed": False,
            "decision_authority": "NONE_CANONICAL",
            "execution_effect": "NONE",
            "canonical_ready_mutation": False,
            "paper_mutation": False,
            "canonical_telegram_signal_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
    except FocusedPositionValidationError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_EDIT_V1",
                "schema_version": "1.0.0",
                "status": "REJECTED",
                "detail": str(exc),
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )
    except (FocusedPositionStoreError, OSError, TypeError, ValueError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_EDIT_V1",
                "schema_version": "1.0.0",
                "status": "UNAVAILABLE",
                "detail": f"FOCUSED_POSITION_EDIT_UNAVAILABLE:{type(exc).__name__}",
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )


@app.post("/api/v2/focused-positions/{focused_position_id}/stop")
async def focused_positions_stop(
    focused_position_id: str,
    request: Request,
    body: dict[str, object] = Body(default={}),
):
    if not _same_origin_manual_action(request):
        return JSONResponse(
            status_code=403,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_STOP_V1",
                "status": "REJECTED",
                "detail": "SAME_ORIGIN_REQUIRED",
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )

    allowed = {"reason", "note"}
    unknown = sorted(set(body) - allowed)
    if unknown:
        return JSONResponse(
            status_code=400,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_STOP_V1",
                "status": "REJECTED",
                "detail": f"STOP_UNKNOWN_KEY_{unknown[0]}",
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )

    reason = str(body.get("reason") or "NO_LONGER_INTERESTED").strip().upper()
    allowed_reasons = {
        "ROTATE_TO_STRONGER_COIN",
        "MANUAL_POSITION_CLOSED",
        "NO_LONGER_INTERESTED",
        "THESIS_INVALID",
        "OTHER",
    }
    if reason not in allowed_reasons:
        return JSONResponse(
            status_code=400,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_STOP_V1",
                "status": "REJECTED",
                "detail": "STOP_REASON_INVALID",
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )

    note = str(body.get("note") or "").strip()
    if len(note) > 380:
        return JSONResponse(
            status_code=400,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_STOP_V1",
                "status": "REJECTED",
                "detail": "STOP_NOTE_TOO_LONG",
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )

    close_note = f"STOP_REASON={reason}"
    if note:
        close_note += f" | {note}"

    try:
        row = _focused_position_store().stop_monitoring(
            focused_position_id,
            {"close_note": close_note},
        )
        return {
            "model": "SPOT_V4_FOCUSED_POSITION_STOP_V1",
            "schema_version": "1.0.0",
            "status": "STOPPED",
            "reason": reason,
            "row": row,
            "history_preserved": True,
            "exchange_position_changed": False,
            "decision_authority": "NONE_CANONICAL",
            "execution_effect": "NONE",
            "canonical_ready_mutation": False,
            "paper_mutation": False,
            "canonical_telegram_signal_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
    except FocusedPositionValidationError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_STOP_V1",
                "schema_version": "1.0.0",
                "status": "REJECTED",
                "detail": str(exc),
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )
    except (FocusedPositionStoreError, OSError, TypeError, ValueError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": "SPOT_V4_FOCUSED_POSITION_STOP_V1",
                "schema_version": "1.0.0",
                "status": "UNAVAILABLE",
                "detail": f"FOCUSED_POSITION_STOP_UNAVAILABLE:{type(exc).__name__}",
                "decision_authority": "NONE_CANONICAL",
                "execution_effect": "NONE",
            },
        )


@app.get("/api/v2/candidate-chart/{symbol}")
def candidate_chart(symbol: str, interval: str = "5m", limit: int = 180):
    model = "SPOT_V4_CANDIDATE_CHART_ENDPOINT_V1"
    try:
        normalized = _normalize_workspace_symbol(symbol)
        payload = _snapshot_cached()
        producer_movers = payload.get("market_movers") or {}
        if not isinstance(producer_movers, dict):
            producer_movers = {}
        MARKET_MOVER_STREAM.ensure_started(producer_movers)
        symbol_status = MARKET_MOVER_STREAM.symbol_status(normalized, refresh_if_empty=True)
        if not symbol_status.get("universe_ready"):
            return JSONResponse(
                status_code=503,
                content={
                    "model": model,
                    "symbol": normalized,
                    "detail": "SPOT_SYMBOL_UNIVERSE_UNAVAILABLE_FAIL_CLOSED",
                    "ui": {
                        "decision_authority": "NONE",
                        "execution_effect": "NONE",
                        "presentation_only": True,
                        "browser_binance_connections": 0,
                    },
                },
            )
        if not symbol_status.get("supported"):
            return JSONResponse(
                status_code=404,
                content={
                    "model": model,
                    "symbol": normalized,
                    "detail": "UNSUPPORTED_OR_INVALID_SPOT_USDT_SYMBOL",
                    "ui": {
                        "decision_authority": "NONE",
                        "execution_effect": "NONE",
                        "presentation_only": True,
                        "browser_binance_connections": 0,
                    },
                },
            )
        return {
            **SPOT_KLINE_CACHE.snapshot(normalized, interval=interval, limit=limit),
            "symbol_status": symbol_status,
        }
    except (ValueError, ChartDataError) as exc:
        return JSONResponse(
            status_code=400,
            content={
                "model": model,
                "detail": str(exc),
                "symbol": str(symbol or "").upper(),
                "ui": {
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "presentation_only": True,
                    "browser_binance_connections": 0,
                },
            },
        )
    except (OSError, json.JSONDecodeError, TypeError, TimeoutError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": model,
                "detail": f"CANDIDATE_CHART_UNAVAILABLE:{type(exc).__name__}",
                "symbol": str(symbol or "").upper(),
                "ui": {
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "presentation_only": True,
                    "browser_binance_connections": 0,
                },
            },
        )


@app.get("/api/v2/candidate-detail/{symbol}")
def candidate_deep_detail(symbol: str):
    model = "SPOT_V4_WEB_CANDIDATE_DEEP_DETAIL_V1"
    try:
        return _candidate_deep_detail_payload(symbol)
    except (Unavailable, OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": model,
                "detail": f"CANDIDATE_DEEP_DETAIL_UNAVAILABLE:{type(exc).__name__}",
                "ui": {
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "presentation_only": True,
                },
            },
        )


@app.get("/api/v2/market-movers/live")
def market_movers_live(top_n: int = 20):
    model = "SPOT_V4_WEB_MARKET_MOVER_LIVE_V1"
    try:
        payload = _snapshot_cached()
        producer_movers = payload.get("market_movers") or {}
        if not isinstance(producer_movers, dict):
            producer_movers = {}
        MARKET_MOVER_STREAM.ensure_started(producer_movers)
        movers = MARKET_MOVER_STREAM.snapshot(top_n=top_n)
        return {
            "model": model,
            "schema_version": "1.0.0",
            "source_evaluated_at": payload.get("ui", {}).get("source_evaluated_at"),
            "market_movers": movers,
            "ui": {
                "status": "FRESH" if movers.get("freshness", {}).get("ready")
                    and not movers.get("freshness", {}).get("stale") else "STALE_OR_BOOTSTRAP",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "market_fetch": True,
                "backend_binance_streams": movers.get("freshness", {}).get("backend_connections", 0),
                "browser_binance_streams": 0,
                "fallback_available": bool(producer_movers),
            },
        }
    except (Unavailable, OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": model,
                "detail": f"MARKET_MOVER_STREAM_UNAVAILABLE:{type(exc).__name__}",
                "ui": {
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "presentation_only": True,
                    "browser_binance_streams": 0,
                },
            },
        )


_MOVER_WINDOWS = ("1h", "4h", "24h")
_MOVER_CONTEXT_TOP_N = 50


def _mover_rank_notes(entry):
    """Readable rank-change notes for a symbol. Presentation only."""
    notes = []
    gainer_in_top = None
    loser_in_top = None
    for window in _MOVER_WINDOWS:
        rank = entry.get(f"gainer_rank_{window}")
        if isinstance(rank, int):
            if rank <= 10:
                notes.append(f"Masuk Top Gainer #{rank} ({window.upper()})")
            elif rank <= 20:
                notes.append(f"Top Gainer #{rank} ({window.upper()})")
            if gainer_in_top is None:
                gainer_in_top = rank
        loser_rank = entry.get(f"loser_rank_{window}")
        if isinstance(loser_rank, int) and loser_rank <= 20:
            if loser_in_top is None:
                loser_in_top = loser_rank
            if rank is None:
                if loser_rank <= 10:
                    notes.append(f"Masuk Top Loser #{loser_rank} ({window.upper()})")
                else:
                    notes.append(f"Top Loser #{loser_rank} ({window.upper()})")
    if gainer_in_top is not None and loser_in_top is not None:
        notes.insert(0, "Pindah dari Top Loser ke Top Gainer")
    for window in _MOVER_WINDOWS:
        state = str(entry.get(f"gainer_state_{window}") or "")
        if state.endswith("ACCELERATING"):
            notes.append(f"Rank menguat cepat ({window.upper()})")
            break
    return notes[:4]


def _market_mover_context_index(*, top_n: int = _MOVER_CONTEXT_TOP_N):
    """Symbol -> mover rank context from the existing singleton stream cache.

    Returns (index, status). Never adds authority: decision_authority=NONE.
    """
    try:
        payload = _snapshot_cached()
        producer_movers = payload.get("market_movers") or {}
        if not isinstance(producer_movers, dict):
            producer_movers = {}
        MARKET_MOVER_STREAM.ensure_started(producer_movers)
        movers = MARKET_MOVER_STREAM.snapshot(top_n=top_n)
    except (Unavailable, OSError, json.JSONDecodeError, ValueError, TypeError):
        return {}, "UNAVAILABLE"
    freshness = movers.get("freshness") or {}
    if not freshness.get("ready"):
        status = "BOOTSTRAP"
    elif freshness.get("stale"):
        status = "STALE"
    else:
        status = "FRESH"
    index = {}
    for window in _MOVER_WINDOWS:
        source = (movers.get("windows") or {}).get(window) or {}
        for side in ("gainers", "losers"):
            for row in source.get(side) or []:
                if not isinstance(row, dict):
                    continue
                symbol = str(row.get("symbol") or "").upper()
                if not symbol:
                    continue
                entry = index.setdefault(
                    symbol, {"symbol": symbol, "price": row.get("price")}
                )
                for field in (
                    "gainer_rank", "loser_rank",
                    "gainer_rank_delta", "loser_rank_delta",
                    "gainer_state", "loser_state",
                ):
                    value = row.get(f"{field}_{window}")
                    if value is None or value == "WINDOW_UNAVAILABLE":
                        continue
                    entry[f"{field}_{window}"] = value
    for entry in index.values():
        entry["notes"] = _mover_rank_notes(entry)
        entry["mover_window_top_n"] = top_n
        entry["decision_authority"] = "NONE"
        entry["execution_effect"] = "NONE"
        entry["presentation_only"] = True
    return index, status


_RESISTANCE_BREAK_LOCK = threading.Lock()
_RESISTANCE_BREAK_CACHE: dict[str, dict] = {}
_RESISTANCE_BREAK_CACHE_MAX = 64
_RESISTANCE_BREAK_TTL_SECONDS = 180.0
_RESISTANCE_BREAK_SOURCES = (("15m", 240), ("1h", 240), ("4h", 240), ("1d", 120))


def _resistance_break_snapshot(symbol: str) -> dict:
    """Bounded, cached resistance-break projection for one symbol."""
    now_mono = time.monotonic()
    with _RESISTANCE_BREAK_LOCK:
        cached = _RESISTANCE_BREAK_CACHE.get(symbol)
        if cached and now_mono - cached["cached_mono"] <= _RESISTANCE_BREAK_TTL_SECONDS:
            value = deepcopy(cached["value"])
            value["cache"] = {"hit": True, "ttl_seconds": _RESISTANCE_BREAK_TTL_SECONDS}
            return value
    candles: dict = {}
    errors: dict = {}
    now_ms = int(time.time() * 1000)
    for interval, limit in _RESISTANCE_BREAK_SOURCES:
        try:
            payload = SPOT_KLINE_CACHE.snapshot(symbol, interval=interval, limit=limit)
            # Binance returns the in-progress candle last; never test a
            # breakout on a bar that has not closed.
            candles[interval] = drop_unclosed_candles(
                list(payload.get("candles") or []), now_ms
            )
        except (ChartDataError, OSError, ValueError, TypeError) as exc:
            errors[interval] = type(exc).__name__
    result = build_resistance_break(symbol, candles, errors=errors)
    result["source_model"] = result.pop("model")
    result["model"] = "SPOT_V4_WEB_RESISTANCE_BREAK_V1"
    result["sources"] = [name for name, _ in _RESISTANCE_BREAK_SOURCES]
    result["ui"] = {
        "status": "FRESH" if not errors else "PARTIAL",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
        "backend_market_fetch": True,
        "browser_binance_connections": 0,
    }
    result["cache"] = {"hit": False, "ttl_seconds": _RESISTANCE_BREAK_TTL_SECONDS}
    with _RESISTANCE_BREAK_LOCK:
        if len(_RESISTANCE_BREAK_CACHE) >= _RESISTANCE_BREAK_CACHE_MAX:
            oldest = min(
                _RESISTANCE_BREAK_CACHE, key=lambda key: _RESISTANCE_BREAK_CACHE[key]["cached_mono"]
            )
            _RESISTANCE_BREAK_CACHE.pop(oldest, None)
        _RESISTANCE_BREAK_CACHE[symbol] = {
            "cached_mono": now_mono, "value": deepcopy(result)
        }
    return result


@app.get("/api/v2/resistance-break/{symbol}")
def resistance_break(symbol: str):
    model = "SPOT_V4_WEB_RESISTANCE_BREAK_V1"
    normalized = str(symbol or "").strip().upper()
    if not normalized.endswith("USDT"):
        return JSONResponse(
            status_code=400,
            content={"model": model, "detail": "INVALID_SPOT_USDT_SYMBOL", "symbol": normalized},
        )
    try:
        return _resistance_break_snapshot(normalized)
    except (ChartDataError, OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": model,
                "detail": f"RESISTANCE_BREAK_UNAVAILABLE:{type(exc).__name__}",
                "symbol": normalized,
                "ui": {
                    "status": "UNAVAILABLE",
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "presentation_only": True,
                    "backend_market_fetch": True,
                    "browser_binance_connections": 0,
                },
            },
        )


@app.get("/api/v2/external-intel")
def external_intel():
    model = "SPOT_V4_WEB_EXTERNAL_INTELLIGENCE_V1"
    path = RESEARCH / "spot_v4_external_intelligence_shadow_v1" / "latest.json"
    try:
        payload = _load_json_file(path)
        if payload.get("model") != "SPOT_V4_EXTERNAL_INTELLIGENCE_SHADOW_V1":
            raise ValueError("EXTERNAL_INTELLIGENCE_MODEL_INVALID")
        authority = payload.get("authority") or {}
        if authority.get("decision_authority") != "NONE" or authority.get("execution_effect") != "NONE":
            raise ValueError("EXTERNAL_INTELLIGENCE_AUTHORITY_INVALID")
        evaluated_at = _parse_utc(payload.get("evaluated_at"))
        age_seconds = None
        if evaluated_at is not None:
            age_seconds = max(0.0, (datetime.now(timezone.utc) - evaluated_at).total_seconds())
        # Existing Market Movers cache annotates external events with current
        # Top Gainer / Top Loser rank context. Presentation only, fail-open.
        mover_index, mover_status = _market_mover_context_index()
        source = deepcopy(payload)
        for key in ("events", "symbol_rollup"):
            projected = []
            for row in source.get(key) or []:
                if not isinstance(row, dict):
                    projected.append(row)
                    continue
                row = dict(row)
                row["market_mover"] = mover_index.get(
                    str(row.get("symbol") or "").upper()
                )
                projected.append(row)
            source[key] = projected
        return {
            "model": model,
            "schema_version": "1.2.0",
            "source": source,
            "market_mover_context": {
                "status": mover_status,
                "source": "SPOT_V4_WEB_MARKET_MOVER_STREAM_V1",
                "top_n": _MOVER_CONTEXT_TOP_N,
                "ranked_symbols": len(mover_index),
                "rank_delta_semantics": "OLD_RANK_MINUS_NEW_RANK_POSITIVE_STRENGTHENED",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
            },
            "ui": {
                "status": "FRESH" if age_seconds is not None and age_seconds <= 420 else "STALE",
                "source_age_seconds": age_seconds,
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "presentation_only": True,
                "market_fetch": False,
            },
        }
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        return JSONResponse(
            status_code=503,
            content={
                "model": model,
                "detail": f"EXTERNAL_INTELLIGENCE_UNAVAILABLE:{type(exc).__name__}",
                "ui": {
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "presentation_only": True,
                    "market_fetch": False,
                },
            },
        )


@app.get("/health")
def health():
    try:
        result = _snapshot_cached()
    except Unavailable as exc:
        reason = str(exc)
        if reason in {
            TRANSIENT_SNAPSHOT_REASON,
            SNAPSHOT_CHANGED_DURING_READ_REASON,
            CANONICAL_CYCLE_IN_PROGRESS_REASON,
        }:
            return {
                "ok": True,
                "service": "spot-v4-canonical-presentation",
                "status": "UPDATING",
                "detail": reason,
                "decision_authority": "NONE",
            }
        return _unavailable_response(reason)
    except (KeyError, TypeError, ValueError):
        return _unavailable_response("SOURCE_SCHEMA_INVALID")

    return {"ok": True, "service": "spot-v4-canonical-presentation",
            "status": result["ui"]["status"], "decision_authority": "NONE"}
