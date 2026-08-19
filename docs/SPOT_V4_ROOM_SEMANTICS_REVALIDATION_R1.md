# Spot V4 Room Semantics Revalidation R1

Status: **RESEARCH / FORENSIC ONLY / NO STRATEGY CHANGE**

This replay follows the validated Room Threshold Sensitivity Forensic V1. That sensitivity showed that lowering the active room minimum from 4% to 3% or 2% did not rescue any primary TUT/RED/LA/XAI generation, while 2% increased control pressure. The next question is therefore room semantics and point-in-time resistance provenance, not threshold relaxation.

## Goals

R1 recomputes canonical room evidence at each accepted primary generation and separates these states explicitly:

```text
OPEN_ROOM_NO_ACTIVE_RESISTANCE
ROOM_EVIDENCE_UNAVAILABLE
INSIDE_ACTIVE_RESISTANCE
NUMERIC_ROOM_PASS
NUMERIC_ROOM_FAIL
```

`OPEN_ROOM_NO_ACTIVE_RESISTANCE` is a PASS with `room_pct = null`. It is not represented by a fabricated numeric 4.0% proxy. `ROOM_EVIDENCE_UNAVAILABLE` is a distinct fail-closed state.

The active policy remains:

```text
SNR_MIN_ROOM_TO_RESISTANCE_PCT = 4.0
```

## Canonical room scope

The canonical room recomputation remains exactly the existing S/R set:

```text
5m / 15m / 1h / 4h
```

These are the only timeframes allowed to affect the fresh-room classification in this replay.

## 6H / 8H / 12H / 1D / 1W comparison

The replay also fetches closed historical candles at each `accepted_at` for:

```text
6h / 8h / 12h / 1d / 1w
```

These are **diagnostic overlays only** and have `gate_effect = NONE`.

Their roles are deliberately separated:

- `6h / 8h / 12h`: intermediate HTF comparison between current 4H structure and daily structure. This shows whether a resistance that looks restrictive on 4H persists when the aggregation window is widened.
- `1d`: daily HTF resistance comparison. It can reveal a major daily barrier omitted by the canonical 4H room engine, but it is not promoted to a READY veto in this study.
- `1w`: macro warning only. Weekly zones are too coarse to become an automatic nearest-room gate for FAST/MEDIUM entries without separate evidence.

Binance historical klines are requested with `as_of = accepted_at`; the client removes every candle not closed by that timestamp. No future candle is available to the comparison.

## Why comparison rather than immediate promotion

Adding more timeframes can either improve context or over-block valid momentum. A weekly resistance can be structurally meaningful while still being too coarse for a 4% execution-room decision. R1 therefore measures how often each comparison timeframe places active resistance within 4% of the accepted entry without changing READY semantics.

The output reports, for each timeframe:

```text
resolved_with_data_count
resistance_within_4pct_count
resistance_within_4pct_symbols
gate_effect = NONE
```

Each generation also records the nearest active comparison resistance and its distance from entry.

## Decision rules after replay

The replay is intended to support the following decisions:

1. If source room blockers disappear under correct canonical 5m/15m/1h/4h point-in-time recomputation, classify a room revalidation/semantics defect.
2. If fresh canonical room remains below 4%, preserve the original rejection.
3. If 6h/8h/12h consistently agree with 4h, they add little value to production room gating.
4. If 6h/8h/12h consistently identify meaningful resistance missed by 4h, evaluate them later as a separate HTF context feature, not by silently changing canonical room.
5. If 1d adds useful discrimination, test it in a matched winner/loser cohort before any gate change.
6. Keep 1w as warning/context unless a separate study proves production benefit.

## Safety invariants

```text
READ_ONLY                 = TRUE
EXECUTION_EFFECT          = NONE
PRODUCTION_GATE_CHANGE    = NO
THRESHOLD_CHANGE          = NO
ACTIVE_ROOM_MIN_PCT       = 4.0
RISK_POLICY_CHANGE        = NO
SMC_POLICY_CHANGE         = NO
ANTI_CHASE_CHANGE         = NO
CANONICAL_READY_CREATED   = NO
ACTIVE_PAPER_CHANGE       = NO
LIVE_ORDER_CHANGE         = NO
FAIR_COLLECTOR_RESET      = NO
```
