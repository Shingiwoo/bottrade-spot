# Spot V4 P2/P3 Native Provenance — Controlled Deployment Receipt

Date: 2026-09-12

## Deployment identity

```text
SOURCE_PR=52
GIT_DEPLOY_SHA=f303e5900b552d9ff94ef5e3babc58c76fe538e4
ACTIVATION_WATERMARK=2026-09-12T09:03:28Z
FINAL_VERDICT=PASS_CONTROLLED_DEPLOY
RUNTIME_SOURCE_BLOB_PARITY=PASS
TARGETED_TESTS=22/22_PASS
DIFFERENTIAL_NOVEL_FAILURES=0
DOCUMENTATION_SYNC=PASS
```

## Runtime component parity

```text
ARBITRATOR_V2=b561106a9c2abf2c824ff7e63375df11b4f2ed33
OWNER_NATIVE_V1=db188c3dd32e28b850dcef24c0b02f7323483c8c
OWNER_RUNNER_V1_1=7a32eb4b2c18ced07e05df332478df752d39886e
P3_V1=abf6fd5393f0c57dd9d69aa962aeecd0c2280c5a
P3_V1_1=8c509d99edac2f44884ed4be9e7ca0d5c91d1214
STRUCTURE_PROVENANCE_V1=946436bb75b9ea80a6f6bef6605d122d3ac32d50
```

## Autonomous post-cutover evidence

```text
P2_OBSERVED_AT=2026-09-12T09:10:56.662757Z
OWNER_OBSERVED_AT=2026-09-12T09:11:02.307029Z
P3_OBSERVED_AT=2026-09-12T09:11:16.721565Z
P4_INTAKE_OBSERVED_AT=2026-09-12T09:11:31.660709Z
P2_ROUTE_COUNT=0
OWNER_SIGNAL_COUNT=0
P3_ROUTE_COUNT=0
P4_INTAKE_ACCEPTED_COUNT=0
```

The verified scheduler chain is `Strategy Matrix Shadow V1 -> Arbitrator V2 -> Owner Native Provenance V1.1 -> Causal Provenance Gate V1.1 -> existing P3→P4 Shadow Intake V1`. `route_count=0` is valid because the contract is forward-only and no natural post-watermark route existed at verification time. Historical structure was not backfilled.

## Safety and continuity

```text
HISTORICAL_BACKFILL=NO
PROMOTION_REGISTRY_MUTATION=NO
OUTCOME_AWARE_ARBITRATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
EXECUTION_EFFECT=NONE
P4_COHORT_RESET=NO
P4_WATERMARK_RESET=NO
```

## Runtime evidence paths

```text
RECEIPT=/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P2_P3_NATIVE_PROVENANCE_REPAIR-20260912T091442Z/deploy.receipt.txt
MANIFEST=/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P2_P3_NATIVE_PROVENANCE_REPAIR-20260912T091442Z/manifest.json
CRONTAB_BACKUP=/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/spot_v4_p2_p3_crontab_before_20260912T090453Z.txt
```

The deployment remains research/shadow-only. Promotion into canonical READY or execution requires its own evidence and approval path.
