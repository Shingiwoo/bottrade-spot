# Spot V4 — Timing Advisor V1 — fresh holdout result

Status: **RESEARCH-ONLY / V1 NOT PROMOTABLE**
Date: **2026-10-04**

## Frozen provenance

- Pre-outcome preregistration SHA: `ef2124cfe01ec468bf5c33af1c8b3d62f3cad91f`
- Raw replay SHA256: `92e117088b3b0c502c1d801ba2699f1ac400bdeb06f24d49dbed5fe4c236efb9`
- Semantic result SHA256: `6bc1c5eef62ab600396ca3af935639eab5265c83537bb7788b99cbd5fa2b2557`
- Fetch failures: 0
- Holdout size: 12 fresh outcome-blind symbols
- All 18 previously outcome-seen symbols were excluded.

No Timing Advisor rule, support weight, cohort, threshold, or authority was changed after outcome became available.

## Holdout result

```text
candidate recall       = 100%
earlier advisory       = 6/12
fallback canonical     = 6/12

early-only median lead = 57.2625 minutes
early-only median price improvement = +0.229918%
```

Baseline vs V1 advisory:

| Metric | Frozen baseline | Timing Advisor V1 |
|---|---:|---:|
| TP1-first | 33.33% | 25.00% |
| SL-first | 66.67% | 66.67% |
| +4% hit | 100.00% | 91.67% |
| +10% hit | 50.00% | 50.00% |
| Median MFE 24H | +10.1911% | +9.8920% |
| Median MAE 24H | -4.0322% | -4.0322% |

Critical guardrail result:

```text
BASELINE_TP1 -> ADVISORY_SL regressions:
- AVAXUSDT
- 1000CATUSDT
```

Therefore V1 fails the promotion guardrail.

## Early-advisory cases

- **WALUSDT**: 3.406 min earlier, price improvement -0.3344%; TP1 -> TP1.
- **WOOUSDT**: 955.472 min earlier, +2.7273%; SL -> NONE within advisory 24H.
- **AVAXUSDT**: 5.200 min earlier, price improvement -0.8863%; **TP1 -> SL**.
- **1000CATUSDT**: 1350.482 min earlier, +5.0276%; **TP1 -> SL**.
- **INTWBUSDT**: 0.456 min earlier, price improvement -0.2248%; SL -> SL.
- **SAGAUSDT**: 109.325 min earlier, +0.6847%; SL -> TP1.

The mixed result confirms that "earlier" is not sufficient evidence of "better".

## Structural diagnosis

V1 is formally called a Timing Advisor, but its implementation still mixes two responsibilities:

```text
find earlier time
+
rebuild causal plan geometry at that earlier cutoff
```

This means the advisor may change:

- entry reference;
- structural invalidation;
- target geometry;

rather than only advising execution timing around an already-stable setup/plan identity.

The fresh holdout exposes this clearly:

- AVAX moved only ~5.2 minutes earlier but had a worse entry reference and regressed TP1 -> SL.
- 1000CAT moved ~22.5 hours earlier with a materially better price, but that much earlier plan geometry regressed TP1 -> SL.

This diagnosis is descriptive only. **V1 is not retuned using this holdout.**

## Verdict

```text
CANDIDATE_RECALL       = PASS_100_PERCENT
TIMING_ADVISOR_V1      = NOT_PROMOTABLE
ENTRY_GATE_AUTHORITY   = NO
QUALITY_RANKING        = NO
CANONICAL_PROMOTION    = NO
RUNTIME_DEPLOYMENT     = NO
```

The concept "Timing Advisor" remains directionally valid as a system role, but V1's implementation is still too coupled to early plan regeneration.

Any V2 must be separately preregistered on a fresh holdout and must explicitly separate **stable setup/plan identity** from **execution timing advice** before outcome testing.
