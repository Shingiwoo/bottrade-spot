# Spot V4 FAST Strength Ingress + Resistance Authority V1

Status: **IMPLEMENTED / PRE-CUTOVER VALIDATION**

Date: 2026-09-28

## Problem closed

The first FAST Strength-First PAPER cutover enforced Sonar quality at the final
Signal Dev gate, but current-strength discovery and Canonical READY were still
two partially disjoint populations.

Observed production-PAPER evidence before this patch:

```text
FAST gate events                  = 2693
gate admitted                     = 0
legacy_would_admit                = 2693
SONAR_DECISION_MISSING            = 2553
```

A concrete JST episode reached `DIRECT_ENTRY` in Sonar but had no new
post-activation Canonical READY. Conversely MARSCOIN was a current leader with
strong RS/flow evidence but was blocked by a just-created zero-touch resistance
pivot.

## Architecture

```text
Market Movers + Micro Sonar + Unified Attention + Major-Mover
                         |
                         v
             FAST_STRENGTH_INGRESS_V1
                         |
             fresh/rearmed opportunity episode
                         |
                         v
           SPOT_V4_UNIFIED_OPPORTUNITY_V1
                         |
             existing canonical planning chain
                         |
                         v
             immutable Canonical READY
                         |
                 Sonar Entry Decision
                         |
             FAST Strength-First gate
                         |
                    PAPER only
```

`FAST_STRENGTH_INGRESS_V1` has **no READY or execution authority**. It may
open/rearm a FAST opportunity episode; all entry, invalidation, target, READY
and PAPER ownership remains in the existing canonical chain.

## Source freshness

Ingress may use evidence only while the original source is fresh:

- Unified Attention Sonar: max 10 minutes;
- Micro Sonar: max 3 minutes;
- Fresh Rotation / Market Movers: max 30 minutes.

A stale source cannot mint a fresh FAST-strength episode.

## Lane isolation

Any opportunity carrying `FAST_STRENGTH` provenance is restricted to
reviewable `FAST_*` Strategy Matrix cells at Phase-6 evidence ownership.
It cannot silently promote a MEDIUM or SWING owner.

## Sonar qualification priority

The bounded Fast Qualification scheduler remains six symbols per cycle with
four hot slots and two fairness slots. Active FAST-strength ingress becomes an
additional priority feature; it does not remove the bound and does not create
entry authority by itself.

## FAST resistance authority

Global support/resistance semantics are not weakened. FAST adds a local
authority classification:

```text
NO_ACTIVE_RESISTANCE
SOFT_BLOCK_FRESH_ZONE
BREAKOUT_ACCEPTED
HARD_BLOCK_MATURE_RESISTANCE
```

A fresh resistance zone may be `BREAKOUT_ACCEPTED` only when it has no causal
touch/retest history and the live breakout already has accepted 15M structure,
5M execution, RS STRONG, immediate-flow PASS, non-chase state and no failed
reclaim. Mature/retested resistance remains a hard `WAIT_RECLAIM` blocker.

## MARS / JST forensic fixtures

MARS forward episode at ~0.1368:

```text
decision lane       = SECOND_LEG
RS verdict          = STRONG
RS 1H vs BTC        ~ +9.61 pp
RS slope 1H         ~ +10.47 pp
15M volume ratio    ~ 9.23x
flow                = PASS
EMA13 acceptance    = YES
micro HL            = YES
fresh resistance    = duration 0 / touches 0 / retest false
old action          = WAIT_RECLAIM
forward outcome     = +3% ~5.2m / +5% ~12.9m / +8% ~15m / +10% ~20m
```

The resistance self-block is therefore a false-negative fixture. This patch
does **not** hard-code MARS prices and does not remove the structural-risk or
anti-chase guards.

JST remains a false-positive outcome fixture for Strength-First evaluation:
its Sonar `DIRECT_ENTRY` episode produced only ~+0.87% MFE over 180 minutes.
No JST-specific rejection rule is introduced.

## Pre-cutover validation

```text
affected pytest surface           = 104/104 PASS
Phase9C consumer direct harness   = 4/4 PASS
Phase9C discovery direct harness  = 6/6 PASS
Canonical Signal Dev harness      = 18/18 PASS

live read-only/temp-state smoke:
FAST strength active episodes     = 23
MARS ingress                      = YES
MARS Unified Opportunity          = FAST_STRENGTH_ONLY
Sonar Fast selected               = 6
MARS Sonar hot-slot rank          = #1
current MARS action               = WAIT_RECLAIM
current MARS resistance           = MATURE hard block
current MARS RS                   = NEUTRAL
MARS FAST episode stability       = PASS
MARS Unified Opportunity stability= PASS
second-cycle new UO episodes      = 0
```

The current MARS snapshot staying `WAIT_RECLAIM` is expected: the historical
false-negative was the earlier ignition window, not the already-developed move.

## Safety

```text
MEDIUM_CHANGE      = NO
SWING_CHANGE       = NO
BE_CHANGE          = NO
LIVE_ORDER_CHANGE  = NO
DIRECT_READY_BYPASS= NO
ANTI_CHASE_REMOVED = NO
```


## Production-PAPER bounded-ingress hardening

The first production-PAPER natural cycle after cutover produced 30 active
FAST-strength episodes. A later natural cycle produced 65 active rows, opening
52 and closing 17 strength episodes, with Unified Opportunity union reaching
121. This exposed that single-family Sonar or Micro observer states were too
broad for canonical-ingress authority.

The ingress rule is therefore tightened before final closeout:

```text
MAJOR_MOVER_PRECURSOR:
  active Major-Mover precursor

MARKET_MOVER_CONFIRMED:
  Top-10 mover
  + (Micro EARLY_ARMED OR Sonar current-strength OR Micro 5M persistence)

MICRO_SONAR_CONFIRMED:
  Micro EARLY_ARMED
  + Sonar current-strength
```

Plain Sonar-only, plain Micro-only and plain Top-Gainer-only rows remain
observable but do not mint/rearm Unified Opportunity identities.

A live temp-state smoke against the post-cycle sources reduced active ingress
from the over-broad 65-row natural snapshot to 11 rows:

```text
MARKET_MOVER_CONFIRMED = 9
MICRO_SONAR_CONFIRMED   = 2
TOTAL                   = 11
```

This is not a hard quota; the count may vary with market conditions.
