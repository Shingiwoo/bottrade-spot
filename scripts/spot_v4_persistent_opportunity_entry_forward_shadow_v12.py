#!/usr/bin/env python3
from __future__ import annotations

"""Exact Early Entry + Macro Context feature-parity wrapper for forward shadow.

V1 established forward-only persistent lineage and the Entry Engine V2 shadow
policy. V1.1 corrected Early Entry structural feature parity before any sample
entered the cohort. A second pre-sample audit found that Macro Context return
and relative-strength ownership also needed exact parity:

- 15m return = latest closed 5m versus 3 closed 5m bars earlier;
- 1h return  = latest closed 5m versus 12 closed 5m bars earlier;
- 4h return  = latest closed 5m versus 48 closed 5m bars earlier;
- RS = coin horizon return - BTC horizon return on the identical 5m horizon.

This wrapper changes only market-observer feature semantics. It reuses the V1
persistent state, Strategy Matrix thresholds, MEDIUM_MOMENTUM V1.1 structural
invalidation owner, hard 4% risk cap, soft ROOM research role, outcome settling,
and all mutation guards.
"""

import argparse
import importlib.util
from pathlib import Path
import sys
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_PERSISTENT_OPPORTUNITY_ENTRY_FORWARD_SHADOW_V1_2"
SCHEMA_VERSION = "1.2.0"
FEATURE_OWNER = "SPOT_V4_EARLY_ENTRY_SHADOW_V1_CAUSAL_FEATURES+SPOT_V4_MACRO_CONTEXT_SHADOW_V1"


def _load_v11():
    path = Path(__file__).resolve().with_name(
        "spot_v4_persistent_opportunity_entry_forward_shadow_v11.py"
    )
    spec = importlib.util.spec_from_file_location("persistent_entry_forward_shadow_v11", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"V11_MODULE_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


v11 = _load_v11()
base = v11.base


def _horizon_return(closes: Sequence[float], bars: int) -> float | None:
    if len(closes) < bars + 1:
        return None
    return base._pct(closes[-1], closes[-(bars + 1)])


def _scan_frames(client: Any, pd: Any, symbol: str, observed_at: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    frames = {
        "5m": client.get_klines(symbol, "5m", 120, as_of=pd.Timestamp(observed_at)),
        "15m": client.get_klines(symbol, "15m", 120, as_of=pd.Timestamp(observed_at)),
        "1h": client.get_klines(symbol, "1h", 80, as_of=pd.Timestamp(observed_at)),
        "4h": client.get_klines(symbol, "4h", 80, as_of=pd.Timestamp(observed_at)),
    }
    btc = {
        "5m": client.get_klines("BTCUSDT", "5m", 120, as_of=pd.Timestamp(observed_at)),
        "1h": client.get_klines("BTCUSDT", "1h", 80, as_of=pd.Timestamp(observed_at)),
        "4h": client.get_klines("BTCUSDT", "4h", 80, as_of=pd.Timestamp(observed_at)),
    }
    return frames, btc


def build_market_facts(
    *,
    symbol: str,
    frames: Mapping[str, Any],
    btc_frames: Mapping[str, Any],
    observed_at: Any,
) -> dict[str, Any]:
    c5 = base._frame_values(frames.get("5m"), "close")
    h5 = base._frame_values(frames.get("5m"), "high")
    l5 = base._frame_values(frames.get("5m"), "low")
    v5 = base._frame_values(frames.get("5m"), "volume")
    c15 = base._frame_values(frames.get("15m"), "close")
    h15 = base._frame_values(frames.get("15m"), "high")
    btc5 = base._frame_values(btc_frames.get("5m"), "close")

    if len(c5) < 49 or len(c15) < 14 or len(btc5) < 49:
        raise ValueError("MARKET_FRAMES_INCOMPLETE")

    ema5 = base._ema(c5, 13)
    ema15 = base._ema(c15, 13)
    price = float(c5[-1])

    coin_ret_15m = _horizon_return(c5, 3)
    coin_ret_1h = _horizon_return(c5, 12)
    coin_ret_4h = _horizon_return(c5, 48)
    btc_ret_15m = _horizon_return(btc5, 3)
    btc_ret_1h = _horizon_return(btc5, 12)
    btc_ret_4h = _horizon_return(btc5, 48)
    rs15m = None if coin_ret_15m is None or btc_ret_15m is None else coin_ret_15m - btc_ret_15m
    rs1h = None if coin_ret_1h is None or btc_ret_1h is None else coin_ret_1h - btc_ret_1h
    rs4h = None if coin_ret_4h is None or btc_ret_4h is None else coin_ret_4h - btc_ret_4h

    ema5_hold = v11._strict_hold(c5, ema5)
    ema15_hold = v11._strict_hold(c15, ema15)
    above_ema5 = bool(ema5 and price >= ema5[-1])
    higher_low = bool(len(l5) >= 3 and l5[-1] > l5[-2])
    previous_1h_high = max(h5[-12:]) if len(h5) >= 12 else max(h5)
    previous_4h_high = max(h5[-48:]) if len(h5) >= 48 else max(h5)
    vs_prev1h = base._pct(price, previous_1h_high)
    vs_prev4h = base._pct(price, previous_4h_high)

    bos15 = False
    if len(c15) >= 9 and len(h15) >= 9:
        bos15 = c15[-1] > max(float(x) for x in h15[-9:-1])
    reclaim15 = False
    if len(c15) >= 2 and len(ema15) >= 2:
        reclaim15 = c15[-2] <= ema15[-2] and c15[-1] > ema15[-1]

    facts = {
        "symbol": str(symbol).upper(),
        "detection_at": base._iso(observed_at),
        "observer_detection_age_min": 0.0,
        "fill_move_pct": 0.0,
        "ema5_hold": ema5_hold,
        "ema15_hold": ema15_hold,
        "higher_low_5m": higher_low,
        "above_ema13_5m": above_ema5,
        "dist_ema13_5m_pct": base._pct(price, ema5[-1]),
        "vs_prev1h_high_pct": vs_prev1h,
        "vs_prev4h_high_pct": vs_prev4h,
        "macro_available": True,
        "macro_regime": "BTC_CONTEXT_AVAILABLE",
        "btc_stress_state": None,
        "coin_ret_15m_pct": coin_ret_15m,
        "coin_ret_1h_pct": coin_ret_1h,
        "coin_ret_4h_pct": coin_ret_4h,
        "rs_15m_vs_btc_pp": rs15m,
        "rs_1h_vs_btc_pp": rs1h,
        "rs_4h_vs_btc_pp": rs4h,
        "usdt_d_delta_1h_pp": None,
        "usdt_d_delta_4h_pp": None,
    }
    return {
        "observed_at": base._iso(observed_at),
        "symbol": str(symbol).upper(),
        "price": price,
        "facts": facts,
        "structure": {
            "ema13_hold_5m_closed": ema5_hold,
            "ema13_hold_15m_closed": ema15_hold,
            "above_ema13_5m": above_ema5,
            "higher_low_5m_proxy": higher_low,
            "bos_15m": bos15,
            "reclaim_15m": reclaim15,
            "structure_15m": bool(
                ema15_hold >= 4
                and ((vs_prev4h is not None and vs_prev4h >= -2.0) or bos15 or reclaim15)
            ),
            "execution_5m": bool(above_ema5 and ema5_hold >= 1 and higher_low),
            "volume_accel_vs_prior8_median": base._volume_accel(v5),
        },
        "closed_candle_only": True,
        "feature_owner": FEATURE_OWNER,
        "feature_parity": {
            "previous_1h_high": "MAX_LAST_12_CLOSED_5M_HIGHS",
            "previous_4h_high": "MAX_LAST_48_CLOSED_5M_HIGHS",
            "ema13_hold": "STRICT_CLOSE_GTE_EMA13",
            "higher_low_5m_proxy": "LATEST_LOW_GT_PREVIOUS_LOW",
            "return_15m": "CLOSED_5M_HORIZON_3_BARS",
            "return_1h": "CLOSED_5M_HORIZON_12_BARS",
            "return_4h": "CLOSED_5M_HORIZON_48_BARS",
            "relative_strength": "COIN_RETURN_MINUS_BTC_RETURN_SAME_5M_HORIZON",
        },
    }


def run(**kwargs):
    base.MODEL = MODEL
    base.SCHEMA_VERSION = SCHEMA_VERSION
    base.build_market_facts = build_market_facts
    base._scan_frames = _scan_frames
    result = base.run(**kwargs)
    result["feature_owner"] = FEATURE_OWNER
    result["feature_parity_version"] = SCHEMA_VERSION
    if isinstance(result.get("contract"), dict):
        result["contract"]["market_feature_owner"] = FEATURE_OWNER
        result["contract"]["relative_strength_owner"] = "SPOT_V4_MACRO_CONTEXT_SHADOW_V1"
        result["contract"]["return_horizons"] = {"15m": "3x5m", "1h": "12x5m", "4h": "48x5m"}
    output_root = kwargs.get("output_root")
    if output_root is not None:
        base._atomic_json(Path(output_root) / "latest_summary.json", result)
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1/app"))
    parser.add_argument("--early-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_early_entry_shadow_v1"))
    parser.add_argument("--output-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_persistent_opportunity_entry_forward_shadow_v1_2"))
    parser.add_argument("--source-git-sha", required=True)
    args = parser.parse_args(argv)
    summary = run(
        app_root=args.app_root,
        early_root=args.early_root,
        output_root=args.output_root,
        source_git_sha=args.source_git_sha,
    )
    print(base.json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0 if int((summary.get("counts") or {}).get("error_count") or 0) == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
