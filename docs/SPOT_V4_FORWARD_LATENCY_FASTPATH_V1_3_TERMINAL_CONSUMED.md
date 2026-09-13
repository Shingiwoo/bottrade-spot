# Spot V4 Forward Latency Fast-Path V1.3 — Terminal-Consumed Retry Semantics

Date: 2026-09-13
Status: SOURCE / CONTROLLED DEPLOYMENT CANDIDATE
Execution effect: `NONE`

## Trigger

After Fast-Path V1.2 fixed protected `/tmp` lock acquisition, natural traffic exposed a separate retry-state defect.

`IOTXUSDT` / `DET-97ee7d027d493bbcf6d47fa6` had already received a deterministic canonical Early Entry decision:

```text
status=STALE_SUPPRESSED
first_discovered_at=2026-09-13T01:02:28.577621Z
seen_at=2026-09-13T06:06:18.731902Z
age_min=303.8359046833333
```

No canonical Early registration exists for that detection id. The V1.2 coordinator nevertheless selected it again whenever the scheduler ledger published a new `observed_at`, because `attempts` only deduplicates the same producer snapshot and `processed` only contained detections that reached canonical registration plus the downstream chain.

At the same time, a new natural detection proved the V1.2 lock repair under live traffic:

```text
IDUSDT
DET-f2f188f9ab0d8d2439af80c2
first_discovered_at=2026-09-13T07:02:31.626706Z
scheduler_observed_at=2026-09-13T07:05:10.137020Z
publication_lag_seconds=158.510314
canonical Early registration=YES
Fast-Path chain=PASS_FASTPATH_CHAIN
P2/Owner/P3 shared_lock_access=EXISTING_READ_ONLY
```

ID did not become a P2 route in that snapshot; this V1.3 change does not alter Matrix/P2 eligibility.

## Bottradefuture reference

The repair deliberately ports **state semantics**, not Futures trading logic, from the active `Shingiwoo/bottradefuture` runtime.

Relevant active BF patterns reviewed on the VPS:

1. `r341_edo_paper_pilot_v1.py`
   - persists `consumed_detection_ids`;
   - skipped/suppressed detections receive an explicit terminal consumption status;
   - consumed detections are excluded from later cycles.
2. `r34_paper_state.py`
   - append-only journals use deterministic identity and idempotent append;
   - scheduler retries do not duplicate canonical evidence.
3. `r33_paper_guard.py`
   - canonical terminal state is persisted before append-only/network side effects;
   - incomplete side effects are reconciled on a later cycle.
4. `r341_edo_management_shadow_v21_runtime.py`
   - terminal episodes are compacted out of active state while aggregate history remains retained.

The BF Phase-1 selector-resolution research lineage was also reviewed, but it is **not treated as canonical BF mainline production authority**. The active runtime patterns above are the implementation reference for this Spot repair.

## Spot V1.3 contract

V1.3 keeps the existing Fast-Path V1.2 runner byte-for-byte unchanged. A second command in the same systemd oneshot service runs after the coordinator:

```text
Fast-Path V1.2 runner
  -> canonical Early/Macro/Matrix
  -> P2/Owner/P3
  -> terminal-consumed reconciler V1
```

The reconciler writes only Fast-Path research state.

### Deterministic terminal statuses

Only canonical Early statuses that cannot later produce a registration for the same detection id are terminalized:

```text
BOOTSTRAP_SUPPRESSED
STALE_SUPPRESSED
```

They are persisted in:

```text
state.json -> terminal_consumed[detection_id]
state.json -> processed[detection_id].terminal_consumed=true
terminal_consumed.jsonl
terminal_consumed_latest.json
```

Because the existing runner already excludes keys present in `processed`, later scheduler snapshots no longer retrigger those terminal detections.

### Retryable statuses

```text
REGISTRATION_ERROR
unknown / missing Early index status
canonical registration already exists but downstream chain is incomplete
```

remain retryable. This is intentional: a temporary API/service error must not be converted into a permanent suppression.

A canonical registration file always takes precedence over a stale/suppressed index row.

## Commit ordering and idempotency

The reconciler follows the BF terminal-commit pattern:

1. acquire the existing Fast-Path state lock;
2. read current attempts/processed state and canonical Early index;
3. classify deterministic terminal suppressions;
4. atomically persist canonical Fast-Path state first;
5. reconcile missing append-only `terminal_consumed.jsonl` rows by deterministic detection id;
6. publish a compact latest summary.

If append-only journal writing fails after state commit, the next cycle can reconcile the missing row. Journal failure does not create a new trading or scheduler decision.

## No new scheduler/shadow

V1.3 does **not** install a second timer or a second strategy shadow. The terminal reconciler is a second `ExecStart=` inside the existing `Type=oneshot` Fast-Path service.

The existing timer remains the sole Fast-Path schedule owner.

## Deployment safety

The exact-SHA V1.3 installer verifies:

- existing V1.2 runner equals the reviewed Git source before deployment;
- runner remains unchanged through deployment;
- terminal reconciler source/runtime SHA-256 parity;
- terminal self-test;
- service source/runtime SHA-256 parity;
- timer unit unchanged;
- activation watermark unchanged;
- root crontab unchanged;
- `systemd-analyze verify` PASS;
- controlled service cycle PASS;
- terminal reconciliation PASS.

The safe root wrapper snapshots the old service unit and prior terminalizer state. If controlled deployment fails, it restores those files, reloads systemd and restores the previous timer state.

## Safety invariants

```text
RUNNER_CHANGED=NO
ACTIVATION_WATERMARK_CHANGED=NO
HISTORICAL_BACKFILL=NO
SELECTION_USES_OUTCOME=NO
CANONICAL_SERVICE_OWNERSHIP=PRESERVED
PROMOTION_REGISTRY_MUTATION=NO
P3_CAUSAL_RULE_CHANGE=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
EXECUTION_EFFECT=NONE
```

No entry threshold, room rule, Strategy Matrix registry, CHoCH/BOS rule, P4 policy, position sizing, order path or notification behavior changes in V1.3.

## Binance documentation check

The current Binance Spot kline contract remains consistent with the existing causal implementation: klines are identified by open time and the supported intervals include `1m`, `5m`, `15m`, and `1h`. V1.3 does not change market-data interpretation or closed-candle causality; it changes only local retry-state bookkeeping.

## Acceptance

After deployment:

1. `IOTXUSDT / DET-97ee...` should be terminal-consumed once from canonical `STALE_SUPPRESSED` evidence and disappear from later pending snapshots.
2. a `REGISTRATION_ERROR` fixture must remain unprocessed/retryable;
3. the next natural canonical detection must still run the existing Early → Macro → Matrix → P2 → Owner → P3 chain;
4. no duplicate terminal journal row may appear on rerun;
5. timer remains `enabled/active` and service returns successful oneshot completion.
