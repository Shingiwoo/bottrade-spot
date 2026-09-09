# Spot V4 Telegram Monitoring Context V5 — Deployment Evidence

Date: 2026-09-09

Status: **ACTIVE PRESENTATION — PROD OVERLAY VERIFIED**

## Source

```text
PR            = #7
DEPLOY_SHA    = b5f5c586e28312b592f9c66cc493fcd33f734050
RUNTIME       = /home/coin_screener_v4_0_0_rc1_1
SCOPE         = TELEGRAM_PRESENTATION_ONLY
```

The global runtime `SOURCE_GIT_SHA` remains `851e6ed825f59e2dd470e81956a220a84fe9269d`. It was intentionally not rewritten because the active frozen runtime contains pre-existing runtime overlays/hotfixes outside this V5 presentation change. Replacing the global SHA with the V5 merge SHA would falsely claim full-app provenance.

## V5 presentation contract

```text
PRESENTATION_VERSION  = SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
PRESENTATION_CONTRACT = INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
STRICT_FIREWALL       = HM_TELEGRAM_STRICT_SIMPLE_V5_R1
```

`PEMANTAUAN AWAL` now exposes detection price/time in WIB, current observation price/time, opportunity age, lifecycle context, optional lane/strategy/profile, and causal CHoCH/BOS/trigger provenance only when the source event actually contains it. Missing causal provenance remains explicit rather than synthesized.

Canonical `SIAP ENTRY` keeps the existing READY formatter and execution geometry.

## Exact file parity

Runtime Git blob parity against `DEPLOY_SHA`:

```text
screener_v33/spot_v4/telegram_presentation.py
  Git blob = ad3ad167c26a7e96390232329f5827b2054f400e
  Runtime  = ad3ad167c26a7e96390232329f5827b2054f400e
  PARITY   = PASS

screener_v33/spot_v4/telegram_monitoring_context_v5.py
  Git blob = 17b292bf2936c767c31c26c594c355ef7345ac4d
  Runtime  = 17b292bf2936c767c31c26c594c355ef7345ac4d
  PARITY   = PASS
```

Existing public-episode duplicate suppression was retained. The canonical presentation gate remained compatible with the active strict firewall.

## Verification

```text
DOCUMENTATION_SYNC          = PASS
IMPORT_PRESENTATION_V5      = PASS
BASE_FIREWALL_COMPAT        = PASS
READY_FORMAT_PRESERVED      = PASS
PUBLIC_EPISODE_GATE_COMPAT  = PASS
GIT_BLOB_PARITY             = PASS
STRATEGY_CHANGE             = NO
READY_POLICY_CHANGE         = NO
COHORT_RESET                = NO
LIVE_ORDER_CHANGE           = NO
```

The production runtime Python environment does not include `pytest`; no new dependency was installed into PROD solely for testing. Targeted behavior was validated with direct runtime/staging probes, while repository Documentation Sync completed successfully before merge.

## Pre-existing app-manifest integrity debt

Before V5 activation, `APP_MANIFEST.sha256` already reported 10 mismatched files, including discovery/rearm/runtime hotfix files. Those mismatches pre-date this V5 overlay.

Therefore:

```text
PREEXISTING_APP_MANIFEST_DRIFT_COUNT = 10
APP_MANIFEST_REGENERATED              = NO
DRIFT_CLASS                           = PRE_EXISTING_INTEGRITY_DEBT
```

The manifest was deliberately not regenerated because doing so would silently legitimize unrelated runtime drift.

## Rollback / receipt

```text
BACKUP  = /mnt/spot/backup/telegram_v5_20260909T123616Z
RECEIPT = /mnt/spot/ext/tmp/spot_v4_telegram_monitoring_context_v5.deploy.receipt.txt
```

Rollback of V5 must restore only the presentation overlay files from that backup. It must not mutate the strategy cohort or reactivate historical Spot owners.
