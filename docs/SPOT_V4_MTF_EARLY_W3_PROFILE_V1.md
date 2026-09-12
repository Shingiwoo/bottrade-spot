# Spot V4 MTF Early-W3 Profile V1

Status: **RESEARCH / SHADOW ONLY — OUTSIDE DETEKSI AWAL CRITICAL PATH**

## Purpose

This profile turns the BIGTIME/USDT 15M + 30M forensic pattern into a deterministic research state machine while preserving current `DETEKSI AWAL` delivery latency.

Working sequence:

`15M early LL/LH transition -> LH reclaim -> W1 impulse -> 30M W2 context -> 15M refinement -> W3 candidate`.

The profile is not a standalone trading strategy and has no READY or execution authority.

## Zero-delay architecture

V1 is stored under `research/mtf_early_w3_profile_v1.py`, outside the active Spot notifier package. It is not imported by `telegram_initial_detection_v1.py` or `initial_detection_structure_snapshot_v1.py`.

Therefore the active notification path remains:

`first discovery -> existing causal snapshot/delivery path -> DETEKSI AWAL`

and MTF research runs separately from that critical path.

This is deliberate. Requiring a completed 30M W2 or 15M refinement before initial notification would turn entry confirmation into a detection prerequisite and reintroduce the latency problem the initial-detection channel was created to remove.

## Timeframe ownership

- **15M is primary** for early structure detection and future execution refinement research.
- **30M is secondary** structural/W2 context.
- 30M context is derived by resampling an already-available causal 15M frame; the MTF classifier itself makes no Binance HTTP request.
- A fully closed 30M candle requires both 15M constituents.
- If only the first 15M constituent of the current 30M bucket is closed, the derived bar is explicitly **provisional** and cannot be represented as closed 30M confirmation.

## State machine

Research states:

- `EARLY_STRUCTURE_DETECTED`
- `LH_RECLAIM_PENDING`
- `W1_IMPULSE_CONFIRMED`
- `W2_30M_PULLBACK`
- `W2_30M_FIB_ZONE`
- `W2_30M_FIB_ZONE_PROVISIONAL`
- `ENTRY_REFINEMENT_15M`
- `W3_ENTRY_CANDIDATE`
- `INVALID`
- `NO_SETUP`

`DETEKSI AWAL` does not wait for these later states. They describe progression after/around detection for replay and forward research.

## Fibonacci ownership

The existing deterministic Elliott research classifier owns W1/W2 geometry. V1 observes the current 0.383 and 0.500 research levels. A 30M W2 zone is context; 15M remains the refinement owner.

The intended geometry is:

1. terminal bearish LL/LH structure;
2. LH reclaim / W1 impulse;
3. higher-timeframe 30M pullback toward 0.383-0.500;
4. local 15M refinement inside that context;
5. W3 candidate only after causal rebound evidence.

## Confluence observability

V1 records, but does not gate production on:

- latest causal bullish 15M three-candle FVG;
- terminal-LL demand candle zone;
- overlap of those zones with the derived 30M Fibonacci region;
- 15M volume ratio versus the prior 20 closed candles;
- a research-only confluence score.

These fields exist to test incremental edge versus the previously weak Fib-only baseline. They are not production thresholds.

## BIGTIME/USDT positive fixture

The user-observed BIGTIME pattern is the first positive forensic fixture. Exact historical reconstruction at detection timestamp `2026-09-11T22:17:39.089239Z` produced:

- `MTF_STAGE=W3_ENTRY_CANDIDATE`
- `15M_STAGE=EW_W3_CANDIDATE`
- `30M_CLOSED_STAGE=EW_W3_CANDIDATE`
- derived 30M Fib 0.500 = `0.006725`
- derived 30M Fib 0.383 = `0.00677999`
- 15M volume ratio/20 = `1.67472` (expansion true)
- research confluence score = `60`
- `ENTRY_AUTHORITY=NO`

The 30M Fibonacci region matches the chart observation around 0.00672-0.00678. This is a positive fixture, not proof of general profitability. No BIGTIME-specific symbol rule is present in the implementation.

Historical BIGTIME `DETEKSI AWAL` price `0.00657` is not a valid entry baseline because the old tracker paired an older checkpoint price with a later discovery timestamp. Binance 1M reconstruction around the discovery timestamp was near 0.00692. Replay therefore uses the immutable detection timestamp plus reconstructed Binance market data, or post-fix `first_discovered_price` events.

## Causality

For detection-time reconstruction, input 15M bars must satisfy `close_time < first_discovered_at`. Closed 30M bars are assembled only from two admitted 15M constituents. A one-constituent 30M bucket is provisional.

No future candle, settlement, MFE/MAE, later TP result, or post-outcome selector may be used to assign a detection-time state.

## Latency evidence

The BIGTIME staged classifier required no additional Binance HTTP call. Local MTF computation benchmark was about 187 ms on the VPS, but V1 is intentionally **not** executed in the Telegram critical path, so this CPU cost is not added to `DETEKSI AWAL` delivery.

## Safety invariants

- `AUTHORITY=RESEARCH_SHADOW_ONLY`
- `EXECUTION_EFFECT=NONE`
- `READY_MUTATION=NO`
- `STRATEGY_MUTATION=NO`
- `RISK_MUTATION=NO`
- `ROOM_MUTATION=NO`
- `LIVE_ORDER_CHANGE=NO`
- `TELEGRAM_FORMAT_CHANGE=NO`
- `DETEKSI_AWAL_CRITICAL_PATH_CHANGE=NO`
- `DETEKSI_AWAL_DELAY_DEPENDENCY=NO`

## Promotion requirement

Before any production Entry Planner use, replay and forward evidence must compare at least:

1. Fib-only baseline;
2. 15M structure + Fib;
3. 15M + 30M W2 context;
4. 15M + 30M + FVG/demand/volume confluence.

Required outcome fields include MFE, MAE, time-to-+4%, time-to-+8%, structural invalidation, and direct-stop ordering. Any production threshold or active Entry Planner dependency requires a separate versioned promotion decision.