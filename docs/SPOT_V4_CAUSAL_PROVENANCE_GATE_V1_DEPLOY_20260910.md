# Spot V4 P3 Causal Provenance Gate V1 — Deployment 2026-09-10

## Status

```text
FINAL_STATUS=DEPLOYED_P3_REPAIR_FORWARD_ACCEPTANCE_PENDING
```

The upstream provenance repair and P3 gate are deployed as observability/research-only changes. Existing frozen signal files were not backfilled.

## Exact source/runtime parity

```text
DEPLOY_SOURCE_HEAD=03b432d803d7e7137ce77cab25b878c37a486b3b
SERIALIZER_GIT_BLOB=946436bb75b9ea80a6f6bef6605d122d3ac32d50
SERIALIZER_SHA256=f145a254199da36ff7bbdee4fd94a98a026209663aec62c7f1f339b181067509
GATE_GIT_BLOB=3f3d50fb7b2d1bb48f545e1f0744012332b09531
GATE_SHA256=c91b9b6f71d6d340169a89e4728bb84ec7c73ffee3012150d4aafc107b903dd2
GIT_RUNTIME_BLOB_PARITY=PASS
```

## Runtime repair

`SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1` now emits schema `1.1.0`. The trigger metadata contract is:

```text
entry_trigger_tf
entry_trigger_type
entry_trigger_at
entry_trigger_at_source
```

If a producer supplies an explicit trigger timestamp, its source is `EXPLICIT_ENTRY_TRIGGER_AT`. Otherwise the already-causal caller decision/acceptance boundary is frozen as `DECISION_AT_CALLER_TRIGGER_BOUNDARY`; no future candle or outcome is consulted.

P3 accepts provenance schemas `1.0.0` and `1.1.0`, while requiring the same nine causal fields for either version. Legacy rows without trigger timestamp/type remain rejected.

## Validation

```text
TARGETED_ASSERTIONS=21_PASS
EXISTING_AND_INTEGRATION_DIRECT_TESTS=14_PASS
POST_DEPLOY_SERVICE_CYCLE=PASS
POST_DEPLOY_PAPER_OBSERVED_AT=2026-09-10T09:57:23.321964Z
POST_DEPLOY_PAPER_SIGNAL_COUNT=85
POST_DEPLOY_PAPER_ERROR_COUNT=0
POST_DEPLOY_PAPER_EXECUTION_EFFECT=PAPER_ONLY
```

The post-deploy multi-strategy oneshot completed with systemd status `0/SUCCESS`.

## P3 observer

P3 is scheduled exactly once every five minutes using `flock`, after the P2 arbitrator cadence. At the deployment checkpoint:

```text
P3_SOURCE_INTEGRITY=PASS
P3_READY_ALLOWED=FALSE
P3_EXECUTION_EFFECT=NONE
P3_P4_SHADOW_ELIGIBLE_COUNT=0
```

The existing 13 indexed V1.0 provenance records remain rejected because they are immutable pre-repair rows. This is expected; no historical backfill is allowed.

## Safety invariants

```text
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
OUTCOME_SELECTION=NO
HISTORICAL_STRUCTURE_RECONSTRUCTION=NO
```

## Remaining acceptance gate

P3 is not marked complete until a naturally produced forward schema-1.1 provenance sample is observed and passes the causal gate. P4 remains blocked from production authority; P9 Partial PROD Cutover remains HOLD.

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_causal_provenance_gate_v1/deploy.receipt.20260910T095818Z.txt
```
