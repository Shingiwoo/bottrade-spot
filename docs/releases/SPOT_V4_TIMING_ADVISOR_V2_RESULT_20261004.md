# Spot V4 — Timing Advisor V2 Stable Plan — Result

Status: **RESEARCH-ONLY / V2 NOT PROMOTABLE**
Date: **2026-10-04**

## Frozen provenance

- Pre-outcome SHA: `d09f062af312c5086a164a9891ccafef98510ee1`
- Raw replay SHA256: `e0e4273a47c43ec45ad5e86e8369e08803640e07c9b222932a9400133105bf3e`
- Semantic result SHA256: `6dcb0b3f20cb92e7642562ab870f8fc2aa507288b2d62eb10d1daa6831170563`
- Fetch failures: 0
- Holdout size: 12 fresh outcome-blind symbols
- All 30 previously outcome-seen symbols were excluded.

No V2 rule, holdout, stability requirement, support threshold, or authority was changed after outcome became available.

## What V2 fixed

V2 removed the V1 coupling between timing selection and mutable early plan geometry.

A canonical-valid structural fingerprint had to repeat on two consecutive closed-5M cutoffs before geometry was frozen:

```text
strategy
lane
support_zone_id
invalid_source
support_tier
tp1_source
```

Frozen plan geometry:

```text
entry_zone
invalid_below
tp1
```

After freeze, later causal plan rebuilds could verify identity continuity only; they could not replace stop/target geometry.

V2 also changed historical best-window selection into the first live-causal eligible supportive window.

## Fresh holdout result

```text
candidate recall          = 100%
stable plan found         = 50%
earlier advisory          = 5/12
fallback canonical        = 7/12

early-only median lead    = 37.686 minutes
median price improvement  = 0.000%
TP1->SL regressions       = 0
```

Baseline vs V2:

| Metric | Frozen baseline | Timing Advisor V2 |
|---|---:|---:|
| TP1-first | 25.00% | 33.33% |
| SL-first | 75.00% | 66.67% |
| +4% hit | 58.33% | 50.00% |
| +10% hit | 41.67% | 33.33% |
| Median MFE 24H | +5.0941% | +3.0631% |
| Median MAE 24H | -2.9065% | -4.6197% |

The plan-boundary safety result improved materially: unlike V1, **no frozen baseline TP1-first case became advisory SL-first**.

However aggregate timing edge is not demonstrated. TP1-first and SL-first improved, while +4/+10 capture, median MFE, and median MAE worsened.

## Early cases

- **IDUSDT**: 11.35 min earlier, price -1.5060% worse; SL -> SL; MFE/MAE worsened.
- **AXLUSDT**: 3.445 min earlier, same entry price; SL -> SL; outcome path effectively unchanged.
- **SYNUSDT**: 951.037 min earlier, price -9.5690% worse; SL -> SL; advisory path deteriorated materially.
- **AUSDT**: 368.392 min earlier, same price; TP1 -> TP1; earlier 24H window captured lower MFE.
- **AEVOUSDT**: 37.686 min earlier, +0.1713% better price; **SL -> TP1** with improved MFE/MAE.

## Interpretation

V2 validates the **system boundary**, not the trading edge.

```text
stable plan identity before timing advice = better architecture
frozen stop/TP during timing advice       = correct separation
first causal window                       = correct live semantics
current timing trigger                    = still too permissive
```

The main unresolved problem is no longer plan mutation. It is **when an earlier execution window is sufficiently mature**.

SYN demonstrates the risk: the plan identity could be stable and price inside the frozen zone, yet advising roughly 16 hours early was still poor timing.

This holdout must not be used to tune V2 in place.

## Verdict

```text
STABLE_PLAN_BOUNDARY = PASS_ARCHITECTURALLY
CANDIDATE_RECALL     = PASS_100_PERCENT
TP1_TO_SL_GUARDRAIL  = PASS_ZERO_REGRESSIONS
TIMING_EDGE          = NOT_DEMONSTRATED
TIMING_ADVISOR_V2    = NOT_PROMOTABLE
CANONICAL_PROMOTION  = NO
RUNTIME_DEPLOYMENT   = NO
```

Any V3 must be separately preregistered on a fresh holdout. The next research question should be execution-window maturity after stable-plan formation, not another plan-regeneration change.
