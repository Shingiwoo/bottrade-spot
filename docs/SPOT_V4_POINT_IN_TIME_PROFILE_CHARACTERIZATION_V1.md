# Spot V4 — Point-in-Time Profile Characterization V1

Status: **P2 COMPLETE / HOLD P3 / RESEARCH-ONLY**

Date: 2026-09-18

P2 evaluates whether P1 profile hypotheses can be recognized by causal event
sequences while preserving positive controls.

## Result

```text
CONFIRMED_HL_BOS_CONTINUATION
  routed                 7
  successor TP1          6 / 7 = 85.71%
  entry defects repaired 4 / 4 = 100%
  positive controls      2 / 3 = 66.67%
  status                 HOLD

SWEEP_CHOCH_BOS
  routed                 15
  successor TP1           8 / 15 = 53.33%
  entry defects repaired  6 / 6 = 100%
  positive controls       2 / 2 = 100%
  status                  HOLD / low specificity

FRESH_GENERATION_REARM
  routed                  8
  successor TP1           5 / 8 = 62.50%
  entry defects repaired  4 / 5 = 80%
  positive controls       1 / 3 = 33.33%
  status                  HOLD

INITIAL_IMPULSE_ALT_PROFILE_CANDIDATE
  point-in-time phase available = YES
  routed                         = 15
  P1 ALT_PROFILE                 = 12
  discovery purity              = 80%
  independent validation        = NO
  strategy ownership            = UNRESOLVED
```

## Acceptance

Required before P3 profile-specific entry research is authorized:

```text
minimum routed sample                 5
minimum successor TP1 rate          80%
minimum positive-control retention   80%
```

No characterized profile passes all conditions.

Therefore:

```text
P2_STATUS             = COMPLETE
P3_CANDIDATE_COUNT    = 0
P3_ENTRY_IMPLEMENT    = HOLD
MACRO_SCALP_V2        = PRESERVE CURRENT POLICY
PRODUCTION_PROMOTION  = NO
```

The correct next action is additional causal replay/evidence, not threshold
relaxation.

## Causal interpretation

- `CONFIRMED_HL_BOS_CONTINUATION` is the strongest candidate but currently
  regresses one of three positive controls.
- `SWEEP_CHOCH_BOS` repairs many recoverable failures but also routes too many
  unresolved/alternate-profile rows.
- `FRESH_GENERATION_REARM` is causally valid after a terminal generation but
  is not specific enough yet.
- `INITIAL_IMPULSE` is observable point-in-time, but it was also part of the
  discovery hypothesis; its strategy ownership cannot be claimed from the same
  sample.

No profile is converted into a blocker or canonical entry rule.

## Safety

```text
AUTHORITY                = RESEARCH_ONLY
STRATEGY_MUTATION        = NO
READY_MUTATION           = NO
PAPER/LIVE MUTATION      = NO
BE_AUTHORITY_CHANGE      = NO
OUTCOME_FORWARD_FEATURE  = NO
```


## P2 V2 causal refinement — 2026-09-18

Follow-up research is documented in
`SPOT_V4_P2_PROFILE_CHARACTERIZATION_V2.md`.

The strongest V1 candidate,
`CONFIRMED_HL_BOS_CONTINUATION`, is refined with a profile-specific causal
blocker:

```text
POST_PUMP_RETRACE
```

for this archetype only.

Current-contract development result:

```text
archetype rows                  = 7
profile-specific blocked        = 1 (DGB)
routed                          = 6
successor TP1_FIRST             = 6/6 = 100%
positive controls retained      = 2/2 = 100%
ENTRY_GEOMETRY_DEFECT repaired  = 4/4 = 100%
```

Therefore P2 now has a research candidate:

```text
P2_PROFILE_CANDIDATE_PASS = YES
P2_VERDICT                = P3_RESEARCH_CANDIDATE_AVAILABLE
```

P3 implementation remains HOLD until the exact causal archetype generator is
reproducible and the reserved 39-row independent historical holdout is run
unchanged. This does not promote `POST_PUMP_RETRACE` to a global blocker.
