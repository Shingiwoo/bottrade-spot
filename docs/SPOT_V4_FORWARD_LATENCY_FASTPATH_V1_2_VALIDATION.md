# Spot V4 Forward Latency Fast-Path V1.2 Validation

Date: 2026-09-13

Pre-merge validation of the shared-lock repair completed on the Spot VPS.

```text
SELFTEST_ASSERTIONS=15
SELFTEST=PASS
REAL_HOST_LOCK_PROBE=PASS
```

The non-mutating real-host probe used the three existing cron lock paths and a stub child command. All three existing inodes were opened as `EXISTING_READ_ONLY` and accepted an exclusive kernel `flock`, proving compatibility with the host's `fs.protected_regular=2` setting without changing lock ownership or lock paths.

Validated source SHA-256 from staging equivalent to the proposed source:

```text
65006a625b9a5ddcc6d9ac3a6ceec54624848abdafce47b6a107f417657a6601
```

Validated self-test SHA-256:

```text
d06484ff5b1968ee848a8063243604e08137f206a1571c9de8681f1307594f0f
```

The Git deployment path remains exact-SHA gated. Runtime deployment is not part of this source validation and requires the merged commit plus controlled root installer.

Safety remained:

```text
HISTORICAL_BACKFILL=NO
STRATEGY_CHANGE=NO
P3_CAUSAL_RULE_CHANGE=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
EXECUTION_EFFECT=NONE
```
