# Spot V4 — TLM Equal-Time Provenance Tie Fix V1

Date: 2026-09-17  
Status: source candidate / forward-safe hotfix  
Execution effect: `NONE`

## Problem

`TLMUSDT` reached P3/P4 but Entry Plan Quality V1 marked the route `UNSAFE_SOURCE / FIRST_BOS_NOT_15M`. Forensic inspection showed this was not a missing 15M BOS. The frozen provenance contained a valid 15M setup BOS and a 5M execution BOS at the exact same timestamp. The generic serializer selected the 5M event because equal timestamps inherited channel-list order.

The final active contract is still:

```text
15M structure owner
→ 5M execution refinement
→ 1H secondary context
```

## Repair

The provenance serializer gains an optional `first_event_tie_preferred_channel`. Its default is `None`, preserving existing behavior. The native strategy-owner producer opts into `setup_structure`; therefore only an exact timestamp tie prefers the 15M structural owner. Earlier events still win normally.

Frozen historical signals remain immutable. Entry Plan Quality V1 contains a compatibility resolver limited to legacy equal-time ties. It accepts a 15M owner only when all of these match the stored top-level BOS exactly:

- event timestamp;
- broken level;
- confirmation price.

If any item differs, the route remains `FIRST_BOS_NOT_15M`. No historical signal/provenance file is rewritten.

## TLM forensic result

Before:

```text
stored first_bos_tf = 5m
integrity = FAIL
FIRST_BOS_NOT_15M
```

Candidate replay:

```text
stored_first_bos_tf = 5m
effective_first_bos_tf = 15m
provenance_owner_resolution = LEGACY_EQUAL_TIMESTAMP_SETUP_15M_TIE
integrity = PASS
same_generation_action = BASELINE_PLAN_UNCHANGED
```

This repair does not create a new entry, change the existing planner, or retroactively qualify TLM.

## Safety

```text
STRATEGY_MUTATION=NO
ROOM_POLICY_CHANGE=NO
RISK_POLICY_CHANGE=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_MUTATION=NO
BE_AUTHORITY_CHANGE=NO
HISTORICAL_SIGNAL_REWRITE=NO
```

The fresh-episode semantic mismatch found while reviewing ONE/AVA/MARSCOIN/SAGA is deliberately **out of scope** for this hotfix and must be handled as a separate phase.

## Source validation

Focused + related regression suite: `55 passed`. Python compile and `git diff --check` must pass before commit/PR.

