# Spot V4 Forward Latency Fast-Path V1.1 — Controlled Deploy

Date: 2026-09-13
Status: DEPLOYED / RESEARCH-SHADOW ONLY
Execution effect: `NONE`

## Source provenance

The controlled deployment used the exact merged Git commit:

```text
95a768a2732abf4d5de2ccf50fb1eed4261f84cf
```

This commit contains PR #56 (race-safe Fast-Path V1.1) plus PR #57 (final deployment guard hardening).

Runtime source parity was verified against the exact Git artifact:

```text
SOURCE_SHA256=6c1981887392d628ba86609783e8167035d45be0256f6e5aa28bed4acf4b10e0
RUNTIME_SHA256=6c1981887392d628ba86609783e8167035d45be0256f6e5aa28bed4acf4b10e0
SOURCE_RUNTIME_PARITY=PASS
```

Installed unit hashes:

```text
SERVICE_SHA256=3c49589cf0eda1a17f80117d05f88da560f2d14baf94e1acc207e56dbeb00d98
TIMER_SHA256=cfe8fbb955b8e7195cdd2c91b479ae0c12a94ddeda70abff7d615ba08d5efd48
```

## Forward cutover

V1.1 created a new immutable forward-only activation watermark:

```text
ACTIVATION_WATERMARK=2026-09-12T22:25:50Z
WATERMARK_CREATED=YES
```

No historical detection is replayed through this coordinator. The existing P2/P3 owner provenance watermark is not reset or rewritten.

## Runtime acceptance

Deployment receipt:

```text
/mnt/spot/research/deployments/SPOT-V4-FORWARD-LATENCY-FASTPATH-V1_1-20260912T222546Z/deploy.receipt.txt
```

Manifest:

```text
/mnt/spot/research/deployments/SPOT-V4-FORWARD-LATENCY-FASTPATH-V1_1-20260912T222546Z/manifest.json
```

Controlled deployment result:

```text
FINAL_STATUS=PASS_CONTROLLED_DEPLOY
SELFTEST_STATUS=PASS
SOURCE_RUNTIME_PARITY=PASS
SYSTEMD_VERIFY=PASS
AUTONOMOUS_CYCLE=PASS
TIMER_ENABLED=enabled
TIMER_ACTIVE=active
ROOT_CRONTAB_CHANGED=NO
```

The self-test suite contains 13 Fast-Path V1.1 assertions, including canonical service ownership, exact shared host lock paths, explicit shared `/tmp` write access, forward watermark enforcement, and fail-closed READY/live authority checks.

## Post-installer autonomous verification

A subsequent timer-triggered cycle completed after the installer acceptance cycle.

Observed runtime state:

```text
model=SPOT_V4_FORWARD_LATENCY_FASTPATH_V1_1
schema_version=1.1.0
observed_at=2026-09-12T22:26:54.092294Z
forward_not_before=2026-09-12T22:25:50Z
state=NO_NEW_POST_WATERMARK_DETECTION
pending_detection_count=0
execution_effect=NONE
```

Systemd runtime verification showed:

```text
spot-v4-forward-latency-fastpath-v1_1.timer: enabled / active
spot-v4-forward-latency-fastpath-v1_1.service: inactive after oneshot / Result=success / ExecMainStatus=0
```

`inactive` for the service is expected because it is a `Type=oneshot` worker owned by the active timer.

`OLD_V1_TIMER_DISABLED=NO` means there was no active legacy V1 timer requiring retirement during this deployment; V1 had not been activated after the earlier direct-writer design was rejected.

## Ownership and serialization contract

Fast-Path V1.1 preserves the existing systemd services as canonical writers for:

- Early Entry Shadow V1;
- Macro Context Shadow V1;
- Strategy Matrix Shadow V1.

P2 Arbitrator V2, Owner Native Provenance V1.1, and P3 Causal Provenance Gate V1.1 are serialized through the exact existing host `/tmp` lock paths used by root cron.

The V1.1 unit intentionally uses:

```text
PrivateTmp=false
ReadWritePaths=... /tmp
```

so the coordinator and root cron contend on the same kernel-visible flock files instead of creating independent lock namespaces.

The original five-minute services/crons remain the fallback path. Fast-Path V1.1 only reduces downstream phase-stacking latency after a fresh producer publication; it does not claim to repair producer publication lag itself.

## Safety closure

The deployment and subsequent autonomous cycle preserve these invariants:

```text
CANONICAL_SERVICE_OWNERSHIP=PRESERVED
SHARED_HOST_CRON_LOCKS=YES
PRIVATE_TMP=NO
HISTORICAL_BACKFILL=NO
SELECTION_USES_OUTCOME=NO
PROMOTION_REGISTRY_MUTATION=NO
P3_CAUSAL_RULE_CHANGE=NO
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
EXECUTION_EFFECT=NONE
```

No strategy threshold, promotion registry cell, Entry Planner rule, 15M CHoCH/BOS semantic, 5M refinement rule, P4 cohort, or P4 watermark was changed by this deployment.

## Next evidence requirement

V1.1 is now in forward collection mode. Evaluation must use new natural detections after `2026-09-12T22:25:50Z` and compare:

```text
producer ledger publication
→ Fast-Path Early Entry registration
→ Strategy Matrix/P2 route
→ owner registration
→ native 15M CHoCH/BOS + 5M refinement
→ P3 state
→ P4 intake
```

Do not judge the repair from elapsed wall-clock time alone. The first useful operational cohort should be evaluated by distinct natural detections and per-stage latency/conversion, without backfilling old candidates or relaxing causal gates for throughput.
