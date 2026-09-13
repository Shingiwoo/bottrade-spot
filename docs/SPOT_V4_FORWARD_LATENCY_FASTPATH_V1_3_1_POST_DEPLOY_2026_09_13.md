# Spot V4 Forward Latency Fast-Path V1.3.1 — Post-Deploy Evidence

Date: 2026-09-13

## Scope

This document records post-deploy evidence for the journal-rehydration compatibility repair deployed from exact Git merge SHA:

`c4f5cc76d08a51e20f8571860464eb986c5c4feb`

Deployment receipt:

`/mnt/spot/research/deployments/SPOT-V4-FORWARD-LATENCY-FASTPATH-V1_3_1-TERMINAL-JOURNAL-REHYDRATE-20260913T090144Z/deploy.receipt.txt`

The repair changes only terminal-consumed audit-state reconciliation. It does not change entry thresholds, anti-chase/room rules, Strategy Matrix/P2/P3/P4, READY authority, Paper execution, Telegram, or LIVE order behavior.

## Deployment acceptance

Controlled deployment completed successfully:

```text
FINAL_STATUS=PASS_CONTROLLED_DEPLOY
CONTROLLED_CYCLE=PASS
JOURNAL_REHYDRATION=PASS
SAFE_WRAPPER_ROLLBACK=NOT_REQUIRED
ACTIVATION_WATERMARK=2026-09-12T22:25:50Z
```

Source validation from the exact deploy SHA:

```text
SELFTEST_ASSERTIONS=20
SELFTEST=PASS
JOURNAL_REHYDRATION=YES
RUNNER_SCHEMA_COMPATIBILITY=YES
HISTORICAL_BACKFILL=NO
EXECUTION_EFFECT=NONE
```

## Runtime provenance and parity

The unchanged V1.2 Fast-Path runner remained:

```text
runner.py SHA256
920e85396cae643dc796bbb75122cd4c244492aa4f46c19c06961a6640dce1ff
```

V1.3.1 terminal reconciler source/runtime SHA256:

```text
3e8eee1a3078e9ad732a2cdefb6808cd6d4b7d7d085dc1e8c96a42c8e6b0787d
```

V1.3.1 selftest SHA256:

```text
5731e602eae90b427bf58693ed30de8e6ca6a30b3e152600e9fcf7fc4dd09855
```

Service and timer remained unchanged:

```text
service SHA256
e9732cb226134fb82ed99d334c76835c9298adc7b0889f375f2c015f2ea95a6c

timer SHA256
cfe8fbb955b8e7195cdd2c91b479ae0c12a94ddeda70abff7d615ba08d5efd48
```

Systemd state after deployment:

```text
timer enabled
timer active
service inactive/dead
service Result=success
```

The inactive service state is expected because the Fast-Path service is oneshot and driven by the active timer.

## Autonomous runner-cycle proof

After deployment, the timer ran again at:

```text
FASTPATH observed_at=2026-09-13T09:01:50.010058Z
source_observed_at=2026-09-13T09:00:15.671931+00:00
state=NO_NEW_POST_WATERMARK_DETECTION
pending_detection_count=0
```

The second command in the same oneshot then restored durable terminal state at:

```text
terminal observed_at=2026-09-13T09:01:50.221695Z
schema_version=1.0.1
RECOVERED_FROM_JOURNAL_COUNT=3
TERMINAL_CONSUMED_TOTAL=3
NEWLY_CONSUMED_COUNT=0
JOURNAL_ROWS=3
JOURNAL_DUPLICATES=NONE
```

This is the required compatibility evidence: the unchanged V1.2 runner can rewrite `state.json` using its older schema, while V1.3.1 restores the terminal audit state from the durable append-only journal during the same service cycle.

## Terminal detections restored

All three deterministic canonical Early suppressions remained both processed and terminal-consumed after the autonomous runner cycle:

```text
DET-97ee7d027d493bbcf6d47fa6  IOTXUSDT  processed=TRUE terminal=TRUE
DET-1c625fce59463c72cc8692d3  FLUXUSDT  processed=TRUE terminal=TRUE
DET-a0ce19376ecd4269974282d0  HYPERUSDT processed=TRUE terminal=TRUE
```

The append-only terminal journal remains exactly three rows with no duplicate detection IDs.

## LQTY retry/fail-open path

Natural detection:

```text
LQTYUSDT
DET-2df28c97b1e606cd9848f7a6
first_discovered_at=2026-09-13T08:17:38.265036Z
first scheduler publication lag=153.891025 seconds
```

Canonical Early initially returned:

```text
REGISTRATION_ERROR
RuntimeError:NO_TRADE_AT_DETECTION:LQTYUSDT
```

V1.3 correctly kept that status retryable rather than terminalizing it. A later Early cycle resolved the same detection to:

```text
status=REGISTERED
registered_at=2026-09-13T08:26:04.480316+00:00
canonical registration file=present
processed=TRUE
terminal_consumed=FALSE
```

This confirms that deterministic suppression and transient/registration-error handling remain separated correctly.

The LQTY canonical registration also recorded:

```text
checkpoint_price=0.2145
detection_executable_fill_price=0.2249
detection_fill_move_from_checkpoint_pct=4.848484848484835
FILTERED_EARLY_ENTRY eligible=false
blockers:
  ENTRY_ZONE_CONSUMED:4.8485>2.5
  TOO_FAR_BELOW_PREV_1H_HIGH:-5.548216644649939
```

Those are canonical Early observations only; V1.3.1 did not change their thresholds or decision rules.

## Safety invariants

Verified deployment receipt/runtime invariants:

```text
RUNNER_CHANGED=NO
SERVICE_CHANGED=NO
TIMER_CHANGED=NO
ACTIVATION_WATERMARK_CHANGED=NO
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

## Final status

Fast-Path V1.3.1 journal rehydration is deployed and verified.

The original V1.3 objective also remains satisfied across newer producer snapshots: deterministic stale detections such as IOTX do not return to pending, while transient Early registration failures remain recoverable and can later become canonical registrations, as demonstrated by LQTY.

No strategy promotion or execution-policy decision is implied by this repair.
