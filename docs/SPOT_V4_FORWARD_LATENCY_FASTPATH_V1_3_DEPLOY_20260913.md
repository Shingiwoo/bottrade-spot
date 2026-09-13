# Spot V4 Forward Latency Fast-Path V1.3 — Deployment Evidence

Date: 2026-09-13
Status: DEPLOYED / VERIFIED
Execution effect: `NONE`

## Git provenance

- PR: `#66`
- Merge SHA: `c17b3b8990eb8e6e101ee6bf0d4bba93d10f9588`
- Documentation Sync run `#244`: `PASS`
- Activation watermark preserved: `2026-09-12T22:25:50Z`

## Deployment receipt

Runtime deployment receipt:

`/mnt/spot/research/deployments/SPOT-V4-FORWARD-LATENCY-FASTPATH-V1_3-TERMINAL-CONSUMED-20260913T081711Z/deploy.receipt.txt`

Deployment acceptance:

```text
FINAL_STATUS=PASS_CONTROLLED_DEPLOY
DEPLOY_GIT_SHA=c17b3b8990eb8e6e101ee6bf0d4bba93d10f9588
SYSTEMD_VERIFY=PASS
CONTROLLED_CYCLE=PASS
TERMINAL_RECONCILIATION=PASS
SAFE_WRAPPER_ROLLBACK=NOT_REQUIRED
```

## Source/runtime parity

```text
RUNNER_SHA256=920e85396cae643dc796bbb75122cd4c244492aa4f46c19c06961a6640dce1ff
RUNNER_CHANGED=NO
TERMINAL_SOURCE_SHA256=a0c125db8b79c0e370fd47a61357c6640582dd81b2643fe7d71cfda772208f61
TERMINAL_RUNTIME_SHA256=a0c125db8b79c0e370fd47a61357c6640582dd81b2643fe7d71cfda772208f61
TERMINAL_SOURCE_RUNTIME_PARITY=PASS
TERMINAL_SELFTEST_SHA256=70efb1ad154b964fa7d6904f83245e2c07ddaf9688f78d6d870a11a954cd293c
SERVICE_SHA256_AFTER=e9732cb226134fb82ed99d334c76835c9298adc7b0889f375f2c015f2ea95a6c
TIMER_SHA256=cfe8fbb955b8e7195cdd2c91b479ae0c12a94ddeda70abff7d615ba08d5efd48
```

The V1.2 Fast-Path runner remained byte-for-byte unchanged. V1.3 adds only the terminal-consumed reconciler and the second command in the existing oneshot service.

## Runtime health

Post-deploy independent verification:

```text
TIMER_ENABLED=enabled
TIMER_ACTIVE=active
SERVICE_ACTIVE_STATE=inactive
SERVICE_SUB_STATE=dead
SERVICE_RESULT=success
ROOT_CRONTAB_CHANGED=NO
```

The inactive/dead service state is normal for a successful oneshot service between timer invocations.

## Terminal-consumed result

Controlled deployment reconciliation converted three deterministic canonical Early Entry stale suppressions into terminal-consumed Fast-Path state:

| Detection | Symbol | Canonical Early state | Terminal reason |
| --- | --- | --- | --- |
| `DET-97ee7d027d493bbcf6d47fa6` | `IOTXUSDT` | `STALE_SUPPRESSED` | `EARLY_STALE_SUPPRESSED` |
| `DET-1c625fce59463c72cc8692d3` | `FLUXUSDT` | `STALE_SUPPRESSED` | `EARLY_STALE_SUPPRESSED` |
| `DET-a0ce19376ecd4269974282d0` | `HYPERUSDT` | `STALE_SUPPRESSED` | `EARLY_STALE_SUPPRESSED` |

For IOTX after V1.3:

```text
IOTX_TERMINAL_CONSUMED=TRUE
IOTX_PROCESSED=TRUE
retryable=false
canonical_registration=false
terminal_reason=EARLY_STALE_SUPPRESSED
IOTX_PENDING_IN_LATEST=FALSE
```

The append-only terminal journal contains exactly one row for IOTX.

## Autonomous timer-cycle proof

After the controlled deploy, the normal timer invoked the service again at approximately `2026-09-13T08:18:23Z` against scheduler source `2026-09-13T08:15:10.424386Z`.

Result:

```text
FASTPATH_STATE=NO_NEW_POST_WATERMARK_DETECTION
PENDING_COUNT=0
IOTX_PENDING=FALSE
IOTX_PROCESSED=TRUE
IOTX_TERMINAL=TRUE
TERMINAL_TOTAL=3
TERMINAL_NEWLY_CONSUMED=0
RETRYABLE_PENDING=0
UNKNOWN_PENDING=0
JOURNAL_ROWS=3
JOURNAL_DUPLICATES=NONE
```

This proves autonomous same-source reruns are idempotent and do not duplicate terminal evidence.

At the time of this verification, the producer scheduler `source_observed_at` had not yet advanced beyond `2026-09-13T08:15:10.424386Z`. Therefore cross-source-snapshot persistence is not claimed as observed yet. The implementation contract is designed to persist `processed` / `terminal_consumed` across later producer snapshots; the next natural scheduler source change remains forward evidence.

## Bottradefuture reference scope

V1.3 ports only the state-lifecycle pattern verified in the active `Shingiwoo/bottradefuture` runtime:

- explicit consumed detection identities;
- canonical terminal state committed before append-only reconciliation;
- idempotent retry handling;
- terminal episodes excluded from active work while audit history remains retained.

No Futures strategy rule, leverage, execution, or signal semantics were imported into Spot.

## Safety invariants

```text
ACTIVATION_WATERMARK_CHANGED=NO
RUNNER_CHANGED=NO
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

No entry threshold, room/anti-chase rule, Strategy Matrix registry, 15M CHoCH/BOS causal rule, P3/P4 policy, sizing, execution, or notification behavior changed in this deployment.
