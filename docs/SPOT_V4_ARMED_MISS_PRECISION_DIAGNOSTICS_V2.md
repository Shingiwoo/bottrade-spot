# SPOT V4 ARMED-Miss Precision Diagnostics V2

## Purpose

The completed ARMED-before-4 replay produced:

```text
INPUT_ARMED_MISS_SYMBOL_COUNT=42
V4_RECOVERED_SYMBOL_COUNT=21
V4_NO_RECOVERY_SYMBOL_COUNT=21
V4_RESOLVED_TP1_STOP_COUNT=21
V4_TP1_FIRST_COUNT=11
V4_STOP_FIRST_COUNT=10
V4_CANONICAL_TP1_RATE_PCT=52.381
HISTORICAL_COMPARISON_VERDICT=RECALL_IMPROVED_BUT_PRECISION_REJECTS_PROMOTION
SEMANTIC_MISMATCH_GENERATION_COUNT=0
FRAME_ERROR_COUNT=0
PRODUCTION_GATE_CHANGE=NO
```

V1 diagnostics showed that simple delay, generation number, EMA13 hold depth and
open/explicit room did not provide an interpretable >=60% precision rule. The
largest groups remained near the unfiltered 52.381% result.

V2 therefore does **not** relax more gates. It first records richer ex-ante
features for the same fixed earliest-candidate cohort:

- local chase and chase headroom;
- volume acceleration relative to the existing trigger minimum;
- selected execution-support source/timeframe;
- risk percentage, risk-cap headroom and risk/cap fraction;
- canonical research TP1 RR;
- room headroom without fabricating numeric resistance when room is open;
- SMC structure and execution-readiness scores;
- EMA13 acceptance evidence already present at candidate time.

All features are point-in-time. The source candidate remains the earliest
qualified generation selected without future outcome information.

## Files

```text
scripts/spot_v4_armed_miss_generation_rearm_replay_v1_r2.py
scripts/spot_v4_armed_miss_replay_diagnostics_v2.py
tests/test_spot_v4_armed_miss_generation_rearm_replay_v1_r2.py
tests/test_spot_v4_armed_miss_replay_diagnostics_v2.py
```

## Safety

```text
EXECUTION_EFFECT=NONE
CANONICAL_READY_CHANGE=NO
RISK_POLICY_CHANGE=NO
ROOM_MINIMUM_CHANGE=NO
SMC_POLICY_CHANGE=NO
ANTI_CHASE_CHANGE=NO
TELEGRAM_CHANGE=NO
PAPER_EXECUTOR_CHANGE=NO
PRODUCTION_GATE_CHANGE=NO
```

The predeclared V2 rule sweep is same-cohort exploratory analysis. Even if one
rule reports >=60% TP1 with an interpretable sample, it is not independent or
forward promotion evidence. A candidate precision rule must first be frozen and
then tested forward before any canonical integration.

## Run

Use the existing storage policy only:

```bash
TARGET="/home/coin_screener_v3_3_35_package"
GIT="/home/bottrade-spot-sync"
PY="$TARGET/.venv/bin/python"
COHORT="/mnt/spot/ext/replay/spot_v4_false_negative_cohort_v1.json"
REPORT="/mnt/spot/ext/replay/spot_v4_armed_miss_generation_rearm_replay_v1_r2.json"
DIAG="/mnt/spot/ext/replay/spot_v4_armed_miss_replay_diagnostics_v2.json"

"$PY" "$GIT/scripts/spot_v4_armed_miss_generation_rearm_replay_v1_r2.py" \
  --target "$TARGET" \
  --cohort-report "$COHORT" \
  --json-out "$REPORT" \
  --replay-horizon-hours 72 \
  --acceptance-window-minutes 180 \
  --generation-comparison-cap 12

"$PY" "$GIT/scripts/spot_v4_armed_miss_replay_diagnostics_v2.py" \
  --report "$REPORT" \
  --json-out "$DIAG"
```

Expected invariants from the enriched replay are that the fixed-candidate
baseline remains 21 recovered, 11 TP1_FIRST and 10 STOP_FIRST. If those values
change, treat the enrichment as a semantic regression rather than as a precision
improvement.
