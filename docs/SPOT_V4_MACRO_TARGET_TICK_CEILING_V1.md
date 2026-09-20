# Spot V4 — Macro Target Tick Ceiling V1

Status: **IMPLEMENTED / HISTORICAL RECONCILIATION PASS / DEPLOY PENDING**

Date: 2026-09-20

Base:

```text
main@4a58292bd90bf471a687448506d5995e8a3ceca4
```

## Problem

P2 V3.2 found:

```text
MACRO_SCALP_V1 owner plans = 209
TARGET_GEOMETRY_DEFECT     = 206
```

The defect was decomposed by execution-policy version:

```text
policy 1.0.0 = 43 legacy rows
policy 2.0.0 = 3 transitional rows
policy 2.1.0 = 163 current-policy rows
```

The 206 V3.2 target defects reconcile exactly as:

```text
43  policy-1.0 legacy raw target mismatch
3   policy-2.0 raw target mismatch
160 policy-2.1 tick-floor normalization mismatch
---
206
```

## Root cause

Current policy 2.1 already constructs raw Macro TP1 as:

```text
required_edge = max(4%, 2R)
```

All 163 frozen policy-2.1 raw plans satisfy that contract.

The adapter then normalized the canonical TP1 with the generic LONG target rule:

```text
TARGET -> ROUND_FLOOR
```

For a minimum target this is semantically wrong. Flooring a valid 4% raw target
can move the exchange-grid price below the already-approved minimum edge.

Frozen evidence:

```text
current policy rows          = 163
raw contract PASS            = 163/163
TARGET_FLOOR contract PASS   =   3/163
TP1_MIN_CEIL contract PASS   = 163/163

entry unchanged              = 163/163
stop unchanged               = 163/163
target delta <= 1 tick       = 163/163
```

The maximum observed correction was one tick, equal to about 0.335571% of entry
for the coarsest low-priced fixture.

## Binance contract

Binance Spot `PRICE_FILTER` requires order prices to be valid on the symbol's
`tickSize` grid. It does not prescribe application-side floor rounding for a
SELL target.

Therefore two separate requirements apply:

```text
exchange validity:
  target lies on tick grid

BS target integrity:
  canonical minimum TP1 does not fall below the approved minimum edge
```

## Repair

Only the Macro canonical minimum TP1 changes normalization role:

```text
ENTRY          -> nearest tick
STOP           -> floor tick
TP1 minimum    -> ceil tick
later targets  -> floor tick
```

The new role is:

```text
TARGET_MINIMUM
→ ROUND_CEILING
```

This preserves a one-sided lower-bound contract.

The raw policy remains unchanged:

```text
min TP1 edge = 4%
min RR       = 2R
max risk     = 2%
room distance = observational
inside active resistance = hard block
```

A one-tick exchange-grid overshoot above the raw 4% construction is allowed
because the 4% value is a minimum tradable edge and later targets may already
be higher. This does not relax entry, risk, stop, anti-chase or resistance
semantics.

## Version reconciliation

The active policy source already declared:

```text
policy_version   = 2.1.0
strategy_version = 1.2.1-paper
```

but the Strategy Registry and adapter emitted `1.2.0-paper`.

This repair aligns future signals to:

```text
MACRO_SCALP_V1@1.2.1-paper
```

Dedup remains safe because the immutable store deduplicates on:

```text
strategy_id | symbol | source_identity
```

not strategy version.

Therefore a version bump cannot republish an old `detection_id` as a new signal.

## Historical immutability

No historical signal is rewritten.

```text
policy 1.0.0 rows = 43
policy 2.0.0 rows = 3
legacy rows total = 46
```

Those rows remain historical evidence under their original contracts.

The repair scope is:

```text
FUTURE_MACRO_SCALP_POLICY_2_1_SIGNAL_FORMATION_ONLY
```

## Research evidence

Artifact:

```text
research/fixtures/spot_v4_macro_target_geometry_reconciliation_v1.json
```

Dataset SHA:

```text
3f8c36ec7854f4e89d21d4394cd8bc1713ed5efa82b665aa7dcb1b042030426b
```

Fixture SHA before closeout:

```text
5a19d4170e9fb33442014a7e98bdeedad899ee82974753ffb6ba4f7c27f2877b
```

## Validation before merge

Targeted suite:

```text
43/43 PASS
```

Broad related regression:

```text
113/113 PASS
```

The broad suite covers MSP lifecycle, Macro qualification, TP1/room decoupling,
dynamic target ladder, crypto-only notification guard, SOP Analysis Packet,
V3.1 causal freeze, V3.2 failure decomposition and global full-plan audit.

## Safety boundary

```text
CONTINUATION_V4_CHANGE       = NO
ENTRY_CHANGE                 = NO
STOP_CHANGE                  = NO
RISK_CAP_CHANGE              = NO
ROOM_POLICY_CHANGE           = NO
ANTI_CHASE_CHANGE            = NO
PROFILE_CHANGE               = NO
HISTORICAL_SIGNAL_REWRITE    = NO
BE_CHANGE                    = NO
LIVE_ORDER_CHANGE            = NO
```

Runtime deployment is not claimed by this document until merged-main bytes are
deployed and verified.
