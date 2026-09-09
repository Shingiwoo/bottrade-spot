# Spot V4 Telegram Monitoring Context V5 — Deployment Record

Status: **DEPLOYED PRESENTATION OVERLAY / VERIFIED**

Date: 2026-09-09

## Source provenance

```text
Repository     = Shingiwoo/bottrade-spot
PR             = #7
Merged SHA     = b5f5c586e28312b592f9c66cc493fcd33f734050
Runtime root   = /home/coin_screener_v4_0_0_rc1_1
Strategy       = 4.0.0-rc1-paper
Runtime patch  = 4.0.0-rc1.1-paper
```

The V5 change is a presentation/observability overlay only. The frozen runtime-wide `SOURCE_GIT_SHA` remains the older RC1.1 frozen source SHA and is intentionally not rewritten to the V5 merged SHA because the whole runtime was not rebuilt from that commit.

Overlay provenance is therefore recorded separately using the exact merged SHA and per-file Git blob parity.

## Presentation contract

```text
PRESENTATION_VERSION  = SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5
PRESENTATION_CONTRACT = INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
RUNTIME_PATCH         = SPOT_V4_RC1_TELEGRAM_MONITORING_CONTEXT_V5
```

`PEMANTAUAN AWAL` now exposes, when the underlying evidence exists:

- immutable first-detection price;
- first-detection date/time in WIB;
- current observed price;
- move since detection;
- opportunity age;
- latest observation time;
- lifecycle state;
- optional lane / strategy / rise profile;
- causal CHoCH / BOS / entry-trigger provenance.

Missing causal structure is rendered as `Struktur causal: BELUM TERSEDIA`; the presentation layer must not invent structure evidence.

Canonical `SIAP ENTRY` rendering is preserved and remains PAPER-only.

## Runtime parity

Exact Git blob parity was verified after deployment:

```text
screener_v33/spot_v4/telegram_presentation.py
  Git blob = ad3ad167c26a7e96390232329f5827b2054f400e
  Runtime parity = PASS

screener_v33/spot_v4/telegram_monitoring_context_v5.py
  Git blob = 17b292bf2936c767c31c26c594c355ef7345ac4d
  Runtime parity = PASS
```

## Post-deploy probes

```text
WATCH_PRESENTATION_PROBE = PASS
READY_PRESENTATION_PROBE = PASS
READY_FORMAT_PRESERVED   = YES
BASE_FIREWALL_ASSERT     = PASS
DOCUMENTATION_SYNC_CI    = PASS
```

Safety invariants:

```text
STRATEGY_CHANGE         = NO
READY_POLICY_CHANGE     = NO
COHORT_RESET            = NO
RISK_CHANGE             = NO
ROOM_CHANGE             = NO
SMC_CHANGE              = NO
ANTI_CHASE_CHANGE       = NO
PAPER_SETTLEMENT_CHANGE = NO
LIVE_ORDER_CHANGE       = NO
```

## Backup and receipt

```text
Backup:
/mnt/spot/backup/telegram_v5_20260909T123616Z

Runtime receipt:
/mnt/spot/ext/tmp/spot_v4_telegram_monitoring_v5_b5f5c586.deploy.receipt.json

Text receipt:
/mnt/spot/ext/tmp/spot_v4_telegram_monitoring_v5_b5f5c586.deploy.receipt.txt
```

Copies of both receipts are also retained under the backup directory.

## Pre-existing runtime manifest debt

`APP_MANIFEST.sha256` was **not regenerated** during this deployment.

Before V5 installation, the frozen app manifest already reported 10 mismatched files. Regenerating the whole manifest during a presentation-only deployment would silently legitimize unrelated historical runtime drift, so the deployment deliberately left the original manifest unchanged.

The pre-existing mismatch set was:

```text
screener_v33/high_mover_continuation.py
screener_v33/high_mover_telegram.py
screener_v33/spot_v4/telegram_presentation.py
scripts/spot_continuation_rearm_research_v5.py
scripts/spot_continuation_rearm_research_v6.py
scripts/spot_continuation_rearm_research_v6_r4.py
scripts/spot_v4_discovery_cycle_rc1.py
scripts/spot_v4_live_rearm_shadow_v1.py
scripts/spot_v4_paper_rearm_rc1.py
scripts/spot_v4_paper_rearm_rc1_1.py
```

`telegram_presentation.py` was already mismatched before V5 because prior runtime presentation/public-episode hotfixes had been installed outside the old frozen manifest. V5 reconciled those active runtime behaviors back into Git before deployment, then verified the final V5 file against the merged Git blob.

This manifest debt is operational provenance debt and must be audited separately; it is not classified as a V5 strategy or READY defect.

## Final deployment status

```text
FINAL_STATUS=DEPLOYED_PRESENTATION_OVERLAY_VERIFIED
DEPLOY_SHA=b5f5c586e28312b592f9c66cc493fcd33f734050
GIT_BLOB_PARITY=PASS
WATCH_PRESENTATION_PROBE=PASS
READY_PRESENTATION_PROBE=PASS
READY_FORMAT_PRESERVED=YES
BASE_FIREWALL_ASSERT=PASS
APP_MANIFEST_REGENERATED=NO
PREEXISTING_APP_MANIFEST_MISMATCH_COUNT=10
```
