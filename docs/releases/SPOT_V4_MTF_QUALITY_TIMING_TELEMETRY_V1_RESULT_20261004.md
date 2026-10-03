# Spot V4 — MTF Quality/Timing Telemetry V1 — Result

Status: **RESEARCH-ONLY / HOLDOUT COMPLETED / NO CANONICAL PROMOTION**
Date: **2026-10-04**

## Frozen provenance

- Method preregistration SHA: `a4b080093fb564d749e58c2d9ae4a90f6f8ae467`
- Pre-outcome execution optimization SHA: `acffa95ffc01788a927dd170c8ad2a6a780169cc`
- Raw replay file SHA256: `93482171a4791c0d58a963c8b074dcd056daa9fafc7e4e21079a929ee1494eea`
- Semantic result SHA256: `c759d2d06a48860579443233d8e1e87add8e86147ba8adc61c5f910a64d3b152`
- Baseline outcome audit SHA256: `5c44a16c29cf67dd6a1f247e3a4d156ff6b5689a9edc0cf1f4e5164a9f910313`

No score, cohort, threshold, timing rule, canonical rule, or authority was changed after outcome became available.

## Holdout result

Holdout: 12 outcome-blind symbols.

- Candidate recall: **100%**
- Earlier telemetry advisory: **4/12**
- Fallback to canonical frozen plan: **8/12**
- Early-only median timing lead: **217.865 minutes**
- Early-only median entry-price improvement: **+1.557685%**

Baseline vs telemetry timing advisory:

| Metric | Frozen baseline | Advisory |
|---|---:|---:|
| TP1-first | 25.00% | 25.00% |
| SL-first | 66.67% | 58.33% |
| +4% hit | 41.67% | 41.67% |
| +10% hit | 16.67% | 8.33% |
| Median MFE 24H | +2.6552% | +3.2675% |
| Median MAE 24H | -2.0089% | -2.0089% |

The +10% comparison uses a 24-hour horizon anchored to each entry timestamp. Earlier advisory entries therefore end their 24-hour window earlier; this metric must not be interpreted as an equal-calendar-window comparison.

## Earlier holdout cases

- **SLPUSDT**: 70.378 min earlier, +1.9231% entry-price improvement; SL → SL; MFE and MAE improved.
- **WDCBUSDT**: 365.352 min earlier, +1.1923% entry-price improvement; SL → NONE within 24H; MFE and downside excursion improved.
- **COWUSDT**: 15.722 min earlier, +0.1378% entry-price improvement; TP1 → TP1 with slightly better MFE/MAE.
- **BREVUSDT**: 689.064 min earlier, +4.3069% entry-price improvement; TP1 → TP1. Its earlier 24H horizon captures lower MFE than the later baseline horizon.

No holdout TP1-first case became SL-first because of the telemetry timing advisory.

## Quality-score finding

The additive telemetry score is **not validated as a quality ranking**.

Correct baseline-outcome buckets:

- score 0: n=2, TP1-first 50%, SL-first 50%, median MFE24 +7.3074%
- score 1: n=9, TP1-first 22.22%, SL-first 66.67%, median MFE24 +2.6066%
- score 2: n=1, TP1-first 0%, SL-first 100%, median MFE24 +12.2558% but median MAE24 -10.1835%

There is no monotonic evidence that higher additive score means higher trade quality. The score must **not** be promoted as a ranking, confidence threshold, or entry gate.

## Reporter caveat

The raw replay's original `baseline_score_buckets` used advisory outcome fields for rows whose timing was advanced. That bucket is not authoritative for quality-score assessment.

The committed compact score artifact corrects this by joining the frozen baseline plan outcome from a post-replay baseline audit. This correction changes only reporting/evaluation; it does not change candidate selection, telemetry score, entry timing selection, or any threshold.

## Verdict

```text
CANDIDATE_RECALL       = PASS_100_PERCENT
GATE_STYLE_USE         = REJECTED
TIMING_ADVISORY        = PROMISING_RESEARCH_ONLY
QUALITY_ADDITIVE_SCORE = NOT_VALIDATED_AS_RANKING
CANONICAL_PROMOTION    = NO
RUNTIME_DEPLOYMENT     = NO
```

The useful result is narrower than the original hypothesis: parent-child / Trendline / Swing-HiLo evidence may help locate **earlier canonical-valid timing windows**, but the current additive score must not be used to rank trade quality.

Any next iteration must use a **new preregistered holdout** and must not retune the current 12-symbol holdout.
