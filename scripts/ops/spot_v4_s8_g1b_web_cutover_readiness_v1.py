"""Read-only bounded Web HTTP + WS FRESH readiness after coordinated restarts."""
from __future__ import annotations

import json
import time
from typing import Callable
from urllib.request import urlopen

BASE = "http://127.0.0.1:8877"


def readiness(
    *,
    base: str = BASE,
    attempts: int = 40,
    pause: Callable[[float], None] = time.sleep,
    request: Callable = urlopen,
) -> dict:
    if not base.startswith("http://127.0.0.1:") or not 1 <= attempts <= 60:
        raise ValueError("LOCAL_ONLY_UNTRUSTED_PREFLIGHT")
    errors: set[str] = set()
    health = False
    fresh = False
    for iteration in range(attempts):
        try:
            with request(base+"/health",timeout=3) as response:
                health = response.status == 200
            if health:
                with request(base+"/api/v2/market-movers/live",timeout=5) as response:
                    body=json.load(response)
                    if response.status != 200:
                        raise ValueError("NON200_STREAM")
                data=body.get("market_movers",{}).get("freshness",{})
                fresh=bool(
                    data.get("connected")
                    and data.get("stale") is False
                    and body.get("ui",{}).get("status")=="FRESH")
                if fresh:
                    return {"web_http":True,"websocket_fresh":True,
                            "attempts":iteration+1}
        except (OSError,TimeoutError,ValueError,TypeError,KeyError) as exc:
            errors.add(type(exc).__name__)
        if iteration+1<attempts:
            pause(1.0)
    return {"web_http":health,"websocket_fresh":fresh,
            "attempts":attempts,"errors":sorted(errors)}
