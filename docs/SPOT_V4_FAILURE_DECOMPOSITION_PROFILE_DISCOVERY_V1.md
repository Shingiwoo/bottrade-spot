# Spot V4 — Failure Decomposition + Profile Discovery V1

Status: **P1 COMPLETE / RESEARCH-ONLY / NO CANONICAL PROMOTION**

Date: 2026-09-18

Baseline:

```text
main@ce38046e258614f0b8cc14bbee511d0614f71b4f
```

This document closes Plan 1 from
`SPOT_V4_PROFILE_DISCOVERY_FAILURE_DECOMPOSITION_DIRECTION_V1.md`.

## 1. Objective

P1 does not optimize win rate by dropping losing rows.

It decomposes the current-contract historical cohort into research classes:

```text
GOOD
ENTRY_GEOMETRY_DEFECT
ALT_PROFILE
MANAGEMENT_PROFILE
PROFILE_BLOCKER
UNRESOLVED
```

Historical outcome is allowed only for discovery/mining. No class produced by
this script is production-eligible.

## 2. Current-contract cohort

The frozen denominator intentionally excludes legacy Macro Scalp policy rows.

```text
CONTINUATION_V4
= 57 rows

MACRO_SCALP_V1
policy = MACRO_SCALP_QUALIFICATION_INVALIDATION_V2
= 21 rows

TOTAL CURRENT CONTRACT
= 78 rows
```

The source P0 replay is crypto-only and decisive.

## 3. Inputs

P1 combines existing research evidence rather than inventing a new score:

```text
spot_v4_entry_plan_quality_p0_replay_v2
spot_v4_entry_plan_quality_p0_candidate_v4
spot_v4_entry_plan_profile_v3_compressed_probe
spot_v4_entry_plan_profile_v3_rearm_current_room_probe
spot_v4_entry_plan_profile_v3_impulse_phase
canonical multi-strategy paper signals
```

No private Binance endpoint is used by P1. The underlying historical market
replays use the existing public Spot kline client.

## 4. Classification precedence

### GOOD

```text
baseline = TP1_FIRST
```

A GOOD row can still carry a secondary
`MANAGEMENT_PROFILE_CANDIDATE` hypothesis when only TP1 was reached.

### ENTRY_GEOMETRY_DEFECT — STRONG

Required research evidence:

```text
baseline STOP_FIRST
+ old TP1 later reachable
+ current-room fresh-generation rearm
  produces TP1_FIRST
```

This is the strongest evidence that the original thesis/opportunity remained
useful but the original generation/entry geometry was defective.

### ENTRY_GEOMETRY_DEFECT — CANDIDATE

Required research evidence:

```text
baseline STOP_FIRST
+ old TP1 later reachable
+ causal V4 successor replay produces TP1_FIRST
```

but current-room rearm evidence is not yet equally strong.

This remains a candidate, not a production profile.

### ALT_PROFILE — HYPOTHESIS

For current CONTINUATION research:

```text
baseline STOP_FIRST
+ no old-TP1 recovery
+ point-in-time impulse phase = INITIAL_IMPULSE
```

This is interpreted as:

```text
INITIAL_IMPULSE_ALT_PROFILE_CANDIDATE
```

It is not automatically assigned to MOMENTUM or BREAKOUT. P2 must determine
whether a causal character profile can actually identify this cluster.

### PROFILE_BLOCKER

P1 intentionally promotes **zero** profile blockers.

A failure becomes a blocker only after a causal point-in-time condition is
shown to consistently invalidate the parent profile while preserving positive
controls.

### UNRESOLVED

Any failure without sufficient decomposition evidence remains UNRESOLVED.

This is an expected and valid P1 result.

## 5. Result

```text
CURRENT CONTRACT ROWS = 78

GOOD                  = 20
ENTRY_GEOMETRY_DEFECT = 11
ALT_PROFILE           = 12
MANAGEMENT_PROFILE    = 0 primary
PROFILE_BLOCKER       = 0
UNRESOLVED            = 35

secondary MANAGEMENT_PROFILE candidates = 9
```

Per strategy:

```text
CONTINUATION_V4
  rows                  57
  GOOD                  13
  ENTRY_GEOMETRY_DEFECT 10
  ALT_PROFILE           12
  PROFILE_BLOCKER        0
  UNRESOLVED            22

MACRO_SCALP_V1 current V2
  rows                  21
  GOOD                   7
  ENTRY_GEOMETRY_DEFECT  1
  ALT_PROFILE            0
  PROFILE_BLOCKER        0
  UNRESOLVED            13
```

## 6. Strong entry-geometry examples

Current-room fresh-generation rearm provides STRONG evidence for:

```text
UNIUSDT
COTIUSDT
NEARUSDT
GUSDT
```

These rows:

```text
STOP_FIRST
→ old TP1 later reachable
→ fresh generation
→ recomputed successor
→ TP1_FIRST
```

COTI remains the primary operator fixture.

## 7. Entry-geometry candidates

Causal V4 replay repairs, without equally strong current-room rearm evidence,
include:

```text
ILVUSDT
ANKRUSDT
DUSKUSDT
LINEAUSDT
ESPUSDT
MANTRAUSDT
MINAUSDT
```

These must not be treated as canonical repairs yet.

## 8. Alternate-profile hypothesis

Twelve CONTINUATION failures are classified as
`INITIAL_IMPULSE_ALT_PROFILE_CANDIDATE`:

```text
MINA
SOMI
BANK
BERA
PHA
ROSE
SAHARA
NEAR
EIGEN
CATI
PUMP
MUBARAK
```

The meaning is deliberately limited:

```text
current continuation owner encountered an INITIAL_IMPULSE character
and the historical row failed
```

P1 does **not** conclude that these rows are Momentum, Breakout, or blockers.
That is P2 research.

## 9. Management-profile candidates

Nine GOOD rows reached TP1 but no deeper canonical target:

```text
FLUX
DGB
DASH
T
ATOM
WIN
NMR
ZEC
ONE
```

This is only a management hypothesis:

```text
entry edge may be valid
but target-depth / exit policy may be different
```

Profile-Specific Exit must not use realized TP depth directly as a forward
classifier.

## 10. Compressed-stop evidence

The compressed-stop probe is retained as descriptive evidence only.

It was not sufficiently discriminatory:

- compressed stops exist in recoverable failures;
- compressed stops also exist in non-recoverable failures;
- compressed stops also appear in positive controls.

Therefore:

```text
COMPRESSED_STOP != STANDALONE BLOCKER
```

No global or profile-specific blocker is promoted from this field in P1.

## 11. P1 verdict

```text
P1_STATUS                     = COMPLETE
CURRENT_CONTRACT_ROWS         = 78
FAILURE_POOL                  = 58
FAILURES_FORCED_TO_BLOCKER    = 0
PROFILE_BLOCKER_PROMOTED      = 0
UNRESOLVED_ALLOWED            = YES
OUTCOME_USED_FOR_DISCOVERY    = YES
OUTCOME_ALLOWED_FORWARD       = NO
PRODUCTION_PROMOTION_ALLOWED  = NO
NEXT_PLAN                     = P2_POINT_IN_TIME_PROFILE_CHARACTERIZATION
```

## 12. P2 handoff

P2 must now ask whether the P1 classes can be recognized causally.

Priority hypotheses:

### A. FRESH_GENERATION_REPAIR

Determine whether strong entry-defect rows can be recognized using only:

```text
generation identity
liquidity resolution
fresh CHoCH / BOS
support / resistance state
risk geometry
anti-chase
market freshness
```

before outcome.

### B. INITIAL_IMPULSE_ALT_PROFILE_CANDIDATE

Determine whether this group has a stable causal character distinct from normal
Continuation and whether ownership belongs to an existing strategy family or a
new character profile inside the same family.

### C. MANAGEMENT_PROFILE_CANDIDATE

Keep this separate from entry classification. It becomes input to P5 after
entry/profile identity is stable.

## 13. Safety

```text
AUTHORITY                       = RESEARCH_ONLY
STRATEGY_MUTATION               = NO
READY_MUTATION                  = NO
TELEGRAM_MUTATION               = NO
PAPER_EXECUTION_MUTATION        = NO
LIVE_ORDER_CHANGE               = NO
BE_AUTHORITY_CHANGE             = NO
GLOBAL_BLOCKER_FROM_SINGLE_PROFILE = NO
```
