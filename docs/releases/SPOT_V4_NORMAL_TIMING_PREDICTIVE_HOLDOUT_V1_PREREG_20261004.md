# Spot V4 — Normal Timing Predictive Holdout V1 — preregistration

Status: **PRE-OUTCOME / FRESH HOLDOUT / NO CANONICAL MUTATION**

## Why this study is justified

Normal Timing Exposure Audit V1 completed 48/48 outcome-blind symbols.

Observed state exposure:

    stable plan anchors      = 33
    PRIMARY_READY_15M5M      = 14
    ALIGNED_IDEAL            = 8
    LTF_LEADING              = 6

The preregistered exposure rule required >=8 PRIMARY_READY and >=4 material 1H-wait cases. Both passed.

This justifies an outcome-based holdout. It does not itself justify a canonical change.

## Fresh source cohort

To keep the predictive study fresh, exclude:

- all 30 symbols whose trade outcomes were already inspected in prior timing research;
- all 48 symbols used in the Normal Timing / Parent Repair exposure cohort.

Fresh plan-bearing symbols with >=10m pre-decision window: 48.

Deterministic SHA256 selection salt:

    NORMAL_TIMING_PREDICTIVE_V1_SOURCE|

Frozen 24-symbol stratified source cohort:

### 1–6h window — 12/21

XECUSDT, AMDBUSDT, POWRUSDT, BARDUSDT, DUSKUSDT, DYDXUSDT,
USTCUSDT, RAREUSDT, NEWTUSDT, LAYERUSDT, ONEUSDT, IRENBUSDT

### 6–12h window — 6/7

TUSDT, RONINUSDT, AUSDT, CELRUSDT, GLMRUSDT, LQTYUSDT

### >12h window — 6/20

CTSIUSDT, PLTRBUSDT, RPLUSDT, MANAUSDT, CRWVBUSDT, BABABUSDT

No outcome is used to select this cohort.

## Stage 0 — outcome-blind eligibility freeze

For each source symbol:

1. Find the first canonical-valid plan fingerprint repeated on two consecutive closed-5M cutoffs.
2. Freeze the stabilized plan identity and geometry:
   - strategy;
   - lane;
   - direction;
   - entry zone;
   - invalidation;
   - TP1.
3. Timing Advisor may not rebuild those fields.
4. Continue only while the stabilized fingerprint remains continuous for the same generation.

### Policy A — PRIMARY 15M+5M

Earliest closed-5M cutoff where:

    stable plan identity still continuous
    + normal parent clear
    + 15M supportive/non-adverse
    + 5M supportive/non-adverse
    + canonical snapshot still valid
    + anti-chase/S&R validity still clear
    + current price inside frozen entry zone

1H is observed as secondary context and is not required.

### Policy B — 1H-aligned

Same exact requirements as Policy A plus:

    1H supportive/non-adverse

If no pre-baseline 1H-aligned advisory exists, Policy B falls back to the canonical baseline. It does not reject the candidate.

### Outcome-open gate

Before any TP/SL/MFE/MAE is inspected, Stage 0 must be committed and show:

    Policy A evaluable >= 8
    LTF-leading >= 4

If either fails, stop without opening outcomes.

## Outcome evaluation

All policies use the same frozen structural plan.

Timing may differ; plan ownership and geometry may not.

Common evaluation end:

    canonical baseline decision + 24h

For Policy A and Policy B, entry is the causal market close at the advisory cutoff and must be inside the frozen entry zone.

Frozen invalidation and TP1 are reused unchanged.

Primary endpoints:

- TP1 first;
- SL first;
- unresolved/NONE;
- MFE to common end;
- MAE to common end;
- entry-price improvement versus baseline;
- lead time versus baseline.

The common absolute end avoids giving a later policy a different future horizon.

## Comparison

Policy A:

    15M primary timing
    + 5M execution
    + 1H secondary

Policy B:

    Policy A requirements
    + 1H alignment
    + canonical-baseline fallback when no early 1H alignment exists

Control:

    frozen canonical baseline

## Frozen guardrails

A result may justify **forward shadow research only** when all are true:

    candidate recall = 100%
    CONTROL TP1 -> POLICY A SL regression = 0
    Policy A TP1-first count >= Control
    Policy A SL-first count <= Control
    Policy A median MAE not worse by >0.5pp
    Policy A median MFE not worse by >0.5pp

LTF-leading cases must be reported separately.

No threshold may be changed after outcomes are opened.

## Explicitly forbidden

- reading outcomes before Stage 0 is frozen in Git;
- rebuilding strategy/lane/direction/SL/TP from an earlier cutoff;
- dropping candidates because 1H did not align;
- using Policy B as a mandatory BS entry gate;
- tuning thresholds after outcome reveal;
- canonical READY, Telegram, BE, live-order, service, timer, or runtime mutation.
