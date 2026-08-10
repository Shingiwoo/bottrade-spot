# SPOT V4 P1 V3 — Ranking Discrimination Audit

Status: research-only / read-only.

## Why V3 exists

P1 V2 corrected remaining-edge provenance for open-room setups, but the 15
resolved canonical READY generations still did not support the current fixed
HIGH/MEDIUM tier cutoffs:

```text
BASELINE_TP1_RATE=53.33%
P1_V2_HIGH_TP1_RATE=45.45%
P1_V2_MEDIUM_TP1_RATE=75.00%
P1_V2_TOP2_TP1_RATE=53.33%
```

Changing weights or tier thresholds after seeing these same 15 outcomes would
create a high over-fitting risk.  Therefore V3 freezes the P1 V2 scorer and asks
a narrower question: does the score ordering itself contain useful separation
between TP1_FIRST and STOP_FIRST?

## Method

For every baseline canonical READY generation:

1. build the pre-entry row;
2. compute and freeze the P1 V2 score;
3. verify no outcome fields were used and READY was not mutated;
4. only then join the canonical TP1/STOP result;
5. calculate top-K precision for K=3/5/8/10/12/15;
6. calculate pairwise discrimination: for every TP1/STOP pair, measure whether
   the TP1 score is higher, tied or lower;
7. report an AUC-like statistic where a tie receives 0.5 credit;
8. compare median TP1 score with median STOP score.

No scorer weight, threshold or tier boundary is changed by V3.

## Interpretation

`AUC_LIKE=0.5` means score ordering is no better than chance on this cohort.
Values above 0.5 indicate positive ordering signal; values below 0.5 indicate
inverted ordering.  This is descriptive research only because the cohort is
small (`n=15`).

The V3 output may return `FORWARD_SHADOW_ORDERING_ONLY` when both pairwise and
median-score direction are positive.  That status does not promote ranking into
READY, execution, Telegram or production policy.  It only supports collecting a
larger forward-frozen cohort with the scorer unchanged.

## Safety invariants

```text
RANKING_WEIGHTS_CHANGED=NO
TIER_THRESHOLDS_CHANGED=NO
OUTCOME_LEAKAGE_FIELD_COUNT=0
READY_MUTATION_COUNT=0
RISK_POLICY_CHANGE=NO
ROOM_POLICY_CHANGE=NO
TRIGGER_POLICY_CHANGE=NO
SMC_POLICY_CHANGE=NO
CHASE_POLICY_CHANGE=NO
EXECUTOR_CHANGE=NO
```

If ordering is not proven, P1 remains HOLD and P2 target/runner research must not
use P1 as an execution gate.  If ordering is directionally useful, P1 still
remains annotation-only until a larger forward-frozen cohort validates it.
