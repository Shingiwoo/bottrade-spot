# SPOT V4 Generation-Anchored Invalidation Forensic V1

## Status

```text
STATUS                  = ACTIVE SHADOW / RESEARCH
MODEL                   = SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1
EXECUTION_EFFECT        = NONE
STRATEGY_CHANGE         = NO
COHORT_RESET            = NO
LIVE_ORDER_CHANGE       = NO
PRODUCTION_GATE_CHANGE  = NO
```

The active strategy remains `4.0.0-rc1-paper` on runtime patch `4.0.0-rc1.1-paper`.

## Why this forensic exists

RC2 timing replay V1 and multi-generation replay V2 established two separate facts:

1. lower-timeframe timing can improve some signals, but it did not repair the two original `STOP_FIRST -> original TP1 later` controls;
2. those two controls are not equivalent.

The SNDK control showed an RC1 invalidation above its fresh breakout/reclaim floor, while same-generation point-in-time support geometry existed materially lower. ROBO, by contrast, already had an invalidation below both the same-generation breakout and higher-low region; widening that stop is not automatically justified.

Therefore `STOP_FIRST -> original TP1 later` is no longer treated as one undifferentiated stop/timing defect class.

## Point-in-time invalidation rule under test

For each frozen RC1 signal the forensic selects, without outcome input:

```text
latest mature structural generation before RC1 READY
        ↓
latest mature support geometry from that same generation
that existed before RC1 READY
```

A stop is classified as compressed when the frozen RC1 invalidation is above the generation breakout/reclaim floor, or when it remains materially tighter than the same-generation support invalidation while not sitting below the higher-low structure.

A replacement invalidation is considered only when point-in-time generation support already exists:

```text
replacement_invalid = min(
    baseline_invalid,
    same_generation_support_invalid,
)
```

This construction can only preserve or widen the stop. It never tightens the frozen stop.

## Safety boundary

The research does not widen stops unconditionally.

The counterfactual plan preserves:

```text
baseline RC1 entry
baseline RC1 canonical TP1
```

and requires the replacement invalidation to remain within the most conservative existing Main-mode risk cap found in current config. No room, risk, RR, SMC, anti-chase or live-order threshold is relaxed.

If same-generation point-in-time support geometry is absent, the forensic does **not** synthesize a wider stop from hindsight.

## Ordered replay

When a compressed stop has valid same-generation support and passes the conservative risk cap, the tool replays:

```text
same RC1 READY timestamp
same RC1 entry / entry zone
same RC1 canonical TP1
replacement generation-anchored invalidation
```

using the repository's existing ordered replay with aggregate-trade disambiguation when TP1 and stop occur in the same candle.

The ordered replay dependency is loaded directly from `scripts/spot_continuation_rearm_research_v3.py`. The forensic must not depend on a transitive `v6_r4.v3` attribute because V6 R4 exposes its attribution module as `r3`, not `v3`. This direct-loader contract is covered by regression testing so import/collection failure cannot silently recur.

A compressed-stop repair is confirmed only when this ex-ante stop construction changes the ordered result to `TP1_FIRST`.

## Structural stop / rearm classifier

The old V1 bucket:

```text
STOP_FIRST + original TP1 later
→ REPAIR_LATE_OR_TIGHT_EXECUTION
```

is refined as follows:

```text
RC1 TP1_FIRST
→ PRESERVE_RC1_WINNER

STOP_FIRST
+ compressed invalidation
+ generation-anchored replay = TP1_FIRST
→ TIGHT_EXECUTION_REPAIR_CONFIRMED

STOP_FIRST
+ invalidation already below structural generation floor
+ original TP1 later
+ fresh mature structural generation after STOP
→ VALID_STRUCTURAL_STOP_THEN_REARM

STOP_FIRST
+ structurally anchored stop
+ later recovery but no fresh mature generation evidence
→ STRUCTURAL_STOP_RECOVERY_UNRESOLVED

open / unresolved
→ OPEN_OR_UNRESOLVED_NO_DECISION
```

The lifecycle label is retrospective analysis only. It is not a READY gate and cannot use future outcome to alter historical decision ownership.

## Post-stop rearm evidence

For stopped signals, the forensic redetects raw 5m/15m structural generations after the canonical stop event. A post-stop generation counts only when:

```text
higher_low = true
higher_low_confirmed_at <= trigger_at
stop_at < trigger_at <= observed_until
```

This allows the research to distinguish a stop that genuinely invalidated one generation from a stop that merely sat inside the normal retest zone of the same generation.

## Promotion boundary

This branch does not perform an RC2 cutover.

A successor PAPER correction can be prepared only if the replay shows:

```text
WINNER_REGRESSION_STOP_COUNT = 0
```

and demonstrates at least one real compressed-stop repair using point-in-time same-generation support without relaxing the existing risk cap.

A valid structural stop followed by a later fresh generation must remain a stop plus rearm; it must not be rewritten into an artificially wider first trade solely because price eventually recovered.

Live-money execution remains blocked regardless of the forensic result.