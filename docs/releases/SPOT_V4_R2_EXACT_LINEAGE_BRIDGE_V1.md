# Spot V4 R2 Exact Lineage Bridge V1

Date: 2026-09-28

Status: **ACTIVE_FORWARD_SHADOW_CHAIN_ACCUMULATION**

## Purpose

R2 carries the preserved R1 Strategy origin through exact identity lineage without mutating canonical Strategy or READY authority.

```text
origin_event_id
→ opportunity_id
→ generation_id
→ market_context_id
→ entry_plan_id
→ signal_id
```

The implementation is fail-closed. Missing exact proof remains WAIT; symbol-only or retrospective nearest-event joins are forbidden.

## Accepted implementation

```text
PR #456
merge/deploy SHA = f69fa37bfdc05d8441d5c8768e3c04d5c58cee27
script SHA256 = ea156a6a6359f9aeda087ab202f4e9ad6a6fe9a5ce87b7e90ace7210a831feec
runtime hash parity = PASS
```

Runtime:

```text
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_r2_exact_lineage_bridge_v1.py
```

State:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_r2_exact_lineage_bridge_v1
```

Receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_r2_exact_lineage_bridge_v1/R2_DEPLOYMENT_RECEIPT.txt
```

## Exact opportunity proof

R2 does not bind on symbol alone. An origin may bind an opportunity only when the Unified Opportunity source provenance contains the same:

```text
source = FRESH_ROTATION
symbol
source observed_at = origin_strategy_first_seen_at
```

Once proven, the `origin_event_id -> opportunity_id` edge is persisted immutably so a later Fresh Rotation snapshot does not erase the accepted exact edge.

## Generation-instance proof

Runtime evidence exposed an important hazard: `generation_id` is deterministic from opportunity + sequence and can reappear after lifecycle reset. For one current pair:

```text
opportunity = UO-7a102205759a36e48232
generation  = UG-09b3ba39156bba812c1b
matching generation events = 11
```

Therefore R2 does not treat `generation_id` alone as sufficient identity. It requires:

```text
generation_instance_id = hash(opportunity_id + generation_id + generation_started_at)
```

A generation beginning before the Strategy origin cannot be attached retrospectively. A READY signal whose decision precedes the exact generation instance is rejected even if opportunity_id + generation_id match.

## Market context / Entry identity

Current Unified BS uses native `entry_policy_id` in the Phase-5 / canonical Entry path. The canonical repair plan uses the generic name `entry_plan_id`.

R2 therefore records both semantics explicitly:

```text
entry_plan_id = current native entry_policy_id
entry_plan_native_field = entry_policy_id
entry_plan_identity_alias = true
```

This is an explicit schema alias, not a hidden rename.

Market context must match the exact qualification path by `market_context_id` before the current phase chain is considered exact.

## READY research annotation sidecar

When a future exact chain reaches READY, R2 writes a separate research sidecar keyed by immutable signal identity. It may expose:

```text
origin_strategy_matches
origin_primary_strategy = null
origin_primary_strategy_status = DEFERRED_TO_R3_STRATEGY_OWNER_V2
origin_first_seen_at
entry_state_strategy
entry_state_observed_at
```

R2 does not select the Strategy owner. That belongs to R3.

## Validation

```text
focused R2/R1/Strategy provenance suite = 48 / 48 PASS
broader Unified Generation/Entry/Qualification/READY suite = 95 PASS
pre-existing baseline failure = 1
```

The one failure is:

```text
Canonical READY runner test fixture lacks args.consumer_state
```

It reproduces unchanged on exact pre-R2 main:

```text
37ff179994973264b3dcb550b20a488f4b78d957
```

Therefore it is not an R2 regression.

## First live cycle

```text
origin events = 7
exact opportunity bound = 2
exact generation instance bound = 0
READY exact lineage = 0

WAIT_EXACT_OPPORTUNITY = 5
WAIT_POST_ORIGIN_GENERATION = 2
```

The zero generation/READY count is deliberate fail-closed behavior: the two exactly bound opportunities had generation instances that started before their R1 origin event. R2 refuses to back-attach them. The active forward shadow waits for a post-origin generation instance.

## Binance API compatibility check

R2 itself does not introduce a new Binance endpoint or market-data fetch. Official Binance Spot documentation still defines kline identity by open time and exposes an explicit close time; the existing closed-bar causal boundary remains unchanged. R2 reads persisted BS artifacts only and therefore does not change exchange/API semantics.

## Safety

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
SYMBOL_ONLY_JOIN=false
RETROSPECTIVE_NEAREST_EVENT_JOIN=false
FUTURE_SOURCE_READ=false
OUTCOME_SOURCE_READ=false
PRODUCTION_MUTATION=false
STRATEGY_MUTATION=false
PROFILE_MUTATION=false
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
SERVICE_RESTART=false
```

## Next exact task

```text
R3_STRATEGY_OWNER_V2
DESIGN_AND_REPLAY_R3_STRATEGY_OWNER_V2_NO_PRODUCTION_MUTATION
```

R3 may use only causal preserved-origin evidence: evidence strength, lane compatibility, family compatibility, first-seen chronology, pattern completeness, selection-overlay pass, and evidence completeness/confidence. Future MFE, TP/SL outcomes, post-decision movement, and outcome labels remain forbidden.
