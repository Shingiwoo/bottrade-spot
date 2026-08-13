# SPOT V4 RC1 Versioned Paper Cutover

## Current status

The V4 RC1 strategy cutover is complete and the RC1.1 presentation-only hotfix is now active.

```text
ACTIVE_RUNTIME_PATCH = 4.0.0-rc1.1-paper
ACTIVE_STRATEGY       = 4.0.0-rc1-paper
ACTIVE_RUNTIME        = /home/coin_screener_v4_0_0_rc1_1
STRATEGY_CUTOVER_AT   = 2026-08-13T08:08:14Z
PRESENTATION_CUTOVER  = 2026-08-13T09:53:46Z
EXECUTION_MODE        = PAPER_ONLY
LIVE_TRADING          = false
BLOCK_LIVE_ORDER      = true
```

This document records both the original strategy cutover and the later presentation-only patch while preserving cohort chronology.

## Why V4 replaced v3.3.35 as paper owner

The completed v3.3.35 false-negative cohort contained 66 symbols that later moved at least 20%. Of the symbols that never produced READY, 42 had already reached ARMED before the first +4% threshold.

The fixed-denominator V4 generation-rearm replay recovered 21 of those 42 while preserving room/risk/SMC/anti-chase contracts and produced zero frame/semantic mismatch in that replay.

Historical precision was:

```text
TP1_FIRST = 11
STOP_FIRST = 10
TP1_RATE = 52.381%
```

That result did **not** authorize live-money execution. It did justify making the validated structural correction the next PAPER owner so the corrected system could generate its own forward evidence instead of continuing to collect new decisions from the known-deficient v3.3.35 READY path.

## Strategy ownership after RC1 cutover

```text
Discovery state owner      V4
High-mover journal owner   V4
WATCH / ARMED owner        V4
Generation/rearm owner     V4
Canonical paper READY      V4
Telegram signal owner      V4
Paper freeze / settlement  V4
Live Binance order owner   NONE
```

v3.3.35 became historical/rollback evidence only. Its old forward producer, P4 collector and old Telegram/paper services were removed from active ownership.

## Active V4 strategy semantics

RC1 promotes the generation-scoped structural correction:

- stable lineage/generation/plan identity;
- old-generation blockers do not permanently poison fresh generations;
- fresh-generation rearm;
- fresh base / higher-low continuation acceptance;
- EMA13 hold validation;
- fresh room recomputation while preserving room >=4%;
- current risk/stop, SMC, CVD, freshness and anti-chase validation;
- immutable pre-outcome paper freeze;
- V4-owned paper settlement.

The V4 rearm universe does not require legacy v3.3.35 WATCH/ARMED promotion to admit a recently V4-discovered lineage.

## Strategy cutover chronology

The original successful strategy cutover produced:

```text
SPOT_V4_RC1_CUTOVER=PASS
CUTOVER_AT=2026-08-13T08:08:14Z
SOURCE_GIT_SHA=d47a280ff2f196e0c8e609b0e9ff41094d381301
OLD_V3335_SIGNAL_OWNER=DISABLED
V4_DISCOVERY_OWNER=TRUE
V4_PAPER_READY_OWNER=TRUE
V4_TELEGRAM_OWNER=TRUE
LIVE_ORDER_CHANGE=NO
```

Runtime at that stage:

```text
/home/coin_screener_v4_0_0_rc1
```

The frozen RC1 verifier confirmed single ownership, no old v3.3.35 producer/collector cron, old Spot services inactive, frozen app integrity, paper trading enabled and live order blocking.

## RC1 Telegram presentation regression

After the strategy cutover, the RC1 wrapper was found to emit a new debug-style Telegram format such as:

```text
V4 RC1 PEMANTAUAN
V4 RC1 ARMED
Generation:
Version:
paper signal owner aktif
```

That contradicted the already validated compact Indonesian presentation contract. This was classified as a **presentation regression**, not a strategy defect.

The approved presentation contract remained:

```text
🚀 PEMANTAUAN AWAL
🔥 SIAP ENTRY
⚙️ SISTEM
```

with strict firewall:

```text
INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1
```

## RC1.1 presentation-only hotfix

The hotfix introduced a separate runtime patch version while preserving strategy semantics:

```text
RUNTIME_PATCH_VERSION = 4.0.0-rc1.1-paper
STRATEGY_VERSION      = 4.0.0-rc1-paper
STRATEGY_CHANGE       = NO
COHORT_RESET          = NO
LIVE_ORDER_CHANGE     = NO
```

Active frozen runtime source SHA:

```text
851e6ed825f59e2dd470e81956a220a84fe9269d
```

Before activation the hotfix passed:

```text
targeted tests = 16 passed
full regression = 709 passed
SPOT_V4_RC1_1_PREPARE=PASS
SPOT_V4_RC1_1_PREFLIGHT=PASS
TELEGRAM_PRESENTATION_PROBE=PASS
```

Presentation cutover then completed:

```text
SPOT_V4_RC1_1_CUTOVER=PASS
RUNTIME_VERSION=4.0.0-rc1.1-paper
STRATEGY_VERSION=4.0.0-rc1-paper
COHORT_CUTOVER_AT=2026-08-13T08:08:14Z
PRESENTATION_CUTOVER_AT=2026-08-13T09:53:46Z
COHORT_RESET=FALSE
OLD_RC1_RUNTIME_MODIFIED=FALSE
LIVE_ORDER_CHANGE=NO
```

## Cohort continuity contract

The strategy cohort clock is immutable across RC1 -> RC1.1:

```text
2026-08-13T08:08:14Z
```

The presentation-only patch has its own separate timestamp:

```text
2026-08-13T09:53:46Z
```

This distinction is mandatory. A presentation-only correction must not rewrite the strategy cohort history.

## Active runtime layout

```text
/home/bottrade-spot-sync
    mutable Git source / future build workspace

/home/coin_screener_v4_0_0_rc1_1
    ACTIVE runtime patch 4.0.0-rc1.1-paper
    strategy version 4.0.0-rc1-paper
    app/                    frozen Git archive
    .venv/
    .env
    VERSION
    STRATEGY_VERSION
    SOURCE_GIT_SHA
    SOURCE_TREE_SHA
    APP_MANIFEST.sha256
    ACTIVE_OWNER.json
    CUTOVER_AT
    PRESENTATION_CUTOVER_AT
    state/
    discovery/
    paper/
    logs/

/home/coin_screener_v4_0_0_rc1
    previous RC1 runtime / rollback history

/mnt/spot/ext/tmp
    temporary preflight/test staging

/mnt/spot/backup/config
    retained crontab/config rollback evidence
```

## Current cron ownership

The active schedules must point only to RC1.1 frozen app paths:

```cron
# BEGIN SPOT_V4_RC1_1_NATIVE_DISCOVERY
*/15 * * * * SPOT_V4_RUNTIME_ROOT=/home/coin_screener_v4_0_0_rc1_1 SPOT_V4_APP_ROOT=/home/coin_screener_v4_0_0_rc1_1/app /usr/bin/bash /home/coin_screener_v4_0_0_rc1_1/app/scripts/run_spot_v4_discovery_rc1.sh
# END SPOT_V4_RC1_1_NATIVE_DISCOVERY

# BEGIN SPOT_V4_RC1_1_PAPER_REARM
*/5 * * * * SPOT_V4_RUNTIME_ROOT=/home/coin_screener_v4_0_0_rc1_1 SPOT_V4_APP_ROOT=/home/coin_screener_v4_0_0_rc1_1/app /usr/bin/bash /home/coin_screener_v4_0_0_rc1_1/app/scripts/run_spot_v4_paper_rearm_rc1_1.sh
# END SPOT_V4_RC1_1_PAPER_REARM
```

The old RC1 cron blocks must not coexist with these active blocks.

## Current runtime verification

Use the frozen verifier:

```bash
bash /home/coin_screener_v4_0_0_rc1_1/app/scripts/verify_spot_v4_rc1_1_paper_runtime.sh
```

The successful activation verified:

```text
RUNTIME_VERSION_CONTRACT=PASS
STRATEGY_VERSION_UNCHANGED=PASS
COHORT_CUTOVER_CONTINUITY=PASS
PRESENTATION_CUTOVER_PRESENT=PASS
ACTIVE_OWNER_PRESENT=PASS
APP_SNAPSHOT_INTEGRITY=PASS
RC1_1_DISCOVERY_CRON_SINGLE=PASS
RC1_1_REARM_CRON_SINGLE=PASS
NO_OLD_RC1_DISCOVERY_CRON=PASS
NO_OLD_RC1_REARM_CRON=PASS
NO_OLD_RC1_INFLIGHT_JOB=PASS
RC1_1_METADATA_AND_PRESENTATION_CONTRACT=PASS
LIVE_TRADING_FALSE=PASS
BLOCK_LIVE_ORDER_TRUE=PASS
PAPER_TRADING_TRUE=PASS
EARLY_ROUTE_CONFIGURED=PASS
READY_ROUTE_CONFIGURED=PASS
VERIFY_SINGLE_V4_RC1_1_OWNER=PASS
VERIFY_TELEGRAM_PRESENTATION_CONTRACT=PASS
COHORT_RESET=NO
STRATEGY_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```

## Telegram status meaning

```text
🔵 MENUNGGU TRIGGER
Candidate is monitored; entry trigger is not formed. No entry.

🟠 MENUNGGU KONFIRMASI
Structure is closer to valid but final confirmation is pending. No entry.

🔥 SIAP ENTRY #<SIGNAL_ID>
Canonical READY is complete and PAPER eligible only.
```

See [`SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`](SPOT_TELEGRAM_PRESENTATION_CONTRACT.md).

## Rollback

The RC1.1 manager preserves the prior crontab and previous RC1 runtime. A rollback must be explicit; the previous runtime must not regain ownership through ad-hoc cron edits.

Retained cutover backup:

```text
/mnt/spot/backup/config/crontab_before_spot_v4_rc1_1_20260813T095259Z.txt
```

Rollback/history evidence must be preserved rather than silently deleting failed/previous cohorts.

## Forward evaluation and successor versions

RC1.1 remains the active runtime patch while the strategy cohort remains RC1.

If forward evidence identifies a strategy defect:

```text
RC1 evidence
  -> exact forensic root cause
  -> source correction
  -> tests/replay as appropriate
  -> documentation sync
  -> successor strategy version/runtime
  -> new strategy cohort cutover
```

If the change is only presentation/operations and strategy semantics are proven unchanged, a runtime patch may preserve the existing strategy cohort only with explicit continuity tests and metadata.

Live execution remains blocked until a separate promotion decision is supported by sufficient forward evidence.

## Documentation rule

Every future cutover, rollback, owner change or cohort change must update this file, `README.md`, `CHANGELOG.md`, `RELEASE_MANIFEST.md`, and affected domain documentation in the same branch/PR before deployment.

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).
