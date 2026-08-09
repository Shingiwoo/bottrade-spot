# v3.3.35 Spot Continuation Execution Re-arm Research V6 R1

## Status

Research/shadow only.  This work does **not** change canonical READY creation,
room/risk/chase/SMC thresholds, executor behavior, Telegram production state,
or lifecycle state.

Baseline repository:

```text
main = 86463b56fe7524edd174a0a28a82079cf8c4bf60
branch = research/v3335-continuation-rearm-v6
```

## Question

V5 showed that the original TUT trigger around `0.02879` did not have a
confirmed swing-only stop inside the unchanged Spot risk cap.  V6 does not
force that entry.  It asks whether **later fresh continuation generations**
formed with execution geometry that would have satisfied the existing
contracts.

The replay is point-in-time and closed-candle only:

```text
baseline trigger rejected
        ↓
fresh higher low / base
        ↓
fresh closed BOS-style breakout
        ↓
EMA13 5M hold + EMA13 15M acceptance
        ↓
volume acceleration + local chase check
        ↓
trigger-time support hierarchy
        ↓
unchanged risk cap
        ↓
canonical S/R room recomputation
        ↓
recency-aware SMC direction/confluence
        ↓
STRATEGY_READY_EXECUTABLE_SHADOW
```

`STRATEGY_READY_EXECUTABLE_SHADOW` is deliberately separate from exact live
book executability.  Historical bid/ask spread and exchange-status state are
not reconstructed, therefore:

```text
FULL_LIVE_BOOK_EXECUTABILITY_EXACT=NO
```

## Support hierarchy

The selected stop is **not** the nearest/tightest stop by default.  V6 prefers
stronger accepted provenance that remains within the unchanged mode risk cap:

```text
1. ACCEPTED_ROLE_REVERSAL_SUPPORT
2. ACCEPTED_RETEST_SUPPORT
3. CONFIRMED_HIGHER_LOW_15M
4. CONFIRMED_HIGHER_LOW_5M
5. EMA13_15M_ACCEPTED_SUPPORT
6. EMA21_15M_ACCEPTED_SUPPORT
7. CONFIRMED_SWING_LOW_15M
8. CONFIRMED_SWING_LOW_5M
```

EMA support is accepted only when the EMA is rising and multiple closed 15M
candles hold above it.  EMA proximity alone is not a stop contract.

Each candidate carries provenance, timeframe, observed/confirmed timestamps,
ATR buffer, invalidation, risk percentage, maturity/acceptance state, and a
no-lookahead marker.

## Generation identity

Each macro episode receives:

```text
rearm_lineage_id
rearm_generation_id
plan_snapshot_id
```

A generation requires a fresh higher breakout level and respects the existing
re-arm cooldown.  V6 can research more generations than the production cap so
we can measure late continuation depth, but each row explicitly records:

```text
within_production_generation_cap = true/false
```

No production configuration is modified.

## Outcome measurement

For each strategy-ready generation:

- ordered TP1/stop replay uses the existing V3 ordered replay contract;
- dynamic TP1..TP10 research ladder is attached;
- a bounded 5M target-depth replay reports highest TP hit, MFE, MAE, and
  same-candle target/stop ambiguity;
- TP1 ordered replay remains the authoritative first-order outcome metric.

R1 hardens the target-depth helper so it operates directly on the already
bounded historical 5M frame and never constructs an out-of-range pandas
sentinel timestamp.

## Safety invariants

The report must preserve:

```text
READ_ONLY=TRUE
RISK_CAP_POLICY=UNCHANGED
ROOM_THRESHOLD_POLICY=UNCHANGED
SMC_THRESHOLD_POLICY=UNCHANGED
CHASE_THRESHOLD_POLICY=UNCHANGED
FULL_LIVE_BOOK_EXECUTABILITY_EXACT=NO

core_strategy_changed=false
core_thresholds_changed=false
risk_caps_changed=false
room_threshold_changed=false
smc_threshold_changed=false
chase_threshold_changed=false
ready_creation_changed=false
executor_changed=false
production_telegram_state_touched=false
lifecycle_state_touched=false
main_shadow_restart_required=false
acceptance_clock_reset_required=false
```

## VPS validation

Use a separate Git checkout/worktree; do not replace the active runtime.

```bash
cd /home/bottrade-spot-sync

git fetch origin
git checkout research/v3335-continuation-rearm-v6
git pull --ff-only origin research/v3335-continuation-rearm-v6

EXPECTED_SHA="$(git rev-parse HEAD)"
echo "GIT_RESEARCH_SHA=$EXPECTED_SHA"

PY="/home/coin_screener_v3_3_35_package/.venv/bin/python"

"$PY" -m compileall -q \
  scripts/spot_continuation_rearm_research_v6.py \
  scripts/spot_continuation_rearm_research_v6_r1.py \
  tests/test_spot_continuation_rearm_research_v6_r1.py

echo "V6_R1_COMPILE=PASS"

"$PY" -W error::DeprecationWarning -m pytest -q \
  tests/test_spot_continuation_rearm_research_v6_r1.py

"$PY" -W error::DeprecationWarning -m pytest -q
```

Expected full-suite baseline before this research branch was `438 passed`; the
new V6 R1 targeted tests add five tests, so a clean branch is expected to be at
least `443 passed` if no other tests have changed.

## Run the research audit

Reuse the persisted V5 R1 report.  Do not recompute V1→V5.

```bash
TARGET="/home/coin_screener_v3_3_35_package"
PY="$TARGET/.venv/bin/python"
OUT="$TARGET/research/continuation_rearm_v6"
mkdir -p "$OUT"

V5_REPORT="$(ls -1t "$TARGET"/research/continuation_rearm_v5/report_*.json | head -1)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

MALLOC_ARENA_MAX=2 \
OPENBLAS_NUM_THREADS=1 \
OMP_NUM_THREADS=1 \
MKL_NUM_THREADS=1 \
/usr/bin/time -v \
"$PY" /home/bottrade-spot-sync/scripts/spot_continuation_rearm_research_v6_r1.py \
  --target "$TARGET" \
  --v5-report "$V5_REPORT" \
  --replay-horizon-hours 96 \
  --max-generations 12 \
  --extension-cap-pct 600 \
  --json-out "$OUT/report_${STAMP}.json" \
  2>&1 | tee "$OUT/run_${STAMP}.log"
```

For a TUT-only positive-control pass first:

```bash
"$PY" /home/bottrade-spot-sync/scripts/spot_continuation_rearm_research_v6_r1.py \
  --target "$TARGET" \
  --symbols TUTUSDT \
  --v5-report "$V5_REPORT" \
  --replay-horizon-hours 96 \
  --max-generations 12 \
  --extension-cap-pct 600 \
  --json-out "$OUT/tut_${STAMP}.json"
```

## Decision rule

A production/core patch is **not** justified by TUT alone.

Promotion to a later narrow core patch requires cohort evidence showing that
multiple fresh generations satisfy the unchanged strategy contracts and that
ordered TP1 outcomes are materially favorable without increasing STOP_FIRST,
late-chase, stale-trigger, or no-room failures.

If all accepted supports remain outside the unchanged risk cap, the correct
verdict is still `CORRECTLY_REJECTED` despite a later large pump.
