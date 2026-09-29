# Spot V4 FAST Strength Minute Refresh V1

Status: **DEPLOYED / NATURAL RUNTIME PASS / NEXT BOTTLENECK = DECISION COVERAGE**

Date: 2026-09-29

## Scope

This repair fixes a verified cadence mismatch between FAST-strength ingress and the minute PAPER/Sonar chain.

The current production schedules were:

```text
Unified BS / FAST-strength ingress = every 5 minutes
Canonical PAPER consumer           = every 1 minute
FAST strength/decision freshness   = 120 seconds
```

A five-minute producer cadence cannot reliably satisfy a 120-second consumer freshness contract.

## Runtime evidence

At 2026-09-29 around 09:50–09:54 UTC, BIOUSDT produced a concrete false-negative sequence.

At 09:50 and 09:51:

```text
Sonar action               = DIRECT_ENTRY
actionable                 = true
immediate flow             = PASS
relative strength          = STRONG
FAST episode identity      = exact match
FAST-strength snapshot age = 31s / 92s
```

The row was still suppressed at those moments by the existing current-leader predicate because the decision lane was SECOND_LEG.

At 09:52 the same candidate changed to the fully recognized strength form:

```text
decision lane              = FRESH
Sonar action               = DIRECT_ENTRY
actionable                 = true
immediate flow             = PASS
relative strength          = STRONG
strength discovery         = FRESH_MICRO_EARLY_ARMED
FAST episode identity      = exact match
```

At that point the only admission blocker was:

```text
FAST_STRENGTH_INGRESS_SNAPSHOT_STALE
snapshot age = ~150 seconds
freshness max = 120 seconds
```

At 09:53 the age reached ~210 seconds and the same stale-strength blocker remained.

This is direct evidence that cadence/freshness synchronization can suppress an otherwise admission-valid FAST candidate.

## Repair

The canonical minute PAPER runner now refreshes the existing observational:

```text
spot_v4_fast_strength_ingress_v1.py
```

after the minute Micro Sonar refresh and before Sonar Fast Qualification.

Resulting minute-sidecar order:

```text
PAPER consumes prior-cycle evidence
        ↓
Micro Sonar refresh
        ↓
FAST Strength Ingress refresh   NEW MINUTE CADENCE
        ↓
Major Mover context/precursor
        ↓
Sonar Fast Qualification
        ↓
Sonar Entry Decision
        ↓
next PAPER cycle consumes the matched fresh evidence
```

The primary cycle intentionally continues to consume the prior minute's evidence. This preserves the existing causal one-cycle boundary.

## What does not change

```text
FAST freshness TTL             = 120 seconds (UNCHANGED)
Sonar MAX_SYMBOLS_PER_CYCLE    = 6 (UNCHANGED)
pending allocation             = 2 pending + 3 hot + 1 fairness
Sonar actionable actions       = DIRECT_ENTRY / BREAKOUT_CONFIRMATION
RS threshold                   = unchanged
flow threshold                 = unchanged
anti-chase                     = unchanged
resistance authority           = unchanged
Strength-First predicate       = unchanged
Canonical READY owner          = unchanged
MEDIUM / SWING                 = unchanged
BE / LIVE                      = unchanged
```

This repair does not promote Top Gainer directly to PAPER and does not loosen Market Mover admission.

## Relation to Lane Capture Objectives V2

The repair is consistent with `docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md`:

- FAST objective remains approximately +4% to +10% in about 2–12h;
- Market Mover remains candidate-priority/context, not automatic entry;
- current structure, RS, flow, anti-chase, room, and exact identity remain required.

## Binance scope

Official Binance Spot API changelog was rechecked. Current Spot changelog is last updated 2026-07-27. This repair changes no Binance endpoint, request weight, order behavior, signing, or live execution.

## Validation

Exact branch predeploy validation:

```text
py_compile             = PASS
targeted direct tests  = 72/72 PASS
```

New tests prove:

- minute FAST-strength refresh occurs after Micro Sonar and before Sonar Fast Qualification;
- the refresh is observational and next-cycle only;
- freshness remains 120 seconds;
- Sonar capacity remains six.

## Runtime acceptance

After exact-SHA deploy, observe at least two natural PAPER cycles.

Required:

```text
FAST_STRENGTH_MINUTE_SIDECAR = PASS
FAST-strength age at next PAPER < 120s
no FAST_STRENGTH_INGRESS_SNAPSHOT_STALE for otherwise-fresh rows
Sonar selected_count <= 6
lifecycle_error_count = 0
no MEDIUM/SWING/BE/LIVE mutation
```

A new FAST signal is not required for acceptance; quality predicates may still correctly return WAIT/BLOCK.


## Runtime closeout

PR #494 was merged and deployed from exact SHA:

```text
DEPLOY_SHA                    = aad7cb740402b0dc712de81996ad555fe1ea9df8
runtime blob parity           = 1/1 PASS
service restart               = NO
```

Natural acceptance proved the intended one-cycle cadence:

```text
cycle 1 PAPER                 = 2026-09-29T10:03:48.437614Z
minute FAST-strength refresh  = 2026-09-29T10:03:49.044347Z

cycle 2 PAPER                 = 2026-09-29T10:04:48.416776Z
consumed FAST-strength        = 2026-09-29T10:03:56.095922Z
approx strength age           = 52s
```

Latest verification:

```text
PAPER cycle                   = 2026-09-29T10:05:48.937045Z
FAST-strength snapshot age    = 35.39s
FAST_STRENGTH_*_STALE rejects = 0
lifecycle_error_count         = 0
```

Therefore the 5-minute-producer / 120-second-freshness contradiction is closed.

### Bottleneck exposed after cadence repair

Once FAST-strength freshness was no longer suppressing the active population:

```text
active coverage denominator   = 11
active decision covered       = 2
active decision missing       = 9
active coverage               = 18.18%
pending decision symbols      = 9
```

The pending symbols at that snapshot were:

```text
GALAUSDT
NMRUSDT
JUVUSDT
SYRUPUSDT
ALGOUSDT
RAYUSDT
RUNEUSDT
NIGHTUSDT
BIOUSDT
```

This means the immediate next bottleneck is decision coverage / quality resolution, not stale FAST-strength evidence.

No Sonar capacity or quality threshold was changed in this repair.
