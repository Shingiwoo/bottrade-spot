# SPOT V4 P2 Adaptive Target Engine V2

Status: **development / shadow research only**.

## Why P2 exists

P0 established a safe persistent lifecycle while preserving canonical READY.
P1 corrected open-room edge provenance, but its numeric ranking did not show
predictive ordering on the 15 historical READY controls (`AUC-like < 0.5`).
Therefore P2 does **not** consume P1 score or tier.

P2 asks a different question:

> once a canonical READY trade already exists, does point-in-time structure
> justify a deeper target ladder and runner observation without mutating TP1?

## Inputs

Allowed target-depth inputs are available at the READY timestamp:

- canonical entry;
- canonical structural invalidation;
- canonical TP1;
- point-in-time support/resistance map;
- 15M ATR;
- continuation/leader evidence;
- canonical READY state.

P1 score/tier and all post-entry outcome fields are forbidden inputs.

## Target profile

```text
NORMAL        max 4 targets / 24h
CONTINUATION  max 6 targets / 72h
LEADER        max 10 targets / 168h
EXTREME       max 10 targets / 168h
```

`LEADER` and `EXTREME` require explicit durable leader evidence. Open room alone
does not create a leader classification.

Canonical TP1 is always target level 1 and cannot be replaced by a lower
structural level.

## Finite room vs open room

Finite room:

- targets after TP1 come only from active point-in-time resistance clusters;
- no synthetic measurement extension is added above the available structural
  map.

Open room:

- the absence of an active resistance is represented explicitly as
  `OPEN_ROOM_NO_ACTIVE_RESISTANCE`;
- continuation/leader profiles may receive deterministic ATR/risk-aware
  **measurement-only** extensions;
- those extensions do not claim that resistance is absent forever and do not
  change canonical execution.

Clustering threshold remains:

```text
max(0.35%, 0.5 × ATR15M%)
```

## Conservative replay

The forward 5M replay deliberately avoids intrabar hindsight:

1. the fill bar may establish a fill but its high/low cannot contribute TP/MFE
   evidence;
2. if a later candle touches the stop and a new target in the same candle, the
   event is `TARGET_STOP_SAME_BAR_AMBIGUOUS`;
3. the new target from that candle is not credited;
4. TP1 runner extension is measured only from the next bar after TP1;
5. final-target runner excess is measured only from bars after the final target
   is first confirmed.

## Runner eligibility

`runner.eligible_shadow=true` is an annotation only. It requires:

- canonical READY;
- CONTINUATION / LEADER / EXTREME profile;
- at least three target levels;
- open room, or a finite structural envelope extending at least 12% from entry.

It does not move the stop, alter allocations, or modify the executor.

## Historical P2 research gate

Before running the cohort, the research continuation gate is fixed as:

```text
READY_GENERATIONS >= 10
LADDER_VALID_COUNT == READY_GENERATIONS
CANONICAL_TP1_PRESERVED_COUNT == READY_GENERATIONS
P1_FIELD_USAGE_COUNT == 0
FRAME_ERROR_COUNT == 0
BASELINE_TP1_WINNERS >= 5
TP1_WINNER_TP2PLUS_RATE >= 50%
TP1_WINNER_TP3PLUS_RATE >= 25%
```

Passing this gate yields only:

```text
CONTINUE_P3_RUNNER_SHADOW
```

It is **not** authorization to alter production TP allocation or executor
behavior.

## Safety invariants

```text
CANONICAL_TP1_MUTATION=NO
CANONICAL_READY_MUTATION=NO
P1_RANKING_USED=NO
RISK_POLICY_CHANGE=NO
ROOM_POLICY_CHANGE=NO
TRIGGER_POLICY_CHANGE=NO
SMC_POLICY_CHANGE=NO
CHASE_POLICY_CHANGE=NO
EXECUTOR_CHANGE=NO
PRODUCTION_GATE_CHANGE=NO
```

Implementation:

```text
screener_v33/spot_v4/targets_v2.py
scripts/spot_v4_adaptive_target_runner_audit_p2_v2.py
```

The current v3.3.35 runtime and its acceptance evidence remain untouched.
