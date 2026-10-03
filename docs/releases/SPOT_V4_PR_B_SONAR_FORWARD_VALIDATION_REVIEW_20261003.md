# Spot V4 — PR-B Sonar Forward Validation Manual Review

Status: **COMPLETE / RECALIBRATE / NO PROMOTION**
Date: **2026-10-03**
Repository: `Shingiwoo/bottrade-spot`

## Objective

Adjudicate the mature Sonar Forward Validation V1 cohort without changing
Canonical READY, PAPER, Telegram, BE, or LIVE authority.

Allowed outcomes for PR-B:

```text
KEEP_RESEARCH
RECALIBRATE
PARTIAL_PROMOTION_CANDIDATE
REJECT_PROMOTION
REPAIR_REQUIRED
```

This review selects:

```text
FINAL_STATUS = RECALIBRATE
```

Sonar detection remains research evidence. No Sonar action becomes an automatic
entry, READY, PAPER, leverage, BE, or LIVE-order authority.

## Source of truth

Runtime:

```text
/home/coin_screener_v4_0_0_rc1_1
```

Forward validation state:

```text
research/spot_v4_sonar_forward_validation_v1/state.json
research/spot_v4_sonar_forward_validation_v1/summary_latest.json
```

Evaluator implementation:

```text
app/screener_v33/spot_v4/sonar_forward_validation_v1.py
app/scripts/spot_v4_sonar_forward_validation_v1.py
```

Git baseline used for this adjudication:

```text
325cbe00cd87d9e3a131ece95b6fc983e1c7f218
```

Snapshot evaluated around:

```text
2026-10-03T09:55Z – 09:56Z
schema_version = 1.2.0
```

## Cohort maturity

Latest runtime summary:

```text
registered_episodes       = 21,760+
resolved_180m             = 21,204+
actionable_resolved       = 428
hard_control_resolved     = 2,779

promotion_status          = SAMPLE_READY_MANUAL_REVIEW
automatic_promotion       = false
promotion_decision        = NOT_PERFORMED
decision_authority        = NONE
execution_effect          = NONE
```

Current calibration cohort:

```text
calibration_version       = ACTIONABLE_CALIBRATION_V1_2026-09-27
registered_episodes       = 20,653
resolved_180m             = 20,097
actionable_resolved       = 377
hard_control_resolved     = 2,604
+3 actionable precision   = 36.604775%
false-positive proxy      = 63.395225%
hard-control +5 miss      = 11.827957%
sample gate               = PASS
```

Therefore sample insufficiency is no longer the blocking issue.

## Lane evidence

Calibration cohort:

| Lane | Resolved | +3% | +5% | +8% | +10% | Avg MFE | Avg MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| FRESH | 14,081 | 20.24% | 10.30% | 4.89% | 3.42% | +2.36% | -1.79% |
| REACCEL | 2,401 | 32.86% | 17.87% | 9.45% | 6.12% | +3.26% | -2.54% |
| SECOND_LEG | 3,615 | 27.11% | 14.83% | 7.28% | 4.56% | +2.79% | -2.30% |

REACCEL carries better forward continuation than FRESH in this cohort, but the
rates remain observational and do not establish a safe entry policy by
themselves.

## Action evidence

Calibration cohort:

| Action | Resolved | +3% | +5% | +8% | +10% | Avg MFE | Avg MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| BREAKOUT_CONFIRMATION | 201 | 37.81% | 19.90% | 6.97% | 4.48% | +3.57% | -2.16% |
| DIRECT_ENTRY | 176 | 35.23% | 17.61% | 8.52% | 5.11% | +3.51% | -2.08% |
| CHASE | 86 | 50.00% | 24.42% | 17.44% | 11.63% | +4.41% | -5.92% |
| WAIT_PULLBACK | 1,139 | 29.94% | 16.68% | 8.17% | 4.65% | +3.07% | -2.78% |
| WAIT_RETEST | 5,612 | 26.78% | 15.81% | 8.39% | 6.08% | +3.04% | -2.27% |
| WAIT_RECLAIM | 10,365 | 19.62% | 9.26% | 4.08% | 2.50% | +2.16% | -1.66% |
| INVALID | 2,518 | 22.24% | 11.40% | 5.84% | 4.49% | +2.58% | -2.08% |

The raw CHASE hit-rate is the main anomaly. It must not be interpreted as an
entry recommendation.

## CHASE forensic

### 1. CHASE is an extreme-motion cohort, not an apples-to-apples entry cohort

For the 86 resolved calibration CHASE episodes:

```text
median EMA13 15m extension     = +5.10%
mean EMA13 15m extension       = +6.46%
median 24h change              = +11.22%
mean 24h change                = +16.16%
median D1 EMA50 distance       = +30.71%
mean D1 EMA50 distance         = +42.14%
mean target-edge field         = +20.03%
mean structural risk           = 10.02%
```

The cohort is selected after substantial motion and volatility. A higher chance
of another +3% therefore includes strong conditional-selection bias.

### 2. High continuation does not imply good risk geometry

CHASE:

```text
+3% hit rate                   = 50.00%
+5% hit rate                   = 24.42%
+10% hit rate                  = 11.63%
average MFE                    = +4.41%
average MAE                    = -5.92%
```

DIRECT_ENTRY for comparison:

```text
+3% hit rate                   = 35.23%
+5% hit rate                   = 17.61%
average MFE                    = +3.51%
average MAE                    = -2.08%
```

The incremental upside of CHASE is accompanied by materially worse downside
excursion.

### 3. CHASE winners also carry material adverse excursion

The 86 CHASE episodes split exactly 43 / 43 on +3%.

```text
CHASE +3 winners:
average MFE                    = +7.77%
average MAE                    = -4.29%

CHASE +3 non-winners:
average MFE                    = +1.05%
average MAE                    = -7.55%
```

Therefore even the winning half is not equivalent to a low-risk entry cohort.

### 4. Multi-timeframe semantics explain the apparent anomaly

For most CHASE rows with the newer structure fields:

```text
15m structure pass = false     = 71 / 86
5m execution pass = true       = 71 / 86
```

This is a coherent pattern:

```text
micro momentum can remain strong
while
higher execution structure is already too extended / not acceptable
```

That can produce additional upside after detection while still making immediate
entry geometry unattractive.

The current CHASE hard-control semantics should therefore remain intact.

### 5. Symbol dependence reduces effective sample independence

CHASE calibration sample:

```text
episodes                       = 86
unique symbols                 = 35
top-5 symbol share             = 33.72%
```

For comparison:

```text
DIRECT_ENTRY top-5 share       = 15.91%
BREAKOUT_CONFIRMATION top-5    = 16.42%
```

Repeated decisions from a smaller set of high-volatility symbols can amplify
the apparent CHASE precision. Episode count must not be treated as fully
independent trade count.

## Timestamp semantics

The forward evaluator freezes `decision_id`, `decision_at`, and
`anchor_price` at registration, then only updates outcomes from later
Micro-Sonar price snapshots.

For CHASE calibration rows:

```text
registration lag mean          = 0.161 min
registration lag median        = 0.022 min
registration lag p95           = 0.033 min
maximum observed lag           = 9.964 min
```

DIRECT_ENTRY and BREAKOUT_CONFIRMATION median registration lag are also about
0.02 minute.

Conclusion:

```text
broad delayed-registration defect = NOT OBSERVED
isolated lag outliers              = EXISTS
future-outcome registration        = NOT OBSERVED IN EVALUATOR LOGIC
```

The evaluator is causal at the code level reviewed here. It does not use a
future outcome to select whether a newly observed decision is registered.

## Survivorship and measurement limits

No direct outcome-based survivor filter was found in the forward evaluator, but
three limitations remain relevant:

1. decisions are not statistically independent when the same symbol produces
   repeated episodes;
2. the action cohort itself is conditionally selected by state, especially
   CHASE / VERTICAL_CHASE;
3. MFE and MAE are explicitly
   `SNAPSHOT_BASED_NOT_INTRABAR_EXTREME`, so excursion estimates are not exact
   candle high/low extremes.

These limitations do not invalidate the forward cohort. They prevent raw
threshold-hit rates from being interpreted as independent production WR.

## Market-regime limitation

The stored BTC context includes 5m / 15m / 1h BTC returns and a BTC-context
verdict, but the forward rows explicitly state:

```text
full_market_regime_deferred_to_phase7
```

Therefore PR-B cannot claim a fully regime-adjusted Sonar result.

Promotion remains blocked until the same action evidence can be stratified by
the canonical market-regime context or an equivalent causal regime snapshot.

## Candidate-quality findings

CHASE has stronger short-term relative motion than normal actionable rows but
worse geometry.

Typical CHASE calibration values:

```text
mean RS 15m vs BTC            = +4.02 pp
mean RS 1h vs BTC             = +1.18 pp
median volume ratio 15m       = 3.36x
mean structural risk          = 10.02%
```

DIRECT_ENTRY:

```text
mean RS 15m vs BTC            = +0.80 pp
mean RS 1h vs BTC             = +1.51 pp
median volume ratio 15m       = 1.94x
mean structural risk          = 2.96%
```

This reinforces the distinction:

```text
strong movement / attention
!=
safe entry geometry
```

## Relationship to the P1.5 conversion review and S3

The prior P1.5 manual review already concluded:

```text
SONAR DETECTION              = KEEP
DIRECT SONAR -> ENTRY        = REJECT
SONAR PROMOTION              = NOT YET
SONAR RETIRE                 = NO
FINAL                        = KEEP DETECTOR + REPAIR CONVERSION
```

PR-B is consistent with that conclusion.

Sonar S3 persistent opportunity -> generation requalification remains a separate
forward research track. PR-B does not promote, cancel, or bypass S3.

S4 remains blocked by its own S3 genuine-generation evidence gate.

## Adjudication

### Keep

```text
Sonar as attention / early-detection research
FRESH / REACCEL / SECOND_LEG tagging
forward causal registration
hard-control CHASE and INVALID labels
per-action / per-lane outcome collection
S3 conversion research
```

### Recalibrate

The next evaluator revision should compare actions with risk and dependence
controlled rather than raw +3 hit-rate alone.

Required research dimensions:

```text
1. unique-symbol / cluster-adjusted sample
2. episode repetition / lineage dependence
3. full market regime
4. MFE and MAE jointly
5. hit-before-adverse-excursion ordering
6. structural-risk-normalized forward return
7. move already consumed at decision
8. remaining capture room
9. time-to-target
10. action x lane interaction
11. current calibration version only
12. exact causal timestamp provenance
```

A useful clean-move cohort should be tracked separately rather than weakening
the CHASE blocker globally.

## Explicit non-actions

```text
SONAR -> automatic entry        = NO
CHASE -> entry                  = NO
CHASE blocker removal           = NO
automatic strategy promotion    = NO
automatic profile promotion     = NO
automatic leverage increase     = NO
Canonical READY mutation        = NO
PAPER mutation                  = NO
Telegram mutation               = NO
BE mutation                     = NO
LIVE-order mutation             = NO
S4 activation from PR-B         = NO
```

## Final decision

```text
SAMPLE SUFFICIENCY              = PASS
FORWARD CAUSAL COLLECTION       = KEEP
SONAR DETECTOR                  = KEEP_RESEARCH
DIRECT ENTRY PROMOTION          = REJECT
CHASE PROMOTION                 = REJECT
CURRENT ACTION CALIBRATION      = RECALIBRATE
RUNTIME REPAIR REQUIRED         = NO
AUTOMATIC PROMOTION             = NO

FINAL_STATUS                    = RECALIBRATE
```

The cohort is useful, but the next decision layer must optimize safe capture,
not simply raw post-detection continuation.
