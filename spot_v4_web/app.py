from datetime import datetime, timezone
import os
from pathlib import Path
import time

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .adapter import Unavailable, snapshot
from .research_adapter import Unavailable as ResearchUnavailable, snapshot as research_snapshot

STATIC = Path(__file__).parent / "static"
RESEARCH = Path(os.environ.get("BS_PRESENTATION_RESEARCH_ROOT",
                             "/home/coin_screener_v4_0_0_rc1_1/research"))
DISCOVERY = Path(os.environ.get("BS_PRESENTATION_DISCOVERY_FILE",
                              "/home/market-intelligence-research/fresh_rotation_top10_latest.json"))

TRANSIENT_SNAPSHOT_REASON = "CONSUMER_SNAPSHOT_IN_PROGRESS"
TRANSIENT_SNAPSHOT_ATTEMPTS = 10
TRANSIENT_SNAPSHOT_DELAY_SECONDS = 2.0

app = FastAPI(title="Unified BS presentation", docs_url=None, redoc_url=None, openapi_url=None)
# This directory contains source assets only. No static/runtime mount or fallback.
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.middleware("http")
async def response_headers(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/performance")
def performance():
    return FileResponse(STATIC / "performance.html")


@app.get("/observation")
def observation():
    return FileResponse(STATIC / "observation.html")


@app.get("/research")
def research():
    return FileResponse(STATIC / "research.html")


def _snapshot_with_transient_retry():
    """Wait for producer commit windows without ever serving an older snapshot."""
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


def _unavailable_response(reason):
    return JSONResponse(status_code=503, content={
        "detail": reason, "active_signals": [], "signal_history": [],
        "rotation_candidates": [], "ui": {
            "status": "UNAVAILABLE", "legacy_fallback": False,
            "served_at_utc": datetime.now(timezone.utc).isoformat(),
        },
    })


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


@app.get("/api/latest")
def latest():
    try:
        return _snapshot_with_transient_retry()
    except (Unavailable, KeyError, TypeError, ValueError) as exc:
        reason = str(exc) if isinstance(exc, Unavailable) else "SOURCE_SCHEMA_INVALID"
        return _unavailable_response(reason)


@app.get("/health")
def health():
    try:
        result = snapshot(RESEARCH, DISCOVERY)
    except Unavailable as exc:
        reason = str(exc)
        if reason == TRANSIENT_SNAPSHOT_REASON:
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
