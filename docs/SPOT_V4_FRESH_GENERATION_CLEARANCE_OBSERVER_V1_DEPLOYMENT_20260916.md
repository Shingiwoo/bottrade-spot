# SPOT V4 Fresh Generation Clearance Observer V1 — Deployment Record

Date: 2026-09-16

## Final status

```text
SOURCE_PR=104
SOURCE_COMMIT=e67c062fa9161dfe4e22f114cb91cb739ff028b8
SOURCE_MERGE_SHA=1311742658a5e8c940df8226b0d54165a1a5b86a
FINAL_RUNTIME_STATUS=DEPLOYED_AUTONOMOUS_PASS_WAIT_FORWARD_SAMPLE_FAIL_CLOSED
RUNTIME_HASH_PARITY=PASS
SERVICE_RESTART=NO
VPS_RESTART=NO
```

## Exact runtime provenance

```text
observer.py
  GIT_BLOB=7e2b950a84a4e2425a677599a1f730656e75d7fb
  SHA256=bf815162729c3fa249e7ff8a2784146b24d1d8b523b283cd40cd13656188c6b4

run_v1_5.sh
  GIT_BLOB=c24dab72db7ae2d7119261acc9808f89152e27c7
  SHA256=acda07f37f3b03059fa8f89688d84fb4cbd9996bb7fc8b418f405b3814eec0fd
```

Runtime hash parity matched merged source exactly.

## Forward cohort cutover

The deployment froze this immutable watermark:

```text
FORWARD_NOT_BEFORE=2026-09-16T09:40:54Z
WATERMARK_MODE=0444
```

Only causal resistance blockers whose `signal_decision_at` is at or after this timestamp may enter the official forward cohort. Existing ARMBUSDT, SYNUSDT, DELLBUSDT and CRDOBUSDT blockers are therefore reference-only.

The known SYN sequence remains useful for forensic validation but is explicitly excluded from deployment-selection evidence.

## Controlled deployment

Backup:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fresh_generation_clearance_observer_v1/deploy_backups/20260916T094054Z
```

The V1.5 controlled run was executed under the same P3/P4 flock while production cron still referenced V1.4.

```text
CONTROLLED_RUN_RC=0
CONTROLLED_OBSERVED_AT=2026-09-16T09:41:15.601153Z
INTEGRITY=PASS
ROUTE_COUNT=4
FORWARD_ROUTE_COUNT=0
FORWARD_FRESH_GENERATION_COUNT=0
FORWARD_CLEARANCE_COUNT=0
STATE_COUNTS={PRE_CUTOVER_REFERENCE: 4}
READY_ALLOWED=false
LIVE_ORDER_CHANGE=false
BE_AUTHORITY=NO_CHANGE
```

## Cron cutover

```text
CRON_CUTOVER_UTC=2026-09-16T09:42:14Z
OLD=run_v1_4.sh
NEW=run_v1_5.sh
CRON_V15_COUNT=1
CRON_V14_TAGGED_COUNT=0
```

No process was killed and no service or VPS restart was used. A V1.4 cron shell that had already spawned before deployment was allowed to finish naturally before the tagged cron line was changed.

## First autonomous V1.5 acceptance

```text
AUTONOMOUS_V15_OBSERVED_AT=2026-09-16T09:46:57.848711Z
INTEGRITY=PASS
ROUTE_COUNT=4
FORWARD_ROUTE_COUNT=0
FORWARD_FRESH_GENERATION_COUNT=0
FORWARD_CLEARANCE_COUNT=0
STATE_COUNTS={PRE_CUTOVER_REFERENCE: 4}
READY_ALLOWED=false
LIVE_ORDER_CHANGE=false
BE_AUTHORITY=NO_CHANGE
```

This is the expected initial state: the observer is live, but the official forward cohort remains empty until a new post-watermark causal resistance blocker occurs.

## Downstream verification

After the autonomous V1.5 observation:

```text
P4_OBSERVED_AT=2026-09-16T09:46:48.524804Z
P4_INTEGRITY=PASS
P4_READY_ALLOWED=false

PLANNER_CAUSAL_AUDIT_OBSERVED_AT=2026-09-16T09:46:48.604433Z
PLANNER_CAUSAL_AUDIT_INTEGRITY=PASS
CONFIRMED_BLOCKER_COUNT=4
CONTRADICTION_COUNT=0

P12_OBSERVED_AT=2026-09-16T09:47:21.534051Z
P12_INTEGRITY=PASS
P12_STATUS=WAIT_OR_SOFT_BLOCK
P12_CANONICAL_READY_PAPER_COUNT=0
P12_LIVE_EXECUTION=HARD_BLOCKED

P13_OBSERVED_AT=2026-09-16T09:47:31.512823Z
P13_INTEGRITY=PASS
P13_STATUS=WAIT_SAMPLE
P13_CANONICAL_READY_PAPER_COUNT=0
P13_LIVE_EXECUTION=HARD_BLOCKED
P13_BE_AUTHORITY=NO_CHANGE
```

## Safety invariants

```text
FRESH_STRUCTURE_SOURCE=NATURAL_INCREMENTAL_GENERATION_CHECKPOINT
HISTORICAL_BACKFILL=NO
HISTORICAL_STRUCTURE_RECONSTRUCTION=NO
SELECTION_USES_OUTCOME=NO
AUTOMATIC_PROMOTION=NO
OLD_GENERATION_REVIVAL=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_MUTATION=NO
BE_AUTHORITY_CHANGE=NO
SERVICE_RESTART=NO
VPS_RESTART=NO
SYSTEMD_MUTATION=NO
```

## Receipt

Versioned receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fresh_generation_clearance_observer_v1/deploy.receipt.fresh-generation-clearance-observer-v1.20260916T094801Z.txt
```

Canonical receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fresh_generation_clearance_observer_v1/deploy.receipt.latest.txt
```

```text
RECEIPT_SHA256=7a2a01d409e9cb6be236766e5acaf1eac94cb9c207adf0922dd72fdfbec43c5b
```

## Operational interpretation

Deployment is complete, but evidence collection is intentionally in `WAIT_FORWARD_SAMPLE`. The next meaningful event is a **new causal resistance blocker after `2026-09-16T09:40:54Z`**. If that route later produces a natural fresh generation, the observer will classify whether the frozen resistance was still uncleared, merely broken, or fully cleared before the fresh generation. None of these states can create READY by themselves.
