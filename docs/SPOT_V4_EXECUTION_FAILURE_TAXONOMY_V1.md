# SPOT V4 Execution Failure Taxonomy V1

## Status

```text
STATUS                  = ACTIVE SHADOW / RESEARCH
MODEL                   = SPOT_V4_EXECUTION_FAILURE_TAXONOMY_V1
EXECUTION_EFFECT        = NONE
STRATEGY_CHANGE         = NO
COHORT_RESET            = NO
LIVE_ORDER_CHANGE       = NO
PRODUCTION_GATE_CHANGE  = NO
```

The active strategy remains `4.0.0-rc1-paper` on runtime patch `4.0.0-rc1.1-paper`.

## Why this step exists

`SPOT_V4_READY_DIRECTION_QUALITY_FORENSIC_V1` was operationally clean but strategically non-discriminative on its original 10 winner / 4 direction-failure discovery cohort:

```text
FEATURE_FLAG_COUNT=23
CANDIDATE_RULE_COUNT=15
ZERO_WINNER_FALSE_REJECT_RULE_COUNT=5
BEST_CLEAN_DIRECTION_FAILURE_REJECT_COUNT=1
RESEARCH_VERDICT=NO_CLEAN_PRE_READY_DIRECTION_DISCRIMINATOR_IN_V1
```

A later bounded refresh matured THETA into a fifth confirmed direction-failure control while SYN, MITO and SNDKB completed their 48-hour windows as `PARTIAL_POST_STOP_RECOVERY` rather than pure direction failures.

The next research step therefore has two narrow goals:

1. evaluate THETA as a true holdout against the already-frozen Direction Quality V1 rules without refitting them; and
2. describe the execution-failure cohort that is most relevant to improving canonical TP1 precision.

## THETA holdout contract

THETA is:

```text
SIGNAL_ID=V4R1-2490a093e075dd2713
CLASS=DIRECTION_FAILURE_CANDIDATE
POST_STOP_WINDOW_COMPLETE=TRUE
ORIGINAL_TP1_HIT_AFTER_STOP=FALSE
```

The holdout audit loads the already-generated Direction Quality V1 report and fails closed unless the validated discovery contract is unchanged:

```text
WINNER_COUNT=10
DIRECTION_FAILURE_COUNT=4
FEATURE_FLAG_COUNT=23
CANDIDATE_RULE_COUNT=15
ZERO_WINNER_FALSE_REJECT_RULE_COUNT=5
BEST_CLEAN_DIRECTION_FAILURE_REJECT_COUNT=1
RESEARCH_VERDICT=NO_CLEAN_PRE_READY_DIRECTION_DISCRIMINATOR_IN_V1
```

It additionally freezes the exact five clean rules observed in the validated report. THETA is never inserted into rule discovery. Its READY-time features are computed with the same Direction Quality V1 extractor and only then evaluated against those frozen rules.

Possible holdout verdicts are:

```text
THETA_HOLDOUT_CAUGHT_BY_FROZEN_CLEAN_RULE
THETA_HOLDOUT_NOT_CAUGHT_BY_FROZEN_CLEAN_RULES
```

Neither verdict changes canonical READY.

## Execution taxonomy cohort

The taxonomy uses exactly:

```text
6 original REPAIR_LATE_OR_TIGHT_EXECUTION rows
3 mature PARTIAL_POST_STOP_RECOVERY rows
```

The mature partial rows are frozen by signal ID:

```text
SYN    V4R1-6fc2c78b11eb54ba50
MITO   V4R1-b5eb8620b78ffb2a47
SNDKB  V4R1-91ba87367a18c6f43e
```

The script intentionally does not use symbol-level counts because the bounded refresh can include more than one frozen signal for a selected symbol.

## What the taxonomy records

For each of the nine rows the audit records existing forensic evidence only:

```text
READY timestamp
STOP timestamp
structure-anchor timestamp and age
baseline entry / invalidation / TP1
baseline risk percentage
TP1 distance percentage
baseline TP1 R:R
pre-READY EMA13 hold-4 probes on 1m/3m/5m/15m
earliest diagnostic timing lead versus RC1 READY
entry improvement at that timing probe
post-stop MFE from RC1 entry
whether original TP1 was reached after stop
minutes from stop to original TP1 when reached
```

No historical order-book, trade-flow or microstructure data is invented.

## Taxonomy labels

The labels are descriptive, not causal:

```text
TARGET_RECOVERY_AFTER_STOP_WITH_EARLIER_TIMING_EVIDENCE
TARGET_RECOVERY_AFTER_STOP_WITH_EARLIER_HOLD_NO_PRICE_IMPROVEMENT
TARGET_RECOVERY_AFTER_STOP_WITHOUT_EARLIER_TIMING_EVIDENCE
PARTIAL_RECOVERY_WITH_EARLIER_TIMING_EVIDENCE
PARTIAL_RECOVERY_NO_CONFIRMED_TIMING_REPAIR
```

An earlier EMA13 hold is not permission to resurrect the rejected RC2 fast-entry policy. The prior fast-entry replays remain HOLD because timing evidence alone did not prove a better executable successor.

Likewise, baseline risk/TP/R:R values are recorded but `geometry_cause_proven=false`. The taxonomy does not infer a compressed stop merely because a trade stopped before later recovery. Generation-anchored geometry must remain separately proven by the R1/R2 contracts.

## Interpretation

This taxonomy is intended to answer questions such as:

```text
How many confirmed repair rows had materially earlier timing evidence?
How many earlier probes actually offered a better entry price?
How long after STOP did the original TP1 arrive?
Do partial-recovery rows resemble confirmed repairs or remain a separate mixed class?
```

It is not intended to answer:

```text
Which threshold should be loosened?
Should fast EMA become READY?
Should stops be widened globally?
Should partial recoveries be counted as winners?
```

## CLI

```bash
RUNTIME=/home/coin_screener_v4_0_0_rc1_1
GIT=/home/bottrade-spot-sync
PY="$RUNTIME/.venv/bin/python"

"$PY" "$GIT/scripts/spot_v4_execution_failure_taxonomy_v1.py" \
  --git-root "$GIT" \
  --runtime-root "$RUNTIME" \
  --direction-report /mnt/spot/ext/replay/spot_v4_ready_direction_quality_forensic_v1.json \
  --entry-report /mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json \
  --refresh-report /mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1_unresolved_refresh.json \
  --output /mnt/spot/ext/replay/spot_v4_execution_failure_taxonomy_v1.json
```

Expected safety/accounting lines include:

```text
READ_ONLY=TRUE
REPAIR_COHORT_COUNT=6
MATURE_PARTIAL_RECOVERY_COUNT=3
TAXONOMY_TOTAL=9
STRATEGY_CHANGE=NO
COHORT_RESET=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_GATE_CHANGE=NO
```

## Promotion boundary

This branch does not prepare RC2 PAPER cutover. A successor policy still requires a separately specified point-in-time rule, winner-preservation replay, repair/partial/direction-failure validation, forward shadow evidence, and a new reviewed paper version before any strategy change.


## Cross-sector interpretation update — 2026-09-18

This taxonomy remains valid as descriptive historical evidence, but future
research must interpret its failure labels through
`SPOT_V4_PROFILE_DISCOVERY_FAILURE_DECOMPOSITION_DIRECTION_V1.md`.

A failure row is not automatically a blocker. It must first be evaluated as one
of:

```text
ENTRY_GEOMETRY_DEFECT
ALT_PROFILE
MANAGEMENT_PROFILE
PROFILE_BLOCKER
UNRESOLVED
```

The taxonomy may use outcomes to mine hypotheses. Any profile/blocker promoted
to forward shadow or production must be reconstructed from point-in-time causal
features and must preserve positive controls. A profile-specific blocker must
not become global unless it is a true cross-profile integrity/safety
invariant.
