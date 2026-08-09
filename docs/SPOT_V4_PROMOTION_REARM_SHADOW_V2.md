# SPOT V4 Promotion/Re-arm Shadow V2

Status: **research / read-only**

## Why V2 exists

The first 12-symbol `SPOT_V4_PERSISTENT_PROMOTION_REARM_SHADOW_V1` replay was technically clean but failed the strategy acceptance objective:

- baseline R5: 4 READY symbols, 15 READY generations, 8 TP1_FIRST / 7 STOP_FIRST, 53.333% TP1 rate;
- V4 V1: 4 READY symbols, 8 READY generations, 3 TP1_FIRST / 5 STOP_FIRST, 37.5% TP1 rate;
- coverage delta: 0.

V1 replayed each generation at the first later persistent-acceptance timestamp. That is useful as a counterfactual, but it can replace an already-valid baseline READY geometry with a later geometry. In the observed cohort this removed previously-good baseline READY rows, including the ZBT and POWR contribution.

That is not the intended production semantics. Persistent acceptance/re-arm must be an **additive recovery path**, not a replacement for canonical READY that already existed.

## V2 methodology

V2 consumes persisted reports only:

1. R5 is the immutable baseline.
2. Every R5 generation already marked `strategy_ready_executable_shadow=true` is preserved exactly.
3. V1 persistent acceptance may add a READY only when the same `(symbol, generation_number)` was not READY in R5.
4. A V1 READY for an already-READY baseline generation is counted as a duplicate audit row and cannot replace the baseline outcome.
5. Accepted-but-non-READY rows are attributed to broad post-acceptance blocker families: `TRIGGER`, `SUPPORT`, `ROOM`, `SUPPORT_MATURITY`, `SMC`, `RISK`, `CHASE`, `PLAN_OTHER`, `UNEXPLAINED`.
6. No market data is fetched and no production/runtime state is changed.

Generation matching intentionally uses `(symbol, generation_number)`. R5 and V1 both redetect the same full-horizon sequence from the same persisted anchor; their internal ID namespaces differ because V4 introduced new lineage/generation identifiers.

## What V2 answers

V2 separates three questions that V1 mixed together:

- What was already valid in the R5 baseline?
- What READY opportunities are genuinely new because persistent acceptance recovered a previously non-READY generation?
- For accepted generations that still fail READY, which executability families are responsible?

This is necessary before any canonical SPOT V4 gate is changed.

## Run

```bash
TARGET=/home/coin_screener_v3_3_35_package
GIT=/home/bottrade-spot-sync
PY="$TARGET/.venv/bin/python"

R5="$TARGET/research/continuation_rearm_v6_r5/report_20260809T132736Z.json"
V1="$TARGET/research/spot_v4_promotion_rearm_shadow_v1/report_20260809T231129Z.json"
OUT="$TARGET/research/spot_v4_promotion_rearm_shadow_v2"
mkdir -p "$OUT"

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

"$PY" \
  "$GIT/scripts/spot_v4_promotion_rearm_shadow_v2.py" \
  --r5-report "$R5" \
  --v1-report "$V1" \
  --json-out "$OUT/report_${STAMP}.json"
```

## Decision policy

Do not promote persistent acceptance merely because the combined count increases.

Required evidence remains:

- baseline READY preservation = 100%;
- no baseline READY dropped;
- new READY quality must be measured separately;
- combined symbol coverage should improve materially;
- combined canonical TP1 rate must not deteriorate;
- risk, room, SMC and anti-chase thresholds stay unchanged during research.

The final SPOT V4.0.0 promotion remains **HOLD** until these gates and the later production integration/acceptance gates pass.
