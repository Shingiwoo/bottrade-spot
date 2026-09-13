# Spot V4 Forward Latency Fast-Path V1.3.1 — Terminal Journal Rehydrate

Date: 2026-09-13
Status: SOURCE / PRE-DEPLOY REPAIR
Execution effect: `NONE`

## Trigger

V1.3 successfully prevented `IOTXUSDT / DET-97ee7d027d493bbcf6d47fa6` from returning to the pending Fast-Path set on the next producer scheduler source snapshot (`2026-09-13T08:20:12.156061Z`). The detection remained in `processed`, so retry suppression worked across `source_observed_at` changes.

A separate audit-state compatibility defect was exposed at the same time. The existing V1.2 Fast-Path runner owns `state.json` and writes its older schema after each cycle. That write preserves `processed` and `attempts`, but omits the V1.3 `terminal_consumed` key. The V1.3 sidecar then sees an empty terminal map and writes it back, while the durable append-only `terminal_consumed.jsonl` still contains the three valid terminal rows.

Observed after the first cross-source cycle:

```text
IOTX_PENDING=FALSE
IOTX_PROCESSED=TRUE
IOTX_TERMINAL=FALSE
TERMINAL_TOTAL=0
JOURNAL_ROWS=3
```

This does not reopen IOTX for trading/retry, but it loses the intended canonical terminal audit state in `state.json` and therefore must be repaired.

## Concurrent natural sample

The same source snapshot introduced `LQTYUSDT / DET-2df28c97b1e606cd9848f7a6` with discovery→scheduler publication lag `153.891025s`.

Canonical Early Entry returned:

```text
status=REGISTRATION_ERROR
error=RuntimeError:NO_TRADE_AT_DETECTION:LQTYUSDT
```

V1.3 correctly kept this detection retryable. V1.3.1 does not change that policy.

## Repair

V1.3.1 leaves the V1.2 runner, service unit, timer, activation watermark and retry classification unchanged.

The terminal reconciler schema advances to `1.0.1` and performs a compatibility reconciliation before evaluating attempts:

1. read durable `terminal_consumed.jsonl`;
2. accept only rows that are structurally safe terminal decisions:
   - `early_index_status` is `STALE_SUPPRESSED` or `BOOTSTRAP_SUPPRESSED`;
   - `retryable=false`;
   - `historical_backfill=false`;
   - `selection_uses_outcome=false`;
   - `execution_effect` is `NONE`/absent;
3. restore missing `state.terminal_consumed[detection_id]` entries;
4. restore `processed` from the same validated terminal row only if `processed` is also missing;
5. process current attempts under the unchanged V1.3 terminal/retry policy;
6. write state atomically;
7. append only terminal rows not already present in the journal.

The journal therefore acts as a recovery source for previously committed deterministic terminal decisions, not as a source for new trade classification.

## Regression coverage

`spot-v4-forward-latency-terminal-consumed-v1_0_1.selftest` adds an explicit runner-schema compatibility case:

```text
initial terminalization
→ journal contains terminal rows
→ simulate V1.2 runner state rewrite that omits terminal_consumed
→ rerun reconciler
→ terminal_consumed restored from journal
→ newly_consumed_count=0
→ journal row count unchanged
```

The existing checks remain:

- stale/bootstrap terminalization;
- `REGISTRATION_ERROR` remains retryable;
- unknown/missing status remains retryable/fail-open;
- canonical registration overrides stale index status;
- append-only idempotency;
- no historical backfill;
- no outcome selection;
- no execution effect.

## Deployment scope

The V1.3.1 exact-SHA installer replaces only:

```text
research/spot_v4_forward_latency_fastpath_v1_1/terminal-consumed-v1.py
research/spot_v4_forward_latency_fastpath_v1_1/terminal-consumed-v1.selftest
```

It explicitly requires the deployed V1.3 hashes for runner, terminalizer, service and timer before mutation. Runner/service/timer remain unchanged.

Controlled acceptance requires:

```text
schema_version=1.0.1
all durable journal detection IDs present in state.terminal_consumed
IOTX terminal state present
journal duplicate count = 0
journal_rows_reconciled = 0
RUNNER_CHANGED=NO
SERVICE_CHANGED=NO
TIMER_CHANGED=NO
ACTIVATION_WATERMARK_CHANGED=NO
```

## Safety

```text
HISTORICAL_BACKFILL=NO
SELECTION_USES_OUTCOME=NO
PROMOTION_REGISTRY_MUTATION=NO
P3_CAUSAL_RULE_CHANGE=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
EXECUTION_EFFECT=NONE
```

No entry threshold, room/anti-chase rule, Strategy Matrix registry, 15M CHoCH/BOS causal rule, P3/P4 policy, sizing, execution, or notification behavior changes.
