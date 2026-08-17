# SPOT V4 READY Direction Quality Forensic V1

## Status

```text
STATUS                  = ACTIVE SHADOW / RESEARCH
MODEL                   = SPOT_V4_READY_DIRECTION_QUALITY_FORENSIC_V1
EXECUTION_EFFECT        = NONE
STRATEGY_CHANGE         = NO
COHORT_RESET            = NO
LIVE_ORDER_CHANGE       = NO
PRODUCTION_GATE_CHANGE  = NO
```

The active strategy remains `4.0.0-rc1-paper` on runtime patch `4.0.0-rc1.1-paper`.

## Why this forensic exists

The generation-anchored full-plan recompute R2 proved that complete geometry repair is not a sufficient quality discriminator. SNDK can be repaired to `TP1_FIRST`, while PLUME can pass the same full-plan requirements and still remain `STOP_FIRST`.

Therefore the next research question is no longer whether a stop or target can be repaired. The question is whether point-in-time evidence that already existed before READY can distinguish structurally credible continuation from weak/wrong-direction READY.

## Frozen primary cohort

The primary discovery cohort is intentionally frozen to the latest reconciled RC1 forensic evidence:

```text
10 KEEP_RC1_WINNER_PATH
4  DIRECTION_FAILURE_CANDIDATE
```

Winner signal IDs:

```text
V4R1-bba752108fd334ef29
V4R1-37346a082d360ee9ba
V4R1-6f3d2061e58de9cf99
V4R1-1f3af301c7e67ea19f
V4R1-f6a27afab64208f244
V4R1-81a92f983c015f61c9
V4R1-36d150d8d21d28330f
V4R1-c4601c91f4a87d8af2
V4R1-64e5fdca0afca5021b
V4R1-9557c4d3e6c48e1228
```

Direction-failure signal IDs:

```text
V4R1-8fe18d102229c50384
V4R1-0f19d982f1a3e9ee12
V4R1-7d260158e3a8bb6f0a
V4R1-aaf94e90221e4a0f61
```

By default, cohort drift fails closed. `--allow-cohort-drift` exists only for explicit exploratory work and must not be used for the primary comparison.

## Data boundary

Feature extraction may use only information that existed no later than each signal's frozen READY timestamp:

```text
immutable READY snapshot
V4 stage events observed <= READY
closed Binance candles <= READY
```

The future-known outcome class is attached only after point-in-time features have been computed.

The audit explicitly does not reconstruct historical order-book, executed-flow, CVD, or microstructure evidence when exact historical data does not exist.

## Feature families

V1 intentionally uses simple, interpretable feature families instead of a learned score.

### Closed-candle direction quality

For `5m`, `15m`, `1h`, and `4h` the audit records:

```text
bullish candle state
body/range ratio
close location inside candle
EMA13 level and slope
consecutive closes above EMA13
EMA13 distance
ATR14 and ATR percentage
candle displacement / ATR
3-bar return
recovery from recent low / ATR
pullback span / ATR
move from bounded lookback low
last-3 vs previous-6 volume ratio
bullish-volume reacceleration
opposing-volume contraction
HTF bullish trend state
```

The initial categorical flags are transparent observations such as:

```text
READY_CANDLE_NOT_BULLISH
READY_CLOSE_NOT_UPPER_HALF
CLOSE_NOT_ABOVE_EMA13
EMA13_NOT_RISING
EMA13_HOLD_LT4
THREE_BAR_MOMENTUM_NON_POSITIVE
OPPOSING_VOLUME_NOT_CONTRACTING
BULL_VOLUME_NOT_REACCELERATING
HTF_1H_NOT_BULLISH
HTF_4H_NOT_BULLISH
```

These flags are research annotations, not production blockers.

### Blocker-transition quality

The audit also inspects same-generation stage history before READY and records whether a prior blocker disappeared in the same generation.

Important annotations include:

```text
SAME_GENERATION_BLOCKER_CLEARED
BLOCKER_CLEARED_WITHOUT_NEW_STRUCTURAL_EVIDENCE
ANCHOR_STATE_BLOCKED
ANCHOR_HAS_BLOCKERS
```

This is especially relevant to GENIUS-like cases where a generation was previously blocked before eventually becoming READY.

## Candidate-rule audit

V1 does not fit a numerical model. It evaluates only transparent single flags and pairwise conjunctions that occur in at least two direction failures.

Every candidate rule reports:

```text
direction_failure_rejected
winner_false_rejected
zero_winner_false_reject
```

The discovery preference is preservation-first:

```text
winner_false_rejected = 0
```

Research verdicts are descriptive only:

```text
PROMISING_PRE_READY_DIRECTION_DISCRIMINATOR
PARTIAL_PRE_READY_DIRECTION_DISCRIMINATOR
NO_CLEAN_PRE_READY_DIRECTION_DISCRIMINATOR_IN_V1
```

No verdict automatically changes canonical READY.

## Interpretation boundary

A clean historical rule is not enough for promotion. If a candidate rejects direction failures while preserving all 10 historical winners, it must next be tested against:

```text
REPAIR_LATE_OR_TIGHT_EXECUTION
UNRESOLVED_DIRECTION_OR_EXECUTION
new forward RC1/RC2 research observations
```

This prevents a wrong-direction filter from accidentally rejecting SNDK-like setups whose thesis was directionally valid but whose execution geometry was poor.

## CLI

```bash
RUNTIME=/home/coin_screener_v4_0_0_rc1_1
GIT=/home/bottrade-spot-sync
PY="$RUNTIME/.venv/bin/python"

"$PY" "$GIT/scripts/ready_direction_quality_forensic_v1.py" \
  --git-root "$GIT" \
  --runtime-root "$RUNTIME" \
  --v1-report /mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json \
  --output /mnt/spot/ext/replay/spot_v4_ready_direction_quality_forensic_v1.json
```

Expected safety lines include:

```text
PRIMARY_COHORT_EXACT_MATCH=TRUE
WINNER_COUNT=10
DIRECTION_FAILURE_COUNT=4
FRAME_OR_SYMBOL_ERROR_COUNT=0
STRATEGY_CHANGE=NO
COHORT_RESET=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_GATE_CHANGE=NO
```

## Promotion boundary

This branch is forensic only. It does not prepare RC2 PAPER cutover.

A later successor-policy candidate must preserve existing winners, demonstrate pre-READY rejection evidence without hindsight, survive secondary repair/unresolved controls, and then pass forward shadow validation before any paper strategy change is considered.
