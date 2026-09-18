#!/usr/bin/env python3
from __future__ import annotations

"""Entry Plan Quality P0 causal historical replay.

Research/replay only.  Future outcome is used only for scoring after a causal
successor decision; it is never an input to entry selection.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any, Mapping

import pandas as pd

for _root in (Path(__file__).resolve().parents[1], Path("/home/coin_screener_v4_0_0_rc1_1/app")):
    if (_root / "screener_v33" / "config.py").is_file():
        if str(_root) not in sys.path:
            sys.path.insert(0, str(_root))
        break

from screener_v33.client import BinancePublicClient
from screener_v33.config import is_excluded_spot_symbol

MODEL = "SPOT_V4_ENTRY_PLAN_QUALITY_P0_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"
RUNTIME = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_SIGNALS = RUNTIME / "research/spot_v4_multi_strategy_paper_v1/signals"
DEFAULT_OUTPUT = RUNTIME / "research/spot_v4_entry_plan_quality_p0_replay_v1"

SAFETY = {
    "execution_effect": "NONE",
    "ready_allowed": False,
    "production_mutation": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
    "be_authority": "NO_CHANGE",
    "selection_uses_outcome": False,
}
POLICY = {
    "pivot_left": 2,
    "pivot_right": 2,
    "pullback_min_retrace": 0.236,
    "pullback_max_bars": 144,
    "explosive_acceptance_bars": 4,
    "explosive_max_retrace": 0.236,
    "explosive_min_ema_acceptance": 3,
    "explosive_min_volume_ratio": 1.0,
    "explosive_max_chase_atr": 1.75,
    "stop_buffer_atr": 0.10,
    "normal_max_risk_pct": 5.0,
    "explosive_max_risk_pct": 3.5,
    "outcome_horizon_hours": 24.0,
}


def ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        x = pd.Timestamp(value)
    except (TypeError, ValueError):
        return None
    if pd.isna(x):
        return None
    x = x.tz_localize("UTC") if x.tzinfo is None else x.tz_convert("UTC")
    return x.to_pydatetime()


def iso(value: Any) -> str | None:
    x = ts(value)
    return x.astimezone(UTC).isoformat().replace("+00:00", "Z") if x else None


def fnum(value: Any) -> float | None:
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def sha(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def load(path: Path) -> dict[str, Any] | None:
    try:
        x = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    return dict(x) if isinstance(x, Mapping) else None


def write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + path.name + ".tmp")
    tmp.write_text(json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n")
    tmp.replace(path)


def baseline_outcome(signal: Mapping[str, Any]) -> str:
    tp = int(signal.get("highest_tp_hit") or 0)
    if str(signal.get("state") or "") == "INVALID" and tp == 0:
        return "STOP_FIRST"
    if tp >= 1:
        return "TP1_FIRST"
    return "INCOMPLETE"


def tp1_price(signal: Mapping[str, Any]) -> float | None:
    for item in signal.get("targets") or []:
        if isinstance(item, Mapping) and int(item.get("level") or 0) == 1:
            return fnum(item.get("price"))
    return None


def internal_bos(signal: Mapping[str, Any]) -> tuple[datetime, float, str | None] | None:
    p = signal.get("structure_provenance")
    if not isinstance(p, Mapping):
        return None
    decision = ts(signal.get("decision_at"))
    if decision is None:
        return None
    found = []
    for ch in p.get("channels") or []:
        if not isinstance(ch, Mapping) or str(ch.get("timeframe") or "").lower() != "5m":
            continue
        bos = ch.get("bullish_bos_after_choch")
        if not isinstance(bos, Mapping):
            continue
        at, level = ts(bos.get("event_at")), fnum(bos.get("level"))
        if at and level and at <= decision:
            found.append((at, level, str(bos.get("event_id") or "") or None))
    return max(found, key=lambda x: x[0]) if found else None


def prep(frame: pd.DataFrame) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame()
    x = frame.copy()
    for col in ("open", "high", "low", "close", "volume"):
        x[col] = pd.to_numeric(x[col], errors="coerce")
    x["open_time"] = pd.to_datetime(x["open_time"], utc=True)
    x["close_time"] = pd.to_datetime(x["close_time"], utc=True)
    x = x.dropna(subset=["open", "high", "low", "close", "open_time", "close_time"]).reset_index(drop=True)
    x["ema13"] = x["close"].ewm(span=13, adjust=False).mean()
    prev = x["close"].shift(1)
    tr = pd.concat([x["high"] - x["low"], (x["high"] - prev).abs(), (x["low"] - prev).abs()], axis=1).max(axis=1)
    x["atr14"] = tr.rolling(14, min_periods=5).mean()
    return x


def pivots_low(frame: pd.DataFrame) -> list[dict[str, Any]]:
    lows = frame["low"].tolist()
    out = []
    left, right = int(POLICY["pivot_left"]), int(POLICY["pivot_right"])
    for i in range(left, len(frame) - right):
        v = lows[i]
        if all(v < lows[j] for j in range(i-left, i)) and all(v <= lows[j] for j in range(i+1, i+right+1)):
            out.append({
                "index": i,
                "price": float(v),
                "time": frame.iloc[i]["close_time"],
                "confirmed_index": i + right,
                "confirmed_at": frame.iloc[i+right]["close_time"],
            })
    return out


def pivots_high(frame: pd.DataFrame) -> list[dict[str, Any]]:
    highs = frame["high"].tolist()
    out = []
    left, right = int(POLICY["pivot_left"]), int(POLICY["pivot_right"])
    for i in range(left, len(frame) - right):
        v = highs[i]
        if all(v > highs[j] for j in range(i-left, i)) and all(v >= highs[j] for j in range(i+1, i+right+1)):
            out.append({
                "index": i,
                "price": float(v),
                "time": frame.iloc[i]["close_time"],
                "confirmed_index": i + right,
                "confirmed_at": frame.iloc[i+right]["close_time"],
            })
    return out


def reconstruct_causal_arm(frame: pd.DataFrame, decision: datetime) -> tuple[datetime, float, str] | None:
    """Find the latest causal 5M close break of an already-confirmed swing high."""
    pre = frame[frame["close_time"] <= pd.Timestamp(decision)].copy()
    if pre.empty:
        return None
    candidates = []
    for pivot in pivots_high(pre):
        confirmed = ts(pivot["confirmed_at"])
        if confirmed is None or confirmed > decision:
            continue
        after = pre[(pre["close_time"] > pd.Timestamp(confirmed)) & (pre["close"] > float(pivot["price"]))]
        if after.empty:
            continue
        bar = after.iloc[0]
        at = ts(bar["close_time"])
        if at and at <= decision and decision - at <= timedelta(hours=4):
            candidates.append((at, float(pivot["price"]), "RECONSTRUCTED_CAUSAL_SWING_HIGH_BREAK"))
    return max(candidates, key=lambda x: x[0]) if candidates else None


def causal_pre_low(frame: pd.DataFrame, arm_at: datetime) -> dict[str, Any] | None:
    rows = [p for p in pivots_low(frame) if ts(p["confirmed_at"]) and ts(p["confirmed_at"]) <= arm_at]
    if rows:
        return rows[-1]
    eligible = frame[frame["close_time"] <= pd.Timestamp(arm_at)].tail(12)
    if eligible.empty:
        return None
    idx = int(eligible["low"].idxmin())
    return {"index": idx, "price": float(frame.loc[idx, "low"]), "time": frame.loc[idx, "close_time"],
            "confirmed_index": idx, "confirmed_at": frame.loc[idx, "close_time"]}


def impulse_percentile(frame: pd.DataFrame, pre_low: dict[str, Any], fill_at: datetime, fill: float) -> float | None:
    start = ts(pre_low["time"])
    if start is None:
        return None
    w = frame[(frame["close_time"] >= pd.Timestamp(start)) & (frame["close_time"] <= pd.Timestamp(fill_at))]
    if w.empty:
        return None
    lo, hi = float(pre_low["price"]), float(w["high"].max())
    return None if hi <= lo else (fill - lo) / (hi - lo)


def risk_pct(entry: float, stop: float) -> float:
    return (entry - stop) / entry * 100 if entry > 0 and 0 < stop < entry else float("inf")


def explosive(frame: pd.DataFrame, arm_idx: int, bos: float, pre_low: float) -> dict[str, Any] | None:
    """No-deep-retest path still requires a shallow confirmed HL + reclaim."""
    n = int(POLICY["explosive_acceptance_bars"])
    if arm_idx + n + 2 >= len(frame):
        return None
    acceptance = frame.iloc[arm_idx+1:arm_idx+n+1]
    atr0 = fnum(frame.iloc[arm_idx+n]["atr14"])
    if not atr0 or atr0 <= 0:
        return None
    if int((acceptance["close"] > bos).sum()) < n:
        return None
    if float(acceptance["low"].min()) < bos - 0.60 * atr0:
        return None
    if int((acceptance["close"] >= acceptance["ema13"]).sum()) < int(POLICY["explosive_min_ema_acceptance"]):
        return None
    prior = frame.iloc[max(0, arm_idx-12):arm_idx]
    pvol = float(prior["volume"].mean()) if not prior.empty else 0.0
    if pvol > 0 and float(acceptance["volume"].mean()) / pvol < 0.80:
        return None

    piv = pivots_low(frame)
    max_idx = min(len(frame)-2, arm_idx+n+10)
    for i in range(arm_idx+n, max_idx+1):
        candidates = [
            p for p in piv
            if p["index"] > arm_idx and p["confirmed_index"] <= i
            and float(p["price"]) >= bos - 0.75 * atr0
        ]
        if not candidates:
            continue
        pl = candidates[-1]
        bar = frame.iloc[i]
        local = frame.iloc[max(arm_idx, pl["index"]-2):pl["index"]+1]
        reclaim_level = float(local["high"].max())
        close, ema = float(bar["close"]), fnum(bar["ema13"])
        if i <= pl["confirmed_index"] or not (close > reclaim_level and (ema is None or close >= ema)):
            continue
        if i+1 >= len(frame):
            continue
        confirm = frame.iloc[i+1]
        if float(confirm["close"]) < max(reclaim_level, fnum(confirm["ema13"]) or reclaim_level):
            continue
        if i+2 >= len(frame):
            continue
        entry_bar = frame.iloc[i+2]
        atr = fnum(confirm["atr14"]) or atr0
        entry = float(entry_bar["open"])
        if (entry - bos) / atr > 2.50:
            return None
        stop = float(pl["price"]) - 0.20 * atr
        rp = risk_pct(entry, stop)
        if rp > float(POLICY["explosive_max_risk_pct"]):
            return None
        return {
            "state":"EXECUTABLE","archetype":"EXPLOSIVE_ACCEPTANCE",
            "entry_at":ts(entry_bar["open_time"]),"entry_price":entry,
            "stop":stop,"structural_low":float(pl["price"]),"risk_pct":rp,
            "retrace_ratio":max(0.0,(float(acceptance["high"].max())-float(pl["price"]))/
                                  max(float(acceptance["high"].max())-pre_low,1e-12)),
        }
    return None


def pullback(frame: pd.DataFrame, arm_idx: int, bos: float, pre: dict[str, Any]) -> dict[str, Any] | None:
    """Normal continuation: confirmed impulse high, >=0.382 pullback, confirmed low, reclaim."""
    pre_low = float(pre["price"])
    max_idx = min(len(frame)-2, arm_idx + int(POLICY["pullback_max_bars"]))
    highs = [p for p in pivots_high(frame) if p["index"] >= arm_idx and p["confirmed_index"] <= max_idx]
    if not highs:
        return None
    impulse = highs[0]
    impulse_high = float(impulse["price"])
    span = impulse_high - pre_low
    if span <= 0:
        return None
    candidates = []
    for pl in pivots_low(frame):
        if pl["index"] <= impulse["index"] or pl["confirmed_index"] > max_idx:
            continue
        retr = (impulse_high - float(pl["price"])) / span
        if retr < 0.382:
            continue
        if float(pl["price"]) < pre_low * 0.985:
            continue
        candidates.append((pl, retr))
    if not candidates:
        return None
    for pl, retr in candidates:
        start = pl["confirmed_index"]
        end = min(max_idx, start + 18)
        for i in range(start+1, end+1):
            bar = frame.iloc[i]
            local = frame.iloc[max(arm_idx, pl["index"]-3):pl["index"]+1]
            reclaim_level = float(local["high"].max())
            close, ema = float(bar["close"]), fnum(bar["ema13"])
            if not (close > reclaim_level and (ema is None or close >= ema)):
                continue
            if i+1 >= len(frame):
                continue
            confirm = frame.iloc[i+1]
            if float(confirm["close"]) < max(reclaim_level, fnum(confirm["ema13"]) or reclaim_level):
                continue
            if i+2 >= len(frame):
                continue
            entry_bar = frame.iloc[i+2]
            atr = fnum(confirm["atr14"])
            if not atr or atr <= 0:
                continue
            entry = float(entry_bar["open"])
            stop = float(pl["price"]) - 0.20 * atr
            rp = risk_pct(entry, stop)
            if rp > float(POLICY["normal_max_risk_pct"]):
                continue
            return {
                "state":"EXECUTABLE","archetype":"PULLBACK_RECLAIM",
                "entry_at":ts(entry_bar["open_time"]),"entry_price":entry,
                "stop":stop,"structural_low":float(pl["price"]),"risk_pct":rp,
                "retrace_ratio":retr,
            }
    return None


def successor(frame: pd.DataFrame, arm_at: datetime, bos: float) -> dict[str, Any]:
    indices = frame.index[frame["close_time"] >= pd.Timestamp(arm_at)].tolist()
    if not indices:
        return {"state":"NO_TRADE","reason":"ARM_CANDLE_MISSING"}
    arm_idx = indices[0]
    pre = causal_pre_low(frame.iloc[:arm_idx+1], arm_at)
    if pre is None or bos <= float(pre["price"]):
        return {"state":"NO_TRADE","reason":"BOS_GEOMETRY_INVALID"}
    x = explosive(frame, arm_idx, bos, float(pre["price"]))
    if x:
        return x
    x = pullback(frame, arm_idx, bos, pre)
    return x or {"state":"NO_TRADE","reason":"NO_CAUSAL_EXECUTION_CONFIRMATION"}


def score(frame: pd.DataFrame, plan: Mapping[str, Any], tp1: float, end: datetime) -> dict[str, Any]:
    if plan.get("state") != "EXECUTABLE":
        return {"successor_outcome":"NO_TRADE","successor_mfe_pct":None,"successor_mae_pct":None}
    entry_at, entry, stop = ts(plan.get("entry_at")), fnum(plan.get("entry_price")), fnum(plan.get("stop"))
    if not entry_at or not entry or not stop:
        return {"successor_outcome":"NO_DATA","successor_mfe_pct":None,"successor_mae_pct":None}
    w = frame[(frame["open_time"] >= pd.Timestamp(entry_at)) & (frame["open_time"] <= pd.Timestamp(end))]
    if w.empty:
        return {"successor_outcome":"NO_DATA","successor_mfe_pct":None,"successor_mae_pct":None}
    outcome, first = "HORIZON", None
    for _, bar in w.iterrows():
        ht, hs = float(bar["high"]) >= tp1, float(bar["low"]) <= stop
        if ht and hs: outcome, first = "AMBIGUOUS_SAME_5M", iso(bar["close_time"]); break
        if hs: outcome, first = "STOP_FIRST", iso(bar["close_time"]); break
        if ht: outcome, first = "TP1_FIRST", iso(bar["close_time"]); break
    return {
        "successor_outcome":outcome,
        "successor_first_at":first,
        "successor_mfe_pct":round((float(w["high"].max())/entry-1)*100,6),
        "successor_mae_pct":round((float(w["low"].min())/entry-1)*100,6),
    }


def replay_one(signal: Mapping[str, Any], client: Any) -> dict[str, Any]:
    symbol = str(signal.get("symbol") or "").upper()
    decision, fill_at = ts(signal.get("decision_at")), ts(signal.get("fill_at"))
    fill, target = fnum(signal.get("fill_price") or signal.get("entry_reference")), tp1_price(signal)
    if not decision or not fill_at or not fill or not target:
        return {"symbol":symbol,"signal_id":signal.get("signal_id"),"integrity":"FAIL","errors":["BASELINE_SOURCE_FIELDS_MISSING"]}

    end = decision + timedelta(hours=float(POLICY["outcome_horizon_hours"]))
    # One bounded fetch supplies both pre-decision causal reconstruction and outcome scoring.
    frame = prep(client.get_klines_between(
        symbol, "5m", pd.Timestamp(decision-timedelta(hours=12)), pd.Timestamp(end), limit=1000
    ))
    if frame.empty:
        return {"symbol":symbol,"signal_id":signal.get("signal_id"),"integrity":"FAIL","errors":["KLINE_FRAME_EMPTY"]}

    native = internal_bos(signal)
    if native:
        arm_at, bos, event_id = native
        arm_source = "NATIVE_5M_BOS_PROVENANCE"
    else:
        reconstructed = reconstruct_causal_arm(frame, decision)
        if not reconstructed:
            return {"symbol":symbol,"signal_id":signal.get("signal_id"),"integrity":"FAIL","errors":["CAUSAL_ARM_EVENT_MISSING"]}
        arm_at, bos, arm_source = reconstructed
        event_id = None

    pre = causal_pre_low(frame[frame["close_time"] <= pd.Timestamp(arm_at)], arm_at)
    pct = impulse_percentile(frame, pre, fill_at, fill) if pre else None
    plan = successor(frame, arm_at, bos)
    scored = score(frame, plan, target, end)
    post = frame[(frame["close_time"] >= pd.Timestamp(arm_at)) & (frame["close_time"] <= pd.Timestamp(end))]
    old_target = bool(not post.empty and float(post["high"].max()) >= target)
    base = baseline_outcome(signal)
    closed, kind, retained = False, None, None
    if base == "STOP_FIRST":
        if scored["successor_outcome"] == "TP1_FIRST":
            closed, kind = True, "REPAIRED_ENTRY_TP1_FIRST"
        elif scored["successor_outcome"] == "NO_TRADE" and not old_target:
            closed, kind = True, "CORRECT_AVOID_NO_TARGET"
    elif base == "TP1_FIRST":
        retained = scored["successor_outcome"] == "TP1_FIRST"
    improvement = None
    if fnum(plan.get("entry_price")):
        improvement = (fill / float(plan["entry_price"]) - 1) * 100
    return {
        "integrity":"PASS","symbol":symbol,"signal_id":signal.get("signal_id"),
        "strategy_id":signal.get("strategy_id"),"lane":signal.get("lane"),"baseline_outcome":base,
        "baseline_fill_at":iso(fill_at),"baseline_fill_price":fill,"baseline_invalidation":fnum(signal.get("invalid_below")),
        "baseline_tp1":target,"baseline_mfe_pct":fnum(signal.get("mfe_pct")),"baseline_mae_pct":fnum(signal.get("mae_pct")),
        "arm_event_at":iso(arm_at),"arm_event_level":bos,"arm_event_id":event_id,"arm_event_source":arm_source,
        "baseline_entry_impulse_percentile":round(pct,6) if pct is not None else None,
        "baseline_upper_30pct_impulse":bool(pct is not None and pct >= .70),
        "baseline_upper_20pct_impulse":bool(pct is not None and pct >= .80),
        "successor_state":plan.get("state"),"successor_archetype":plan.get("archetype"),
        "successor_entry_at":iso(plan.get("entry_at")),"successor_entry_price":fnum(plan.get("entry_price")),
        "successor_invalidation":fnum(plan.get("stop")),"successor_structural_low":fnum(plan.get("structural_low")),
        "successor_risk_pct":round(float(plan["risk_pct"]),6) if fnum(plan.get("risk_pct")) is not None else None,
        "successor_retrace_ratio":round(float(plan["retrace_ratio"]),6) if fnum(plan.get("retrace_ratio")) is not None else None,
        "successor_reason":plan.get("reason"),"entry_improvement_pct":round(improvement,6) if improvement is not None else None,
        "old_tp1_reached_after_arm":old_target,"defect_closed":closed,"defect_closure_kind":kind,
        "positive_control_retained":retained,**scored,**SAFETY,
    }


def run(signal_dir: Path, output: Path, start: datetime, end: datetime, client: Any | None = None) -> dict[str, Any]:
    client = client or BinancePublicClient()
    rows, excluded, incomplete = [], [], 0
    for path in sorted(signal_dir.glob("*.json")):
        s = load(path)
        if not s or not s.get("structure_provenance"):
            continue
        d = ts(s.get("decision_at"))
        if not d or not (start <= d < end):
            continue
        base = baseline_outcome(s)
        if base == "INCOMPLETE":
            incomplete += 1; continue
        symbol = str(s.get("symbol") or "").upper()
        if is_excluded_spot_symbol(symbol):
            excluded.append(symbol); continue
        try:
            row = replay_one(s, client)
        except Exception as exc:
            row = {"symbol":symbol,"signal_id":s.get("signal_id"),"integrity":"FAIL","errors":[f"{type(exc).__name__}:{exc}"]}
        rows.append(row)
        write_json(output / "evidence" / f"{s.get('signal_id')}.json", row)

    good = [r for r in rows if r.get("integrity") == "PASS"]
    defects = [r for r in good if r.get("baseline_outcome") == "STOP_FIRST"]
    controls = [r for r in good if r.get("baseline_outcome") == "TP1_FIRST"]
    closed = [r for r in defects if r.get("defect_closed")]
    retained = [r for r in controls if r.get("positive_control_retained")]
    exe = [r for r in good if r.get("successor_state") == "EXECUTABLE"]
    closure = len(closed)/len(defects) if defects else 0.0
    retention = len(retained)/len(controls) if controls else 0.0
    summary = {
        "model":MODEL,"schema_version":SCHEMA_VERSION,"observed_at":iso(datetime.now(UTC)),
        "cohort_start_at":iso(start),"cohort_end_at":iso(end),"policy":POLICY,
        "integrity":"PASS" if len(good)==len(rows) else "PARTIAL",
        "replay_row_count":len(rows),"replay_integrity_pass_count":len(good),"replay_integrity_fail_count":len(rows)-len(good),
        "excluded_legacy_symbol_count":len(excluded),"excluded_legacy_symbols":sorted(set(excluded)),
        "incomplete_signal_count":incomplete,"defect_stop_first_count":len(defects),"positive_tp1_first_count":len(controls),
        "defect_closed_count":len(closed),"defect_closure_rate":round(closure,6),
        "positive_control_retained_count":len(retained),"positive_control_retention_rate":round(retention,6),
        "successor_executable_count":len(exe),"successor_no_trade_count":len(good)-len(exe),
        "successor_tp1_first_count":sum(r.get("successor_outcome")=="TP1_FIRST" for r in exe),
        "successor_stop_first_count":sum(r.get("successor_outcome")=="STOP_FIRST" for r in exe),
        "successor_archetype_counts":dict(Counter(str(r.get("successor_archetype") or "NO_TRADE") for r in good)),
        "baseline_upper_30pct_impulse_rate":round(sum(bool(r.get("baseline_upper_30pct_impulse")) for r in good)/len(good),6) if good else None,
        "baseline_upper_20pct_impulse_rate":round(sum(bool(r.get("baseline_upper_20pct_impulse")) for r in good)/len(good),6) if good else None,
        "acceptance":{
            "minimum_defect_closure_rate":.80,"target_defect_closure_rate":.90,
            "minimum_positive_control_retention_rate":.80,
            "historical_replay_pass":closure>=.80 and retention>=.80 and len(defects)>=50 and len(controls)>=15,
            "promotion_allowed":False,"fresh_forward_required_after_replay":True,
        },
        "rows":rows,**SAFETY,
    }
    summary["snapshot_sha256"] = sha({k:v for k,v in summary.items() if k!="snapshot_sha256"})
    write_json(output / "latest.json", summary)
    return summary


def main() -> int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--signal-dir",type=Path,default=DEFAULT_SIGNALS)
    ap.add_argument("--output-root",type=Path,default=DEFAULT_OUTPUT)
    ap.add_argument("--start-at",default="2026-09-07T00:00:00Z")
    ap.add_argument("--end-at",default="2026-09-18T00:00:00Z")
    a=ap.parse_args()
    start,end=ts(a.start_at),ts(a.end_at)
    if not start or not end or end<=start:
        raise SystemExit("invalid replay window")
    result=run(a.signal_dir,a.output_root,start,end)
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},indent=2,sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
