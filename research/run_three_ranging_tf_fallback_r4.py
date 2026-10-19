from __future__ import annotations

"""R4 sample-level public Spot 15m->5m->1m as-of FAST READY demonstration.

Only three ranging types; never joins S8/S9 first-hit outcomes.
"""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research.bs_real_market_structure_t0_replay_r1 import (
    PROFILES, load_split_receipt,
)
from research.bs_three_ranging_tf_fallback_r4 import (
    MODEL, TF_ORDER, asof_spot_klines, scan_fast_three_ranges,
)

REGISTRY = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_canonical_bs_plan_ready_v1/latest.json")
BASE = ROOT / "research/fixtures/bs_t0_real_market_structure_replay_r1_20261019.json"
OUTPUT = ROOT / "research/fixtures/bs_three_ranging_fallback_r4_real_samples_20261019.json"
COHORT = {
    "GMXUSDT": "BSP-47384c0a662558797f5c88c8",
    "AMPUSDT": "BSP-a5d12c5d728e2790c3c5620d",
    "EDUUSDT": "BSP-a8463610be2db89b46e48f7b",
    "LDOUSDT": "BSP-5857cf536022b4eac71d1af7",
}
frozen = {r["signal_id"]: r for r in load_split_receipt(BASE)["rows"]}
registry_bytes = REGISTRY.read_bytes()
registry = {
    r["signal_id"]: r for r in json.loads(registry_bytes)["ready_registry"]
    if r.get("signal_id") in COHORT.values()
}
if len(registry) != len(COHORT):
    raise ValueError("EXACT_FROZEN_COHORT_MISSING")
for symbol, ident in COHORT.items():
    actual, old = registry[ident], frozen[ident]
    if any(actual.get(k) != old.get(k) for k in
           ("symbol", "signal_id", "generation_id", "opportunity_id", "plan_hash", "ready_at")):
        raise ValueError("FROZEN_ORIGINAL_READY_IDENTITY_CHANGED")
    if actual["symbol"] != symbol or actual.get("immutable") is not True:
        raise ValueError("INVALID_IMMUTABLE_SOURCE")


def public_klines(rec, tf):
    from datetime import datetime
    end = int(datetime.fromisoformat(rec["ready_at"].replace("Z", "+00:00")).timestamp()*1000)
    url = "https://data-api.binance.vision/api/v3/klines?" + urlencode({
        "symbol": rec["symbol"], "interval": tf, "endTime": end, "limit": 1000,
    })
    last_error = None
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={
                "User-Agent": "BS-R4-ThreeRanges-LocalFallback-ReadOnly/1.0",
            }), timeout=12) as response:
                data = json.load(response)
            if not isinstance(data, list):
                raise ValueError("BINANCE_KLINES_EXPECTED")
            return data
        except Exception as exc:
            last_error = exc
            time.sleep((attempt+1)*.45)
    raise RuntimeError("PUBLIC_BINANCE_SPOT_DATA_UNAVAILABLE: " + str(last_error)[:110])


def one(rec):
    frames = {}
    fingerprints = {}
    for tf in TF_ORDER:
        raw = public_klines(rec, tf)
        frames[tf] = asof_spot_klines(
            raw, timeframe=tf, decision_cutoff=rec["ready_at"],
            generation_id=rec["generation_id"],
        )
        fingerprints[tf] = {
            "closed_bars": len(frames[tf]),
            "last_closed_at": frames[tf].iloc[-1]["close_time"].isoformat(),
            "raw_response_sha256": sha256(json.dumps(raw, separators=(",", ":")).encode()).hexdigest(),
        }
    profile_reports = {}
    for original_profile in PROFILES:
        result = scan_fast_three_ranges(
            symbol=rec["symbol"], generation_id=rec["generation_id"],
            decision_cutoff=rec["ready_at"], closed_by_tf=frames,
            profile=original_profile,
        )
        profile_reports[original_profile.profile_id] = {
            "range_found": result["range_found"],
            "range_type": result["range_type"],
            "range_source_tf": result["range_source_tf"],
            "range_validity_status": result["range_validity_status"],
            "checked_timeframes": result["checked_timeframes"],
            "unchecked_after_first_valid_tf": result["unchecked_after_first_valid_tf"],
        }
    return {
        "symbol": rec["symbol"], "signal_id": rec["signal_id"],
        "generation_id": rec["generation_id"], "opportunity_id": rec["opportunity_id"],
        "plan_hash": rec["plan_hash"], "ready_at": rec["ready_at"],
        "original_owner_tf": "15m",
        "source_frames": fingerprints,
        "profiles": profile_reports,
        "no_post_ready_price_used": True,
        "no_entry_ready_stop_tp_changed": True,
        "source_tv_pine_parity_certified": False,
    }


with ThreadPoolExecutor(max_workers=3) as pool:
    results = list(pool.map(one, (registry[COHORT[s]] for s in COHORT)))
packet = {
    "model": MODEL, "stage": "R4_FOCUSED_THREE_RANGING_ONLY",
    "authority": "RESEARCH_ONLY",
    "cohort_count": len(COHORT),
    "fixed_exact_ids": list(COHORT.values()),
    "original_registry_sha256": sha256(registry_bytes).hexdigest(),
    "original_r1_34_id_index_sha256": sha256(BASE.read_bytes()).hexdigest(),
    "binance_public_endpoint": "https://data-api.binance.vision/api/v3/klines",
    "timeframes_order": list(TF_ORDER),
    "source_tv_pine_parity_certified": False,
    "no_post_ready_outcome_read": True,
    "rows": results,
}
OUTPUT.write_text(json.dumps(packet, indent=2, ensure_ascii=False)+"\n")
print("COHORT", len(results), "RECEIPT", OUTPUT, "BYTES", OUTPUT.stat().st_size)
for result in results:
    print(result["symbol"], result["ready_at"])
    for name, p in result["profiles"].items():
        print(" ",name.split("_")[2],p["range_validity_status"],p["range_source_tf"],
              p["range_type"],[(z["timeframe"],z["reason"]) for z in p["checked_timeframes"]])
print("SHA256", sha256(OUTPUT.read_bytes()).hexdigest())
