# Spot V4 — Capital Rotation Candidate Detail V2 — 2026-10-06

Status: **SOURCE VALIDATED / SHADOW ONLY / PRODUCTION CUTOVER PENDING**

## Scope

This tranche reorganizes Candidate Detail around the operator questions defined by the Capital Rotation UI plan, without inventing unavailable producer data.

The detail card is split into:

```text
ROTATION CONTEXT
LIVE CONFIRMATION
STRUCTURE
DOWNSTREAM AUTHORITY
```

Fundamental Capital Attractor is intentionally not added here because its evidence producer/contract is not implemented yet.

## Rotation Context

Uses existing causal fields only:

- sector strength / sector state;
- sector member coverage;
- RS30 acceleration;
- existing 4x30D memory blocks;
- ROTATION_POTENTIAL / IGNITION_NOW evidence coverage.

## Live Confirmation

Uses existing live-context telemetry only:

- Live RS;
- rank velocity;
- volume acceleration;
- price persistence;
- OI reservoir;
- OI impulse;
- immediate buy flow;
- flow-present factor;
- Unified Sonar state;
- Micro Sonar state;
- Major-Mover state;
- context age.

Missing numeric evidence remains `—`, not zero or bearish/down.

## Structure

The existing producer does not currently expose a defensible live trigger price/current spot price/room distance in every candidate.

Therefore the UI exposes only existing fields:

- memory close;
- memory close source timestamp;
- base-structure score;
- structure-trigger score;
- trigger accepted;
- room score;
- downstream hint;
- live-context authority.

The historical `latest_close` field is explicitly labeled **Memory Close**, not Current Price.

## Downstream Authority

The UI keeps the sequence:

```text
Capital Rotation
↓
Fast Qualification
↓
Entry Decision
```

and preserves the boundary:

```text
ROTATION DETECTION != ENTRY AUTHORITY
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT = NONE
```

## Verification

```text
JS syntax                       = PASS
Targeted Detail/UI regression   = 20 PASS / 1 SKIP
Runtime preview                 = PASS
Full Capital Rotation regression= 102 PASS / 1 SKIP

Runtime sample:
symbol                          = GRTUSDT
sector                          = Infrastructure / Web3 Infra
memory_close                    = 0.02957
memory_close_source             = 2026-10-05T23:59:59.999000Z
live_rs                         = null
authority                       = NONE
```

## Deferred

Not implemented in this tranche:

- Fundamental Capital Attractor;
- synthetic current-price inference;
- invented trigger or room values;
- Historical Replay T0/outcome expansion;
- trading authority changes.
