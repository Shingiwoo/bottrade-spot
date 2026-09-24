from datetime import datetime, timezone
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .adapter import Unavailable, snapshot

STATIC = Path(__file__).parent / "static"
RESEARCH = Path(os.environ.get("BS_PRESENTATION_RESEARCH_ROOT",
                             "/home/coin_screener_v4_0_0_rc1_1/research"))
DISCOVERY = Path(os.environ.get("BS_PRESENTATION_DISCOVERY_FILE",
                              "/home/market-intelligence-research/fresh_rotation_top10_latest.json"))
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


@app.get("/api/latest")
def latest():
    try:
        return snapshot(RESEARCH, DISCOVERY)
    except (Unavailable, KeyError, TypeError, ValueError) as exc:
        reason = str(exc) if isinstance(exc, Unavailable) else "SOURCE_SCHEMA_INVALID"
        return JSONResponse(status_code=503, content={
            "detail": reason, "active_signals": [], "signal_history": [],
            "rotation_candidates": [], "ui": {
                "status": "UNAVAILABLE", "legacy_fallback": False,
                "served_at_utc": datetime.now(timezone.utc).isoformat(),
            },
        })


@app.get("/health")
def health():
    result = latest()
    if isinstance(result, JSONResponse):
        return result
    return {"ok": True, "service": "spot-v4-canonical-presentation",
            "status": result["ui"]["status"], "decision_authority": "NONE"}
