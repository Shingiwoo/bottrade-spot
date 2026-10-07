# Spot V4 P0 Entry Quality — PAPER Runtime Deployment

**Date:** 2026-10-06  
**Status:** `PASS_ENTRY_QUALITY_P0_PAPER_ACTIVE`  
**Deployment source SHA:** `bc1a1b3e6241fb1b59949bc994bb67fa19a6c3d0`  
**Runtime base provenance SHA:** `851e6ed825f59e2dd470e81956a220a84fe9269d`

## Operator decision

After S9 forward preflight remained `ACTIVE_COLLECTING`, the operator explicitly requested direct activation in PAPER so runtime errors and integration defects become visible in the real canonical scheduler instead of remaining hidden behind shadow-only observation.

This deployment activates the merged P0 entry-quality repair in the canonical **PAPER** pipeline only.

```text
PAPER runtime       = ACTIVE
LIVE order          = DISABLED
BE live execution   = UNCHANGED
Telegram route      = existing Signal Dev PAPER route
```

No live-order behavior was enabled.

## Deployment scope

Eight source modules were overlaid from exact Git SHA `bc1a1b3e...`:

1. `causal_market_context_v1.py`
2. `unified_market_context_v1.py`
3. `unified_invalidation_research_v1.py`
4. `unified_generation_requalification_v1.py`
5. `final_entry_policy_research_v1.py`
6. `final_qualification_research_v1.py`
7. `final_target_exit_plan_research_v1.py`
8. `canonical_bs_plan_ready_v1.py`

No systemd unit, deploy runner, Signal Dev implementation, Telegram implementation, PAPER settlement implementation, BE implementation, or live-order implementation was changed.

The runtime contains historical overlays, therefore the global legacy `SOURCE_GIT_SHA` remains the runtime-base provenance rather than being rewritten misleadingly. Exact P0 overlay provenance is recorded separately at:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_entry_quality_p0_paper_v1/ACTIVE_SOURCE_GIT_SHA
```

## Safety

Runtime preparation manifest confirms:

```text
runtime_version      = 4.0.0-rc1.1-paper
live_order_enabled   = false
```

The deployed source path continues to report:

```text
execution_effect     = PAPER_ONLY
live_order_change    = false
```

## Pre-deploy freeze and backup

The following timers were stopped before source replacement:

- `spot-v4-unified-bs-v1.timer`
- `spot-v4-canonical-signal-dev-paper-v1.timer`
- `spot-v4-custom-signal-v1.timer`

Current services were allowed to reach/forced to an idle boundary before source replacement.

Backup:

```text
/mnt/spot/backup/
SPOT_V4_ENTRY_QUALITY_P0_PAPER-bc1a1b3e-20261006T074808Z
```

Rollback:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_ENTRY_QUALITY_P0_PAPER-bc1a1b3e-20261006T074808Z/
rollback.sh
```

## Source verification

```text
SOURCE_HASH_PARITY = 8/8 PASS
PYTHON_COMPILE     = PASS
```

## Manual Unified BS acceptance

A single Unified BS cycle was run while consumer timers remained frozen.

Result:

```text
service Result       = success
ExecMainStatus       = 0
global errors        = none
retroactive READY    = 0
READY feed count     = 2423 -> 2423
```

Runtime schema after activation:

```text
Market Context       = 1.6.0
Invalidation         = 1.4.0
Generation           = 1.4.0
Entry Policy         = 1.5.0
Qualification        = 1.7.0
Target / Exit        = 1.3.0
Canonical READY      = 2.4.0
```

## Signal Dev PAPER acceptance

Signal Dev was executed after Unified BS acceptance.

```text
service Result                    = success
ExecMainStatus                    = 0
status                            = PASS_WITH_BLOCKED_ROWS
execution_effect                  = PAPER_ONLY
live_order_change                 = false
canonical_ready_feed_count        = 2423
signal_count                      = 698
admitted_count                    = 0
duplicate_open_symbol_count       = 0
duplicate_owner_reconciled_count  = 0
lifecycle_error_count             = 0
```

The execution-geometry gate evaluated two candidates and rejected both fail-closed. No new Telegram presentation was created during the cutover acceptance.

## Custom Signal acceptance

```text
service Result            = success
ExecMainStatus            = 0
file count before         = 22
file count after          = 22
duplicate/replay detected = false
```

## Automatic scheduler acceptance

All three timers were reactivated and are enabled:

```text
spot-v4-unified-bs-v1.timer                  = ACTIVE / ENABLED
spot-v4-canonical-signal-dev-paper-v1.timer = ACTIVE / ENABLED
spot-v4-custom-signal-v1.timer               = ACTIVE / ENABLED
```

The first automatic Unified BS cycle under the new overlay completed:

```text
Result         = success
ExecMainStatus = 0
```

Natural controls observed after PAPER activation:

```text
ADXUSDT  FAST    = QUALIFIED_RESEARCH_CANDIDATE
MEMEUSDT MEDIUM  = QUALIFIED_RESEARCH_CANDIDATE
ADAUSDT           = WAIT_LANE_EVIDENCE
SKYUSDT           = WAIT_LANE_EVIDENCE
```

This provides the missing natural FAST runtime control that had not been available during S9 isolated preflight.

Neither ADX nor MEME created a retroactive READY entry during the acceptance cycle; the immutable READY feed remained at 2423 signals.

## Deployment receipt

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_ENTRY_QUALITY_P0_PAPER-bc1a1b3e-20261006T074808Z/
deploy.receipt.txt
```

Receipt SHA-256:

```text
898fe7e678fab2f25d8b844264002f9fa8d33efa34919f6cda5e335f23c2fde0
```

## Runtime disposition

```text
FINAL_STATUS = PASS_ENTRY_QUALITY_P0_PAPER_ACTIVE

READY production state mutation at deploy = NO
PAPER engine activation                 = YES / existing canonical PAPER consumer
Telegram code mutation                  = NO
BE mutation                            = NO
LIVE order change                      = NO
```

The next work is observation of natural PAPER outcomes and any concrete runtime errors. Rule thresholds should not be weakened merely to increase admission volume.
