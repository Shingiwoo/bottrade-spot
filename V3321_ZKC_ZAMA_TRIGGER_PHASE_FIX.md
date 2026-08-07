# v3.3.21 ZKC/ZAMA Trigger and Phase Fix

## ZKC defect

v3.3.20 produced a late Pullback READY although the immutable trigger
showed:

- confirmed=false
- cross_up=false
- close_above_ema13=false

v3.3.21 recomputes the Pullback trigger from closed 15m history and
refuses READY until that trigger is actually confirmed.

A recent impulse followed by a drawdown greater than the existing
controlled-pullback maximum (12%) is classified as
`POST_PUMP_RETRACE` and cannot become READY.

## ZAMA continuation

ZAMA remains eligible for `CONTINUATION_RECLAIM` when:

- EMA13 hold and higher-low setup is detected;
- no continuation blocker remains;
- a closed 5m candle reclaims micro-LH;
- phase is not POST_PUMP_RETRACE;
- execution remains in the trigger-centered zone;
- TP1 room, risk, R:R, and anti-chase pass.

## Live proof

Live signals now report:

- before_pump_complete=null
- before_pump_proof_status=UNPROVEN_LIVE

Only historical replay may set before_pump_complete true or false.

## Initial impulse

`INITIAL_IMPULSE_15M` detects a closed 15m micro-high breakout with:

- minimum 6% impulse from the local base;
- volume acceleration >=1.25x;
- rising EMA13;
- bullish closed candle;
- non-bearish HTF context.

An extended impulse becomes WAIT_RETEST rather than chase.
