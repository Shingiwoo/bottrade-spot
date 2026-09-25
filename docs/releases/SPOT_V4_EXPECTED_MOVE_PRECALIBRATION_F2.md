# SPOT V4 — F2 A3.1 Expected Move PRECALIBRATION V1

Date: 2026-09-25

Status: **DEPLOYED_RESEARCH_ONLY / PRECALIBRATION / RUNTIME_PARITY_PASS**

Parent contracts:

```text
A1 = SPOT_V4_ANALYTICAL_HORIZON_CONTRACT
F1 = SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1
A2 = evaluation evidence only, never prediction input
```

## Purpose

F2 converts one frozen F1 causal feature snapshot into an Expected Move research
hypothesis without reading future outcomes or current market data.

Required output:

```text
minimum_edge
base_case
primary_case
stretch_case
expected_window
magnitude_candidates
structural_target_evidence
continuation_capacity
evidence_quality
```

## Separation

```text
F1 frozen feature snapshot
        ↓
F2 PRECALIBRATION prediction
        ↓
freeze prediction dataset
        ↓
A2 outcome join for descriptive evaluation only
```

A2 cannot change a prediction generated for the same signal.

## Expected window

F2 inherits capture-window semantics from A1 only:

```text
FAST   = 0-6H
MEDIUM = ~1-2D
SWING  = <=7D
```

The lane does not set the magnitude values.

## Case construction

Base/primary/stretch are row-local, causal hypotheses.

Candidate capacity sources:

```text
positive room to 24h high
positive room to 7d high
positive room to 30d high
15M recent 20-bar range
1H recent 20-bar range
4H recent 20-bar range
```

Then:

```text
base    = max(4%, Q25(row-local capacity evidence))
primary = max(base, Q50(row-local capacity evidence))
stretch = max(primary, Q75(row-local capacity evidence))
```

D1 20-bar range is retained only as extreme historical context and is excluded
from the case quantiles because old large moves can dominate current capacity.

This is deliberately not historical calibration.

## Minimum edge

```text
minimum_edge_pct = 4%
```

is the A1 analytical floor only. F2 does not recompute `max(4%, 2R)` because
F2 consumes F1 only and F1 does not carry the canonical invalidation/risk
geometry required to calculate 2R. F2 does not mutate canonical TP1.

## Continuation capacity

A separate uncalibrated mechanical state uses only causal F1 evidence:

- EMA13 acceptance 15M;
- price vs EMA13/21 on 1H and 4H;
- 1H/4H structure inputs;
- RS vs BTC 1H/4H;
- 1H velocity;
- rVol > 1 input.

Output:

```text
STRONG | POSITIVE | MIXED | WEAK
calibrated = false
```

This is research evidence, not a qualification gate.

## Magnitude candidates

Case values are mapped to the existing SOP V2 magnitude vocabulary:

```text
NORMAL      5-15%
STRONG     15-30%
MAJOR      30-50%
EXTREME    50-100%
PARABOLIC 100-300%
HYPER     300-1000%
LSK_CLASS >1000%
```

F2 emits candidates only; it does not set the final magnitude bucket.

## Causality / authority

```text
future_data_read = false
outcome_source_read = false
paper_lifecycle_read = false
current_market_read = false
decision_authority = NONE

READY/PAPER/Telegram/BE/live mutation = NO
automatic promotion = NO
```

Evidence quality is capped at MEDIUM until H7 temporal calibration.

## Initial frozen-F1 verification

Targeted dependency-free tests:

```text
6 / 6 PASS
python compile PASS
```

Full F1 input:

```text
source rows = 153
output rows = 153
errors = 0
FAST = 138
MEDIUM = 11
SWING = 4
source F1 SHA256 =
cd7ea3aa876faa919fad70c14c798813787969ea3348edb94ec18e27c72e1b44
```

Observed PRECALIBRATION case distribution:

```text
median base    ≈ 7.07%
median primary ≈ 12.61%
median stretch ≈ 17.91%
```

These are hypotheses from causal structure/range evidence, not calibrated
probability targets.

## Post-freeze A2 evaluation boundary

After F2 predictions were frozen, the existing A2 dataset was joined by exact
signal_id for descriptive evaluation only.

Current A2 is still immature:

```text
F2 rows = 153
A2 overlap = 136

FAST overlap = 123
FAST 6h mature-complete = 95
base hit = 8
primary hit = 4
stretch hit = 1

MEDIUM 48h mature-complete = 0
SWING 7d mature-complete = 0
```

This result is evidence that F2 is **not calibrated**. It must not be used to
retune the same cohort. H7 temporal train/validation/holdout remains mandatory
before A3.2.

## Next boundary

F2 may be deployed as research-only output. It must not enter canonical READY,
targets, exit, Telegram, BE, or live execution before A3.2/H7 validation and a
separate promotion review.


## Post-deploy closeout — 2026-09-25

Exact merged/deployed Git SHA:

```text
d22c92b1265c0e02a7e14a1a697054e8f69d2341
```

Runtime files:

```text
/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/expected_move_research_v1.py
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_expected_move_research_v1.py
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_expected_move_precalibration_evaluation_v1.py
```

Frozen runtime artifacts:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_expected_move_research_v1/frozen/precalibration_v1_20260925/expected_move.jsonl
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_expected_move_research_v1/frozen/precalibration_v1_20260925/summary.json
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_expected_move_research_v1/frozen/precalibration_v1_20260925/precalibration_evaluation.json
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_expected_move_research_v1/frozen/precalibration_v1_20260925/receipt.txt
```

Runtime acceptance:

```text
source F1 rows = 153
F2 output rows = 153
errors = 0
runtime hash parity = PASS
runtime acceptance = PASS

F1 input SHA256 =
cd7ea3aa876faa919fad70c14c798813787969ea3348edb94ec18e27c72e1b44

F2 prediction dataset SHA256 =
d12c88f5136b0c6acf006be66a18213c3d81f26615f65353da157cb02d08970d
```

Post-freeze A2 evaluation source file SHA256:

```text
1098afcdd78446bc63042153735b1aabcd7c8828987b7a9623db747c72421b98
```

A2's own manifest uses its canonical JSON-object digest, so that value is not
the same as the raw `dataset.jsonl` file-byte SHA256 above. F2 records the
raw file SHA actually consumed by the evaluator.

Safety remained unchanged:

```text
FUTURE_DATA_READ=NO
OUTCOME_SOURCE_READ_FOR_PREDICTION=NO
OUTCOME_READ_AFTER_PREDICTION_FREEZE=YES
CALIBRATION_CHANGE_ALLOWED=NO
DECISION_AUTHORITY=NONE
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
SERVICE_RESTART=NO
NEW_TIMER=NO
```

F2 PRECALIBRATION is now frozen as a research baseline. Its low same-cohort
FAST case-hit rates are not a reason to retune this cohort. F3 remains the next
planned phase, while calibrated Expected Move remains deferred to H7/A3.2.
