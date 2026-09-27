# Spot V4 A3.2 Support-Aware Expected Move Calibration V1

Date: 2026-09-26

Status: **PASS_A3_2_SUPPORT_AWARE_CALIBRATION_RESEARCH**

Runtime Expected Move remains:

```text
PRECALIBRATION
```

No canonical case contract is promoted by this phase.

## Purpose

A3.2 converts the H6/H7 evidence into calibrated Expected Move distributions
without leaking validation, holdout, OOS or Forward outcomes into the fit.

Frozen lane endpoints:

```text
FAST   = 6h
MEDIUM = 48h
SWING  = 7d
```

Fit source:

```text
DEVELOPMENT_2024 only
```

Evaluation-only sources:

```text
VALIDATION_2025
HOLDOUT_EARLY_2026
OOS_RECENT_2026
frozen Forward A2 snapshot
```

None of the evaluation splits is used to fit the calibration quantiles.

## Calibration cases

For a cell with sufficient temporal support:

```text
raw MFE P50 / P75 / P90
↓
base    = max(4%, P50)
primary = max(base, P75)
stretch = max(primary, P90)
```

The raw distribution is preserved even when the 4% analytical floor causes the
case values to collapse.

```text
calibrated distribution
!=
tradable case contract
```

A cell can have a statistically stable historical distribution while still
failing to support +4% as a median move within its lane horizon.

## Support policy

```text
STRONG
development >= 30
validation  >= 30
holdout     >= 10
OOS         >= 5

MODERATE
development >= 10
validation  >= 20
holdout     >= 5
OOS         >= 2

otherwise
INSUFFICIENT
```

## Final six-cell calibration matrix

### FAST / PULLBACK / PULLBACK_EXPANSION

Support:

```text
development = 78
validation  = 120
holdout     = 33
OOS         = 19
support     = STRONG
```

Development 6h MFE:

```text
P50 = 2.1528%
P75 = 3.3385%
P90 = 5.6617%
```

Floor +4% hit rate:

```text
development = 19.23%
validation  = 25.00%
holdout     = 21.21%
OOS         = 26.32%
```

Research case projection:

```text
base    = 4.0000%
primary = 4.0000%
stretch = 5.6617%
```

The base/primary collapse is not treated as success. The +4% floor is already
above the development P75.

Status:

```text
distribution = FORWARD_MONITORED_STRONG
case contract = CALIBRATED_DISTRIBUTION_BELOW_MINIMUM_EDGE_FLOOR
promotion     = FORBIDDEN
```

Forward exact-cell 6h evidence:

```text
mature rows = 158
MFE P50     = 3.0011%
```

### MEDIUM / PULLBACK / PULLBACK_EXPANSION

Support after H7 horizon purge:

```text
development = 14
validation  = 27
holdout     = 7
OOS         = 2
support     = MODERATE
```

Development 48h MFE:

```text
P50 = 4.8465%
P75 = 9.7712%
P90 = 21.6826%
```

Research cases:

```text
base    = 4.8465%
primary = 9.7712%
stretch = 21.6826%
```

Validation and holdout gates pass, but sample size is still too small for
promotion.

```text
distribution = HOLDOUT_VALIDATED_PROVISIONAL
case contract = PROVISIONAL_LOW_N_NO_PROMOTION
promotion     = FORBIDDEN
```

Current exact-cell Forward A2 has only one mature 48h row.

### FAST / BREAKOUT / FAST_EXPLOSIVE

Historical support is 4 / 8 / 2 / 1 and therefore insufficient.

The frozen Forward A2 snapshot has 27 mature exact-cell 6h rows with MFE P50
about 4.85%, but Forward data is monitoring evidence, not retroactive
development data.

Status remains PRECALIBRATION_INSUFFICIENT_SUPPORT.

### FAST / BREAKOUT / SWING_EXPANSION

Historical support 2 / 0 / 0 / 1.

Status: PRECALIBRATION_INSUFFICIENT_SUPPORT.

### MEDIUM / BREAKOUT / SWING_EXPANSION

Historical support 1 / 2 / 0 / 0.

Status: PRECALIBRATION_INSUFFICIENT_SUPPORT.

### SWING / MOMENTUM / SWING_EXPANSION

Historical support 1 / 0 / 0 / 0.

Status: PRECALIBRATION_INSUFFICIENT_SUPPORT.

No standalone SWING calibration is allowed.

## Forward exact-cell provenance

H7 froze 243 Forward A2 rows. Forward A2 itself has immutable signal,
opportunity, generation and plan identity plus lane, but strategy/profile are
not embedded in the A2 row.

A3.2 joins the frozen Forward rows against:

```text
spot_v4_canonical_bs_plan_ready_v1/ready_feed.json
```

using:

```text
(signal_id, opportunity_id, generation_id, plan_hash)
```

A research annotation is accepted only when:

```text
status = AVAILABLE_EXACT_IDENTITY
used_for_decision = false
annotation lane = Forward A2 lane
evidence_as_of <= ready_at
```

Result:

```text
Forward rows = 243
exact matches = 243
missing = 0
invalid = 0
```

The exact annotation snapshot is frozen so future changes to the live READY
feed cannot alter this run.

This does not promote strategy/profile authority.

## Forward-only cells

```text
MEDIUM / BREAKOUT / MAJOR_MOVER_CANDIDATE = 1
MEDIUM / MOMENTUM / SWING_EXPANSION       = 1
```

Both remain FORWARD_ONLY_UNCALIBRATED_NO_HISTORICAL_CELL.

## Overall result

```text
cells total                         = 6

FORWARD_MONITORED_STRONG            = 1
HOLDOUT_VALIDATED_PROVISIONAL       = 1
PRECALIBRATION_INSUFFICIENT_SUPPORT = 4

calibrated case contract ready      = 0
below minimum-edge floor            = 1
provisional low-N                   = 1
no calibrated case contract         = 4
```

A3.2 is complete as a support-aware calibration research layer, but there is
no evidence basis for automatic runtime promotion.

## Runtime boundary

The deployed F2 Expected Move baseline remains PRECALIBRATION.

A4 may consume the research matrix with explicit fallback semantics, but must
preserve:

```text
unsupported cell -> PRECALIBRATION / fallback
below-floor cell -> do not claim +4% as median expected move
provisional cell -> no promotion
```

## Artifacts

Runtime research directory:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_a3_2_expected_move_calibration_v1
```

Artifacts:

```text
cell_calibration.jsonl
forward_annotation_snapshot.jsonl
summary.json
manifest.json
A3_2_PHASE_A_CLOSEOUT_RECEIPT.txt
```

Provenance:

```text
SOURCE_GIT_SHA =
a76adb3d24063b2923cc62be854caed943051332

script SHA256 =
7597125017d1294140faa6c68da7da2114798c045cde4e3d3cf9de3118a492ba

calibration semantic SHA256 =
7bcc1f9e49815401940bb747b7e9b3f70ea330c7c40648eed83480e282a38bf9

cell calibration file SHA256 =
b46095aae60e88e695e3f4095f5ac065afd2b78c72a7d0d327498a31c28e4b80

forward annotation snapshot SHA256 =
fad100a2811ff036485c6a9f09685b846fd9671c0d2d6ea1101977b3afe3e478

summary SHA256 =
215d5787a0c221374ba061fcbcedeb911e6e8b34a954ffa4718675024de9d1aa

manifest SHA256 =
fc510065131c411ed666383e94e505adb9307b8b80d27f0e269fcc9d936bbe10

receipt SHA256 =
0be5b0ebf1a5055588611515170971b0f6969166b41e2a1514c8e990165cd75d
```

## Safety

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
AUTOMATIC_PROMOTION=false
RUNTIME_EXPECTED_MOVE_MODE_CHANGE=false
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
```

## Next phase

```text
A4 Strategy/Profile Integration
= READY_FOR_RESEARCH_INTEGRATION_WITH_FALLBACKS
```

A4 must not convert insufficient or provisional cells into canonical strategy,
profile, target or exit authority without a separate promotion gate.


---

## Phase-B 40 closeout — 2026-09-28

Phase-B A3.2 support-aware Expected Move calibration research is complete.

```text
status = PASS_A3_2_SUPPORT_AWARE_CALIBRATION_RESEARCH
phase = PHASE_B_TOTAL40
historical H6 rows = 2,140
H7 assignment rows = 2,140
historical cells = 9
Forward H7 rows = 288
Forward exact identity matches = 288
Forward missing = 0
Forward invalid = 0
runtime Expected Move = PRECALIBRATION
runtime Expected Move mode change = false
automatic promotion = false
```

### Phase-B temporal hardening

Phase-A computed an OOS gate but did not require it to classify a calibrated
historical distribution. Phase-B explicitly requires:

```text
validation PASS
AND holdout PASS
AND OOS PASS
```

before a STRONG or MODERATE cell can remain in the temporally validated
distribution classes.

This preserves Phase-A backward compatibility while preventing recent-OOS
failure from being ignored in Phase-B.

### Final Phase-B matrix summary

```text
cells total = 9

FORWARD_MONITORED_STRONG            = 1
HOLDOUT_VALIDATED_STRONG            = 1
HISTORICALLY_CALIBRATED_OOS_FAIL    = 1
PRECALIBRATION_INSUFFICIENT_SUPPORT = 6

CALIBRATED_CASE_CONTRACT_READY_RESEARCH       = 1
CALIBRATED_DISTRIBUTION_BELOW_MINIMUM_EDGE_FLOOR = 1
NO_CALIBRATED_CASE_CONTRACT                   = 7
```

The single research-ready cell is:

```text
MEDIUM / PULLBACK / PULLBACK_EXPANSION

support:
development = 105
validation  = 184
holdout     = 85
OOS         = 31
tier        = STRONG

validation gate = PASS
holdout gate    = PASS
OOS gate        = PASS

development 48h MFE:
P50 = 5.53822153%
P75 = 10.90814196%
P90 = 18.22983600%

research cases:
base    = 5.53822153%
primary = 10.90814196%
stretch = 18.22983600%
```

Forward exact-cell monitor currently has only eight mature 48h rows, so Forward
monitoring remains LOW_N. This does not permit automatic promotion.

### Phase-B blocked / fallback cells

FAST / BREAKOUT / FAST_EXPLOSIVE has STRONG historical sample support but fails
the recent OOS gate. Its development median MFE is below the 4% floor and the
cell is now classified:

```text
distribution = HISTORICALLY_CALIBRATED_OOS_FAIL
case contract = NO_CALIBRATED_CASE_CONTRACT
```

FAST / PULLBACK / PULLBACK_EXPANSION remains temporally strong but its
development median MFE is below the 4% analytical edge floor:

```text
distribution = FORWARD_MONITORED_STRONG
case contract = CALIBRATED_DISTRIBUTION_BELOW_MINIMUM_EDGE_FLOOR
promotion = FORBIDDEN
```

The remaining six historical cells are
`PRECALIBRATION_INSUFFICIENT_SUPPORT`.

### Forward exact identity provenance

A3.2 consumed the exact H7 non-overlap Forward snapshot:

```text
rows = 288
matched = 288
missing = 0
invalid = 0
exact join complete = true

READY feed SHA256 =
2a9c1ae111a6214a5d8cff49cab49b0bc20dd7c5bc574b2245e5e31675bb7513
```

### Accepted provenance

```text
implementation PR = #437
accepted source Git SHA =
464f041762f5619ea980b358aeb8502f9bc73cfe

runtime output =
/mnt/spot/ext/research/spot_v4_a3_2_phase_b_40_v1

calibration semantic SHA256 =
69cd9cbe2bdabdbf8c5158b8ef9327b538ac78ae390a40c26f73ca7e5186b6fc

cell calibration file SHA256 =
f154fccca636c8967bf52e415fc9da6a588e8745ff794d510f272aa9be11d73c

forward annotation snapshot SHA256 =
7382f832b51a216cd74ef5e17f69e6eaf8b645fb3a7456fc14004daa4938c66e

summary SHA256 =
c5738823f02be6eed89427a64c3504e24cd226a77f1daa7b68fd9511695411f1

manifest SHA256 =
256dabb4aee3b74961535f8ae93beb7a06ee344e435686b15b1f22db731ed7ea
```

### Runtime boundary

```text
Expected Move runtime mode = PRECALIBRATION
runtime mode change = false
automatic promotion = false
READY/PAPER/Telegram/BE/live mutation = false
```

A4 may consume the Phase-B research matrix only with explicit fallback
semantics and must not convert the single research-ready cell into canonical
target/exit authority without separate promotion change control.
