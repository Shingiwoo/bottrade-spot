# Spot V4 — Session 4: Causal Multi-TF Momentum Packet

Status: SESSION 4 COMPLETE / RESEARCH SHADOW ONLY / NO RUNTIME DEPLOY
Date: 2026-10-07

## Scope

Session 4 closes the confirmed SOP-ANALISIS-CRYPTO-v2.1 momentum gap:

- RSI14 + RSI slope for D1 / 12H / 8H / 6H / 4H / 1H / 15M / 5M.
- MACD(12,26,9) line / signal / histogram / previous histogram / histogram slope.
- MACD zero-line state.
- closed-candle authority.
- live candle is provisional/developing only.
- shadow wiring into the Session-2 evidence contract.

No strategy, READY, PAPER, Telegram, BE, or live-order authority is introduced.

## Binance source contract

Official Binance Spot documentation was rechecked on 2026-10-07.

GET /api/v3/klines remains the Spot kline endpoint. Required SOP intervals are supported:

5m / 15m / 1h / 4h / 6h / 8h / 12h / 1d

Klines provide close_time. Session 4 uses close_time <= decision time for authoritative momentum and excludes the currently open candle.

## New producer

screener_v33/spot_v4/sop_momentum_packet_v1.py

Model: SPOT_V4_SOP_MOMENTUM_PACKET_V1 / schema 1.0.0.

Per-TF minimum fields:

rsi14, rsi_slope, macd_line, macd_signal, macd_histogram, macd_histogram_prev, macd_histogram_slope, macd_zero_line_state, candle_closed.

Additional causal provenance includes closed_bar_count, live_candle_present, source_event_at, CLOSED_CANDLE_ONLY authority, and provisional-live exclusion.

Calculation:

MACD = EMA12 - EMA26
SIGNAL = EMA9(MACD)
HISTOGRAM = MACD - SIGNAL

Frozen contract:

closed_candle_authority = true
live_candle_role = PROVISIONAL_DEVELOPING_ONLY
all_timeframes_must_agree = false
decision_authority = NONE
execution_effect = NONE

## SOP Analysis Data Packet V2.2

Packet family remains SOP_ANALYSIS_DATA_PACKET_V2 / schema 2.2.0 / SOP_V2_1_DATA_REQUIREMENTS_PACKET.

technical_smc now requires momentum_status, momentum for all eight TFs, and momentum_contract.

The JSON schema and packet validator require the momentum block. Missing momentum fails closed instead of being inferred.

## Shadow confluence adapter

screener_v33/spot_v4/confluence_momentum_evidence_v1.py

Model: SPOT_V4_CONFLUENCE_MOMENTUM_EVIDENCE_ADAPTER_V1.

Roles:

D1 / 12H / 8H / 6H = CONTEXT_RISK_MODIFIER
4H / 1H / 15M / 5M = CONFIRMATION

No timeframe is HARD_REQUIREMENT. No all-green rule, score, or vote is introduced.

## Validation

Session-2 evidence contract tests = 14 PASS
Existing SOP Data Packet V2 tests = 10 PASS
Session-4 momentum packet tests = 4 PASS
Session-4 momentum adapter tests = 4 PASS
TOTAL = 32 PASS / 0 failed

Python compilation passed for the producer, adapter, packet model, and live runner.

A read-only BTCUSDT smoke packet on the VPS passed with technical status COMPLETE, momentum status COMPLETE, all eight TF rows COMPLETE, candle_closed=true on all authoritative rows, live candle present but excluded from authority, all_timeframes_must_agree=false, decision_authority=NONE, execution_effect=NONE.

The temporary smoke artifact was removed.

## Safety

RUNTIME_DEPLOY = NO
READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
NEW_SCHEDULER = NO

FINAL_STATUS = PASS_SESSION4_CAUSAL_MULTI_TF_MACD_PACKET

## Next allowed session

Session 5 only: build the shadow thesis/confluence reconciler using evidence contracts created in Sessions 2–4. Do not add new indicator producers unless a new gap is explicitly proven.
