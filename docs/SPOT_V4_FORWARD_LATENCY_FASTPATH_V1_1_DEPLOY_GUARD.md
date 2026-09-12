# Spot V4 Forward Latency Fast-Path V1.1 — Deploy Guard Addendum

Date: 2026-09-13
Status: SOURCE / PRE-DEPLOY HARDENING
Execution effect: `NONE`

This addendum records the final pre-deploy hardening performed after PR #56 merged and before any autonomous V1.1 timer activation.

## Findings

Three deployment details were corrected before cutover:

1. `PrivateTmp=false` must be validated as an exact systemd directive, not as a raw substring. The service documentation itself mentions `PrivateTmp=true` when explaining why it is forbidden; substring matching therefore produced a false deployment failure.
2. With `ProtectSystem=strict`, the V1.1 service must explicitly include `/tmp` in `ReadWritePaths`. V1.1 intentionally uses the same host `/tmp` lock files as the existing root cron P2/Owner/P3 jobs, so the lock directory must remain writable while `PrivateTmp=false` keeps the namespace shared.
3. The EXIT summary must append to the deployment receipt rather than overwrite it. The detailed exact-SHA/hash/timer receipt remains authoritative and the final status block is appended for operator readability.

## Required service invariants

```text
PrivateTmp=false
ReadWritePaths=... /tmp
```

The shared lock files remain:

```text
/tmp/spot-v4-strategy-matrix-promotion-arbitrator-v2.lock
/tmp/spot-v4-strategy-owner-native-provenance-v1-1.lock
/tmp/spot-v4-causal-provenance-gate-v1-1.lock
```

The installer validates directive lines exactly and fails closed if a private tmp namespace is enabled or the shared `/tmp` write path is absent.

## Receipt contract

A successful controlled deployment must preserve these fields in `deploy.receipt.txt`:

```text
DEPLOY_GIT_SHA
ACTIVATION_WATERMARK
SELFTEST_STATUS
SOURCE_RUNTIME_PARITY
SYSTEMD_VERIFY
AUTONOMOUS_CYCLE
SOURCE_SHA256
RUNTIME_SHA256
SERVICE_SHA256
TIMER_SHA256
TIMER_ENABLED
TIMER_ACTIVE
ROOT_CRONTAB_CHANGED=NO
CANONICAL_SERVICE_OWNERSHIP=PRESERVED
SHARED_HOST_CRON_LOCKS=YES
PRIVATE_TMP=NO
HISTORICAL_BACKFILL=NO
LIVE_ORDER_CHANGE=NO
FINAL_STATUS=PASS_CONTROLLED_DEPLOY
```

The final EXIT summary is appended and must not destroy those provenance fields.

## Safety

No trading semantics are changed by this addendum:

```text
STRATEGY_MUTATION=NO
PROMOTION_REGISTRY_MUTATION=NO
P3_CAUSAL_RULE_CHANGE=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
EXECUTION_EFFECT=NONE
```
