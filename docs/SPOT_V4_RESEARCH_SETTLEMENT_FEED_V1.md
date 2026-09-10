# Spot V4 Research Settlement Feed V1

## Purpose

`SPOT_V4_RESEARCH_SETTLEMENT_FEED_V1` is the stable producer-owned post-entry outcome boundary for BOTTRADE-SPOT research signals. It is deliberately separate from `SPOT_V4_RESEARCH_SIGNAL_FEED_V2`, which remains pre-entry and outcome-free.

Stable public paths:

```text
/mnt/spot/research/contracts/spot_v4_research_signal_feed_v2.json       # pre-entry only
/mnt/spot/research/contracts/spot_v4_research_settlement_feed_v1.json   # post-entry finalized outcome only
```

BOTTRADE-EXECUTE must consume these contracts only. It must not parse `/home/coin_screener_v*/paper/frozen`, `/paper/settlements`, or other BS-internal runtime layout.

## Producer-side join

BS owns the internal join:

```text
paper/frozen/P4F-*.json
        +
paper/settlements/P4F-*.json
        |
        | snapshot_id + frozen source fingerprint
        v
SPOT_V4_RESEARCH_SETTLEMENT_ADAPTER_V1
        v
stable Settlement Feed V1
```

The public row reuses `source_signal_id`, `generation_id`, `source_snapshot_id`, `symbol`, and `signal_at` from the immutable pre-entry source. Settlement/frozen fingerprint mismatch fails closed.

## Publication rules

A row is public only when all are true:

- signal timestamp is at or after the frozen research cutover;
- frozen and settlement source contracts match the supported P4F contract;
- both artifacts declare `execution_effect=NONE`;
- settlement is `finalized=true` and `scored=true`;
- canonical resolution is resolved;
- canonical outcome is one of `TP1_FIRST` or `STOP_FIRST`;
- frozen source fingerprint matches the settlement provenance.

Pending/unresolved rows are excluded, not represented as final outcomes.

## Contract

Envelope:

```text
model=SPOT_V4_RESEARCH_SETTLEMENT_FEED_V1
schema_version=1.0.0
adapter_version=SPOT_V4_RESEARCH_SETTLEMENT_ADAPTER_V1
source_signal_feed_model=SPOT_V4_RESEARCH_SIGNAL_FEED_V2
execution_effect=NONE
canonical_execution_eligible=false
```

Each row contains bounded post-entry evidence required for research settlement and promotion:

- `settlement_id`
- `source_signal_id`
- `generation_id`
- `source_snapshot_id`
- `source_frozen_fingerprint`
- `source_settlement_fingerprint`
- `symbol`
- `signal_at`
- `evaluated_at`
- `resolved_at`
- `settlement_status=FINALIZED`
- `canonical_outcome`
- `outcome_class`
- `entry_filled`
- `entry_fill_price_proxy`
- `tp1_hit`
- `direct_sl`
- `reference_r`
- `gross_return_pct`
- `net_return_pct`
- `exit_price`
- `horizon_hours`
- `horizon_complete`
- `cohort_provenance`

For promotion compatibility, `TP1_FIRST -> TP1_PLUS` and canonical TP1 reward/risk becomes positive `reference_r`; `STOP_FIRST -> STOP_BEFORE_TP1` and `reference_r=-1.0`.

## Causal separation

The pre-entry V2 feed must never acquire settlement/outcome/MFE/MAE/terminal fields. The settlement V1 feed is a different post-entry plane and may only be joined downstream after the corresponding research signal has already been ingested and causally qualified.

## Version evolution

V1 is immutable for incompatible schema changes. A future incompatible outcome contract must be published as a new major version, dual-published first, then consumed by BE through a compatibility/canary migration. V1 retires last.

## Safety

```text
SIGNAL_FEED_V2_OUTCOME_LEAKAGE=NO
EXECUTION_EFFECT=NONE
CANONICAL_EXECUTION_ELIGIBLE=false
READY_MUTATION=NO
ORDER_MUTATION=NO
LIVE_ORDER_CHANGE=NO
FUTURES_CHANGE=NO
```
