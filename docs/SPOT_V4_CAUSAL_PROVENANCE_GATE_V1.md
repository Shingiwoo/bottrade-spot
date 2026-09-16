# Spot V4 Causal Provenance Gate V1

## Purpose

P3 sits between the Strategy Matrix promotion arbitrator (P2) and 15M/1H Entry Timing + Entry Planner (P4). It is a fail-closed research gate. It does not create canonical READY and has no execution authority.

## Required causal sequence

```text
CHoCH
  < BOS
  <= ENTRY TRIGGER
  <= PROVENANCE DECISION
  <= GATE OBSERVATION
```

A P4 shadow route requires these native forward fields:

```text
first_choch_tf
first_choch_at
first_choch_price
first_bos_tf
first_bos_at
first_bos_price
entry_trigger_tf
entry_trigger_type
entry_trigger_at
```

Exact symbol + `detection_id` identity is required. Historical reconstruction and outcome feedback are forbidden.

## Upstream repair — Structure Provenance V1.1

The runtime audit on 2026-09-10 found that old `SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1` rows could report `structure_provenance_complete=true` while omitting `entry_trigger_at`; Macro Scalp rows also omitted `entry_trigger_type`.

V1.1 repairs only observability metadata:

- schema becomes `1.1.0`;
- optional explicit `entry_trigger_at` is supported;
- when no explicit trigger timestamp is supplied, the existing caller `decision_at` is frozen as `entry_trigger_at` because current producer callers invoke the serializer at the causal trigger/acceptance boundary;
- the fallback source is recorded as `DECISION_AT_CALLER_TRIGGER_BOUNDARY`;
- Macro Scalp without an explicit trigger type records `DECISION_TIME_CAUSAL_GEOMETRY_READY`;
- Continuation keeps its explicit `CLOSED_5M_BREAKOUT` type;
- explicit trigger timestamps after the decision or before BOS fail closed.

This is not a retrospective candle reconstruction and does not rewrite existing frozen signal files.

## Gate compatibility

P3 accepts provenance schemas `1.0.0` and `1.1.0`, but both must satisfy the same nine-field causal contract. Therefore legacy V1.0 rows without trigger timestamp/type remain rejected; compatibility does not weaken the gate.

## Safety invariants

```text
EXECUTION_EFFECT=NONE
READY_ALLOWED=false
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
SELECTION_USES_OUTCOME=NO
HISTORICAL_STRUCTURE_RECONSTRUCTION=NO
```

## Validation discipline

Before runtime deployment:

1. exact Git blob parity must be demonstrated on a temporary copy;
2. serializer causal assertions must pass;
3. P3 gate assertions must pass;
4. existing causal observability and entry-timing zero-fixture regression functions must pass through a serializer V1.1 overlay;
5. Macro Scalp adapter integration must preserve entry/invalid/targets while producing V1.1 provenance;
6. documentation sync must pass;
7. deployment must retain a receipt and backup.

Existing frozen paper signals are immutable and are not backfilled. P3 full completion requires a naturally produced forward V1.1 sample that passes the gate. Until then P4 remains shadow-gated and P9 remains blocked.

## Owner route continuity V1 — 2026-09-16

Owner Continuity V1.2 can preserve an immutable post-activation owner after the latest P2 snapshot no longer carries it. P3 previously consumed only the latest `arbitrator.routes`, which caused route starvation when P2 became empty even though valid owner-native provenance existed.

`SPOT_V4_P3_OWNER_ROUTE_CONTINUITY_V1` adds only a route-source adapter in the existing P3 compatibility entrypoint. Current P2 always has precedence; only exact post-activation frozen-owner registrations can supplement missing detections. Frozen-owner provenance must bind the same detection, symbol, cell, lane, strategy and owner-native producer, with CHoCH strictly after owner registration. The P3 causal validator, thresholds, P4 contract, READY/PAPER semantics and LIVE block are unchanged.

Canonical contract and pre-deploy evidence: `docs/SPOT_V4_P3_OWNER_ROUTE_CONTINUITY_V1.md`.
