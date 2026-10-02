# Spot V4 — P3 Expected Move / Realistic Capture Alignment V1

Status: **SOURCE READY / RESEARCH ONLY / NO PRODUCTION PROMOTION**
Date: **2026-10-02**
Roadmap: `docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md`
Lane semantics: `docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md`
SOP basis: `SOP-ANALISIS-CRYPTO-v2.1.md`

## 1. Business question

P3 answers:

```text
Given the causal Strategy/Profile and proposed entry,
how much remaining move is calibrated,
how much of that move is represented by the active target path,
and how much was actually available at the declared lane horizon?
```

This explicitly separates:

```text
MAGNITUDE / EXPECTED MOVE
!=
ACTIVE TARGET PATH
!=
REALIZED AVAILABLE MOVE
!=
ACTUAL EXECUTION CAPTURE
```

P3 V1 does not claim actual account capture because no account-fill/exit evidence is
used here.

## 2. Exact evidence chain

```text
A2 exact multi-horizon outcome
        +
A3.2 support-aware Expected Move
        +
R3 exact Strategy owner
        +
R4 exact 1m first-edge outcome
        +
R4.1 frozen target/profile evidence
        ↓
A4 V2 exact integration
        ↓
P3 Expected Move / Capture Alignment V1
```

Lane endpoints:

```text
FAST   -> 6h evidence endpoint for calibration
MEDIUM -> 48h evidence endpoint
SWING  -> 7d evidence endpoint
```

Lane business objectives remain:

```text
FAST   ~ +4% to +10%
MEDIUM ~ +20% to +40%
SWING  ~ +50% to +100%+
```

The objectives are calibration semantics, not guarantees.

## 3. What P3 V1 measures

Per immutable signal:

```text
expected Base / Primary / Stretch
lane objective floor / ceiling
first defined target return
maximum defined target return
target tier relative to calibrated Expected Move
exact A2 MFE/MAE at lane horizon
Base / Primary / Stretch hit
lane-floor hit
R4/R4.1 first-edge outcome
target-depth capture proxy
```

Target levels beyond calibrated Stretch are explicitly labelled:

```text
BEYOND_CALIBRATED_STRETCH
```

They remain valid ladder milestones but must not be presented as calibrated
realistic capture merely because the price levels exist.

## 4. Current exact VPS result

Dry run against the current A4/R4.1 cohort:

```text
source A4 rows     = 25
integrated         = 25
integrity failures = 0

mature lane horizons = 23
lane-floor hits       = 3 / 23 = 13.04%

all target ladders covering lane floor = 25 / 25
```

This is the central P3 finding:

> The current problem is not lack of target ladder depth. The system already
> defines targets far enough. The weak point is whether the move is causally
> realistic from the proposed entry and whether the selected setup reaches the
> lane objective.

## 5. Cell findings

### FAST_PULLBACK

```text
rows                 = 19
mature 6h            = 18
exact-case mature    = 17

A3.2 Primary expected = 4.00%
median target max     = 12.6894%
median 6h MFE         = 0.9682%
median 6h MAE         = -1.9937%

lane floor +4% hit:
2 / 18 = 11.11%

exact Base hit:
2 / 17 = 11.76%

exact Primary hit:
2 / 17 = 11.76%

exact Stretch +5.6617% hit:
1 / 17 = 5.88%
```

Diagnostic:

```text
TARGET_DEPTH_SHORTAGE = NO
CURRENT_EXACT_CAPTURE_WEAK = YES
EXPECTED_MOVE_CALIBRATION_OR_SELECTION_REPAIR_CANDIDATE = YES
PRODUCTION_CHANGE = NO
```

The current 17-row exact mature cohort is below the preregistered 30-row P3
review gate. It is therefore diagnostic evidence, not a tuned replacement rule.

### FAST_BREAKOUT

```text
rows = 3
mature = 3
exact calibrated case contract = 0
lane-floor hit = 1 / 3
```

Verdict: expected-move contract remains unsupported; lane proxy cannot be
promoted as exact Strategy/Profile capture evidence.

### MEDIUM_PULLBACK

```text
rows = 2
mature 48h = 2

Base     = 4.8465%
Primary  = 9.7712%
Stretch  = 21.6826%

MEDIUM lane floor = 20%

lane-floor hit = 0 / 2
Primary hit    = 1 / 2
Stretch hit    = 0 / 2
median 48h MFE = 7.4764%
```

Only the Stretch case reaches the MEDIUM business objective. Therefore the
current Primary expected move is not semantically sufficient to justify a
MEDIUM +20–40% capture claim.

Verdict:

```text
LANE_OBJECTIVE_REQUIRES_STRETCH_ONLY
WAIT_SAMPLE
NO MEDIUM EXPECTED-MOVE PROMOTION
```

### MEDIUM_BREAKOUT

One row exists but the 48h endpoint is not mature and the row uses lane-proxy
fallback rather than an exact case contract. It remains unsupported.

## 6. Research overlap band

For exact-case rows P3 computes the intersection of:

```text
lane objective
∩ defined target path
∩ calibrated Base-to-Stretch range
```

This is called:

```text
research_overlap_band_pct
```

It is research evidence only. It is not a new TP or READY gate.

This prevents:

```text
large target ladder
→ incorrectly interpreted as
large realistic capture
```

## 7. Review gate

Preregistered before any P3 threshold tuning:

```text
minimum exact mature rows per Strategy/Profile cell = 30

same-cohort threshold tuning = forbidden
production promotion = forbidden during this P3 V1 tranche
```

At the review gate the allowed result is:

```text
PROMOTE_CANDIDATE
REPAIR_EXPECTED_MOVE
REPAIR_ENTRY_OR_SELECTION
REPAIR_TARGET_GEOMETRY
KEEP_COLLECTING_UNTIL_DECLARED_GATE
RETIRE_OR_CONSOLIDATE
```

Target geometry should be repaired only if target-path alignment is actually the
failure. Current evidence instead points first to Expected Move / selection
quality, especially FAST_PULLBACK.

## 8. Implementation

```text
screener_v33/spot_v4/p3_expected_move_capture_alignment_v1.py
scripts/spot_v4_p3_expected_move_capture_alignment_v1.py
tests/test_spot_v4_p3_expected_move_capture_alignment_v1.py
```

Validation:

```text
focused tests = 6 / 6 PASS
py_compile = PASS
live VPS dry run = PASS_P3_CAPTURE_ALIGNMENT
integrity failures = 0
```

## 9. Safety boundary

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false

Lane mutation = false
Strategy mutation = false
Profile mutation = false
Expected Move mode change = false
Target mutation = false
Exit mutation = false
READY mutation = false
PAPER mutation = false
Telegram mutation = false
BE mutation = false
LIVE order change = false

future outcome used for decision = false
outcome feedback to selection = false

new scheduler = false
new market request = false
```

## 10. P3 checkpoint

```text
P3.1 A2 shared foundation              = INTEGRATED
P3.2 A3.2 supported-cell integration   = INTEGRATED
P3.3 R4.1 target-depth/profile analysis = INTEGRATED
P3.4 Lane Capture Objectives V2        = ALIGNED

P3 engineering layer = READY
P3 evidence gate      = COLLECTING / NO PROMOTION
```


## 11. Exact-SHA runtime closeout

```text
FINAL_STATUS = PASS_P3_CAPTURE_ALIGNMENT_EXACT_SHA_CUTOVER
DEPLOY_SHA   = 91bcb914d12a1d6915c722c98040de46c4dd42f2
DEPLOYED_AT  = 2026-10-02T06:33:47Z

source parity   = 2 / 2 PASS
focused tests   = 6 / 6 PASS
runtime compile = PASS
service restart = NO
scheduler change = NO
new market request = NO
```

Canonical runtime artifact:

```text
evaluated_at = 2026-10-02T06:33:47.585103Z

integrated rows = 25
integrity failures = 0
mature lane horizons = 23
lane-floor hits = 3 / 23 = 13.04%
target paths covering lane floor = 25 / 25

FAST_PULLBACK exact mature = 17
Primary +4% hit = 2 / 17 = 11.76%
Stretch +5.6617% hit = 1 / 17 = 5.88%
median 6h MFE = +0.9682%

MEDIUM_PULLBACK exact mature = 2
Primary = +9.7712%
Stretch = +21.6826%
lane floor = +20%
lane-floor hit = 0 / 2
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_P3_CAPTURE_ALIGNMENT_V1-91bcb914-20261002T063347Z/deploy.receipt.json
```

## 12. Final P3 state

```text
P3 engineering integration = COMPLETE
P3 production promotion    = NOT AUTHORIZED
P3 review gate             = 30 exact mature rows per cell

current diagnostic:
TARGET_DEPTH_SHORTAGE = NO
FAST_PULLBACK_EXPECTED_MOVE_OR_SELECTION_REPAIR = CANDIDATE
MEDIUM_EXPECTED_MOVE_LANE_ALIGNMENT = INSUFFICIENT / STRETCH_ONLY
```

P4 must consume this result rather than treating the existing target ladder as
proof of realistic capture.
