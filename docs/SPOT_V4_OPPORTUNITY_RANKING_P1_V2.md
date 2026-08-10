# SPOT V4 Opportunity Ranking P1 V2

Status: research / read-only.

## Why V2 exists

P1 V1 passed all technical invariants and improved the historical HIGH tier to
61.538% TP1_FIRST, but the combined HIGH+MEDIUM gate remained equal to the
53.333% baseline and therefore correctly returned HOLD.

During review, a semantic issue was found in the pre-entry feature provenance:
when support/resistance reported `OPEN_ROOM_NO_ACTIVE_RESISTANCE`, V1 could fall
back to canonical TP1 distance and expose that value as `remaining_edge_pct`.
For runner/target research this is misleading. Canonical TP1 is a milestone, not
a structural ceiling when no active resistance is present.

V2 preserves V1 evidence and thresholds. It only separates edge provenance:

```text
EXPLICIT_PRE_ENTRY_EDGE
STRUCTURAL_RESISTANCE_ROOM
OPEN_ROOM_UNBOUNDED
CANONICAL_TP1_PROXY
UNKNOWN
```

For `OPEN_ROOM_UNBOUNDED`, canonical TP1 distance remains visible as
`canonical_tp1_distance_pct` but is not used as numeric structural remaining
edge.

## Anti-overfit rule

V2 does not change a score threshold because of historical TP1/STOP outcomes.
`TP1_FIRST`, `STOP_FIRST`, MFE, MAE and PnL remain forbidden score inputs.
Outcomes are joined only after score/tier freeze.

The audit reports HIGH tier separately from HIGH+MEDIUM. A historical HIGH tier
meeting the research floor may only become:

```text
FORWARD_SHADOW_HIGH_TIER_CANDIDATE
```

It is not a production ranking promotion. A forward-frozen cohort is still
required.

## Safety invariants

```text
EXECUTION_EFFECT=NONE
READY_MUTATION_COUNT=0
OUTCOME_LEAKAGE_FIELD_COUNT=0
RISK_POLICY_CHANGE=NO
ROOM_POLICY_CHANGE=NO
TRIGGER_POLICY_CHANGE=NO
SMC_POLICY_CHANGE=NO
CHASE_POLICY_CHANGE=NO
EXECUTOR_CHANGE=NO
```

P1 V2 does not reset the v3.3.35 acceptance clock.
