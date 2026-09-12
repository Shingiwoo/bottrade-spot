# Spot V4 MTF Early-W3 Profile V1

Status: **RESEARCH / SHADOW ONLY**

## Purpose

This profile turns the BIGTIME/USDT 15M + 30M forensic pattern into a deterministic research state machine without delaying `DETEKSI AWAL`.

The working sequence is:

`15M early LL/LH transition -> LH reclaim -> W1 impulse -> 30M W2 context -> 15M refinement -> W3 candidate`.

The profile is not a standalone strategy and has no READY or execution authority.

## Timeframe ownership

- **15M is primary** for early structure detection and execution refinement.
- **30M is secondary** structural/W2 context.
- 30M closed context is derived by resampling the already-fetched causal 15M Binance Spot klines.
- If only the first 15M constituent of the current 30M bucket is closed, the derived bar is marked **provisional** and cannot be represented as closed 30M confirmation.
- No additional Binance HTTP request is added to the initial-detection path. This is the latency guard.

## State machine

Research states:

- `EARLY_STRUCTURE_DETECTED`
- `LH_RECLAIM_PENDING`
- `LH_RECLAIMED`
- `W1_IMPULSE_CONFIRMED`
- `W2_30M_PULLBACK`
- `W2_30M_FIB_ZONE`
- `W2_30M_FIB_ZONE_PROVISIONAL`
- `ENTRY_REFINEMENT_15M`
- `W3_ENTRY_CANDIDATE`
- `INVALID`
- `NO_SETUP`

`DETEKSI AWAL` remains independent of waiting for the later states. The state machine is progression evidence after detection, not a precondition for emitting the initial notification.

## Fibonacci ownership

The existing Elliott research classifier owns W1/W2 geometry. V1 observes the current 0.383 and 0.500 research levels. A 30M W2 zone is context; the 15M layer remains the execution-refinement owner.

## Confluence observability

V1 records, but does not gate on:

- latest causal bullish 15M three-candle FVG;
- terminal-LL demand candle zone;
- overlap of those zones with the derived 30M Fibonacci region;
- 15M volume ratio versus the prior 20 closed candles.

A research-only confluence score is emitted to support replay. It is not a production threshold.

## BIGTIME/USDT fixture

The user-observed BIGTIME pattern is the first positive forensic fixture:

- terminal bearish LL/LH sequence;
- LH reclaim / bullish structure flip;
- W1 impulse;
- 30M retracement around the 0.382-0.5 area;
- 15M refinement inside that higher-timeframe pullback;
- subsequent continuation.

The implementation must detect the geometry generically. No symbol-specific rule or BIGTIME hard-code is permitted.

Historical BIGTIME `DETEKSI AWAL` price is not a valid entry baseline because the old tracker paired an older checkpoint price with a later discovery timestamp. For replay, use the immutable detection timestamp and reconstruct causal Binance market data, or use post-fix `first_discovered_price` records.

## Causality

The initial snapshot admits only 15M candles with `close_time < first_discovered_at`. Closed 30M bars are assembled only from two admitted 15M constituents. A one-constituent 30M bucket is explicitly provisional.

No future candle, settlement, MFE/MAE, later TP result or post-outcome selector is used to assign the detection-time state.

## Safety invariants

- `AUTHORITY=RESEARCH_SHADOW_ONLY`
- `EXECUTION_EFFECT=NONE`
- `READY_MUTATION=NO`
- `STRATEGY_MUTATION=NO`
- `RISK_MUTATION=NO`
- `ROOM_MUTATION=NO`
- `LIVE_ORDER_CHANGE=NO`
- `TELEGRAM_FORMAT_CHANGE=NO`
- `DETEKSI_AWAL_DELAY_DEPENDENCY=NO`

## Promotion requirement

Before any production Entry Planner use, replay and forward evidence must compare at least:

1. Fib-only baseline;
2. 15M structure + Fib;
3. 15M + 30M W2 context;
4. 15M + 30M + FVG/demand/volume confluence.

Required outcome fields include MFE, MAE, time-to-+4%, time-to-+8%, structural invalidation, and direct-stop ordering. Any production threshold requires a separate versioned promotion decision.