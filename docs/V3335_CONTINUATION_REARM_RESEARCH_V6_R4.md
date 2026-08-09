# Coin Screener v3.3.35 — Continuation Rearm V6 R4

## Purpose

V6 R4 expands continuation-rearm validation from the narrow persisted V5 trigger-context cohort to the twelve historical high-mover positive-control symbols used by V1:

- DODOUSDT
- ZBTUSDT
- VICUSDT
- HMSTRUSDT
- POWRUSDT
- PYRUSDT
- TUTUSDT
- NOMUSDT
- BICOUSDT
- SYNUSDT
- HEIUSDT
- HFTUSDT

The objective is to determine whether the TUT pattern — early STOP generations followed by a later clean TP1-first continuation generation — generalizes across the control cohort.

## Input denominator

R4 consumes an already-persisted V1 report from:

`research/continuation_rearm_v1/report_*.json`

V1 is not recomputed. For every requested symbol, R4 selects the earliest stitched macro episode and starts replay at the best available promotion anchor:

1. `first_armed_at`
2. `first_watch_at`
3. `first_discovered_at`
4. `checkpoint_start`

Missing controls are reported explicitly. `COMPLETE_REQUESTED_SYMBOL_COVERAGE=TRUE` is required before treating the result as the intended 12-symbol denominator.

## Normalized geometry caveat

R4 evaluates all controls using the unchanged `MAIN / PRE_PUMP_STRUCTURE_ARMED` research geometry. This gives one comparable risk/TP/chase policy across symbols, but it is not an assertion that every historical control was actually classified into that exact production mode at its anchor timestamp.

Accordingly R4 remains attribution/replay research, not production-mode reconstruction.

## Replay contract

For every control lineage R4:

- scans the complete bounded historical horizon using the R2 full-horizon generation detector;
- keeps closed-candle / point-in-time generation requirements;
- recomputes canonical point-in-time S/R and room;
- recomputes SMC direction/confluence;
- builds execution-support candidates using the V6 support hierarchy;
- applies the existing MAIN/PRE_PUMP risk cap;
- applies the existing room, chase and RR policies;
- labels `strategy_ready_executable_shadow` only when the unchanged research plan passes;
- performs ordered TP1/stop replay using the existing V3 exchange-history replay method;
- feeds READY generations into the unchanged V6 R3 attribution/rule-sweep functions.

## Important interpretation

R3 rules remain descriptive probes only. Examples include:

- `RISK_LE_2P0`
- `RISK_LE_2P5`
- `SUPPORT_AGE_LE_5M`
- `SUPPORT_DISTANCE_LE_1P5`
- `TP1_DISTANCE_LE_4P25`
- `COMPACT_GEOMETRY`
- `BALANCED_REACCELERATION`

No rule is promoted to a production gate from R4 automatically. A rule with a high hit rate but small denominator remains insufficient evidence.

Canonical outcomes remain separate from the research +4% milestone:

- `TP1_FIRST`
- `STOP_FIRST`
- `FOUR_PCT_BEFORE_STOP` is research attribution only and does not rewrite a canonical stop outcome.

## Safety invariants

R4 must preserve:

- core strategy unchanged;
- risk caps unchanged;
- room threshold unchanged;
- SMC threshold unchanged;
- chase threshold unchanged;
- RR threshold unchanged;
- READY creation unchanged;
- production generation cap unchanged;
- executor unchanged;
- Telegram/lifecycle state untouched;
- main shadow restart not required;
- acceptance clock not reset.

Historical full live-book spread/exchange-status reconstruction remains unavailable, so R4 does not claim exact live-book executability.

## Validation commands

```bash
cd /home/bottrade-spot-sync

PY=/home/coin_screener_v3_3_35_package/.venv/bin/python

$PY -m compileall -q \
  scripts/spot_continuation_rearm_research_v6_r4.py \
  tests/test_spot_continuation_rearm_research_v6_r4.py

$PY -W error::DeprecationWarning -m pytest -q \
  tests/test_spot_continuation_rearm_research_v6_r1.py \
  tests/test_spot_continuation_rearm_research_v6_r2.py \
  tests/test_spot_continuation_rearm_research_v6_r3.py \
  tests/test_spot_continuation_rearm_research_v6_r4.py

$PY -W error::DeprecationWarning -m pytest -q
```

Expected targeted count after R4: `17 passed`.

Expected full-suite count if no other tests are added: `455 passed`.

## Cohort run

```bash
TARGET=/home/coin_screener_v3_3_35_package
GIT=/home/bottrade-spot-sync
PY=$TARGET/.venv/bin/python
OUT=$TARGET/research/continuation_rearm_v6_r4
mkdir -p "$OUT"

V1_REPORT="$(ls -1t "$TARGET"/research/continuation_rearm_v1/report_*.json | head -1)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

MALLOC_ARENA_MAX=2 \
OPENBLAS_NUM_THREADS=1 \
OMP_NUM_THREADS=1 \
MKL_NUM_THREADS=1 \
/usr/bin/time -v \
"$PY" "$GIT/scripts/spot_continuation_rearm_research_v6_r4.py" \
  --target "$TARGET" \
  --v1-report "$V1_REPORT" \
  --replay-horizon-hours 96 \
  --generation-comparison-cap 12 \
  --json-out "$OUT/report_${STAMP}.json" \
  2>&1 | tee "$OUT/run_${STAMP}.log"
```

## Primary decision fields

The production decision must be based on cohort-level fields, not TUT alone:

- `COMPLETE_REQUESTED_SYMBOL_COVERAGE`
- `READY_GENERATION_COUNT`
- `READY_SYMBOL_COUNT`
- `RESOLVED_TP1_STOP_COUNT`
- `TP1_FIRST_COUNT`
- `STOP_FIRST_COUNT`
- `CANONICAL_TP1_RATE_PCT`
- every predeclared R3 `RULE=... SUMMARY=...`
- per-symbol `SYMBOL_SUMMARY`
- `FRAME_ERROR_COUNT`

A narrow production quality-reset patch should remain on hold unless the cohort provides enough resolved observations and a predeclared rule improves TP1 quality without collapsing coverage to one or two symbols.
