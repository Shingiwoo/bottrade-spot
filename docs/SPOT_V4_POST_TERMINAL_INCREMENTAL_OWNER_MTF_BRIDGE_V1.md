# SPOT V4 Post-Terminal Incremental Owner MTF Bridge V1

## Status

```text
STATUS                  = HOLD / NOT PROMOTED
DOC_IMPACT              = MATERIAL
BASE_SHA                = f3ba5a8456bb
ACTIVE_RUNTIME          = /home/coin_screener_v4_0_0_rc1_1
ACTIVE_OWNER_MODE       = FULL_SELECTED_UNIVERSE
LIVE_ORDER_CHANGE       = NO
GLOBAL_ROOM_CHANGE      = NO
SMC_RELAXATION          = NO
RISK_RELAXATION         = NO
STOP_RELAXATION         = NO
ANTI_CHASE_RELAXATION   = NO
```

## Defect

The active RC1.1 PAPER runtime uses the Phase-D incremental generation owner in `FULL_SELECTED_UNIVERSE` mode. The legacy rearm owner already applies `SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1` before `SPOT_V4_GENERATION_REARM_V2`, but the incremental owner path did not.

This created an ownership-parity defect:

```text
legacy rearm owner
  evaluate generation
  -> MTF trigger/target-aware requalification
  -> Generation Rearm V2 final gates

incremental PAPER owner (before this repair)
  evaluate generation
  -> Generation Rearm V2 final gates
  -> MTF bridge skipped
```

As a result, a symbol could have fresh post-terminal generations and active MTF entry evidence while the active owner continued to classify the generation with pre-bridge trigger/geometry state.

## LSK forensic control

`LSKUSDT` is the motivating regression fixture, not an outcome-selection rule.

The original PAPER signal had:

```text
signal_id = MSP-7e3f8ec2c29f2009dec581f8
entry     = 0.109
invalid   = 0.1085548
status    = INVALID / CLOSED
```

Runtime evidence later showed many distinct LSK generations after the terminal signal. The current incremental checkpoint contained 38 finalized detections and a latest generation still classified `V4_BLOCKED_CURRENT_GENERATION`. Therefore the failure was not absence of discovery or generation creation; the active owner was repeatedly evaluating fresh generations without the already-deployed MTF requalification bridge.

Historical price appreciation after the miss is used only to prioritize the defect. It is not used by the decision function and is not evidence of forward edge.

## Repair

`incremental_generation_paper_owner_runtime_v1.py` now loads the same bounded `MTF_LIFECYCLE_V2` ENTRY_CANDIDATE state used by the legacy rearm owner and applies `MTF_ENTRY_REQUALIFICATION_BRIDGE_V1` inside the owner evaluation wrapper before Generation Rearm V2 consumes the evaluated generation.

The ordering becomes:

```text
fresh generation
-> canonical generation evaluation
-> optional active MTF ENTRY_CANDIDATE match
-> causal trigger requalification
-> MTF target-aware 2R geometry recomputation when eligible
-> Generation Rearm V2
-> support / maturity / risk / stop / SMC / freshness / anti-chase / CVD gates
-> V4_SHADOW_READY only if every final gate passes
-> existing PAPER canonical owner/freeze path
```

The bridge cannot directly create READY. It may only update the same fields already authorized in the legacy MTF bridge. Generation Rearm V2 remains the final qualification gate.

## Identity and post-terminal semantics

The repair preserves:

```text
lineage_id
  -> generation_id
     -> plan_snapshot_id
        -> signal_id
```

A terminal generation does not make a lineage permanently terminal. A later fresh generation may be evaluated independently, but it must use current-generation trigger, support, invalidation, room/RR and confirmation evidence.

The LSK regression explicitly verifies that a fresh generation does not reuse the original `0.1085548` invalidation.

## Safety invariants

The repair does not:

- remove one-symbol/one-active-owner protection;
- create a duplicate signal from the same generation;
- reuse an old signal ID or stop;
- relax SMC;
- relax support maturity;
- relax mode risk caps;
- relax stop safety;
- relax freshness;
- relax anti-chase;
- change the non-MTF global fixed-room policy;
- place or enable Binance live orders.

Target-aware room remains MTF-only. A non-room failure such as `SMC_DIRECTION_NOT_CONFIRMED` is preserved and prevents strategy-ready qualification.

## Regression evidence

Pre-change targeted baseline:

```text
26 passed
```

After source repair and LSK regression fixture:

```text
28 passed
```

The added controls cover:

1. post-terminal LSK fresh generation can consume valid MTF target-aware geometry;
2. old LSK stop is not reused;
3. new generation ID is independently eligible under Generation Rearm V2;
4. non-room safety failures remain blocking.

This is software regression evidence only. It is not a WR/PF promotion claim.

## Deployment boundary

This document records the source repair before deployment. Deployment is allowed only after:

1. broader owner/bridge regressions pass;
2. documentation sync passes;
3. exact source SHA is committed and reviewed;
4. frozen runtime deployment uses that exact SHA;
5. runtime hash parity passes;
6. a deployment receipt records PAPER-only ownership and `LIVE_ORDER_CHANGE=NO`;
7. at least one autonomous cycle confirms the incremental owner reports its own `mtf_entry_bridge` telemetry without errors.

Until those conditions are met, status remains `HOLD / NOT PROMOTED`.
