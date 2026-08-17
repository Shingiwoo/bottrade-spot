# Binance Spot Coin Screener — Current V4 RC1 Paper System

> **Paper research only.** Live Binance orders remain hard-blocked. Software tests and operational PASS results do not prove trading profitability.

## Current operational baseline

Current active Spot baseline after the V4 RC1 strategy cutover and RC1.1 presentation-only hotfix:

- runtime patch: `4.0.0-rc1.1-paper`;
- strategy version: `4.0.0-rc1-paper`;
- active runtime: `/home/coin_screener_v4_0_0_rc1_1`;
- mutable Git workspace: `/home/bottrade-spot-sync`;
- active frozen runtime source SHA: `851e6ed825f59e2dd470e81956a220a84fe9269d`;
- strategy cohort cutover: `2026-08-13T08:08:14Z`;
- Telegram presentation cutover: `2026-08-13T09:53:46Z`;
- discovery owner: V4;
- WATCH / ARMED owner: V4;
- canonical paper READY owner: V4;
- Telegram owner: V4;
- live order owner: none.

Canonical safety:

```dotenv
PAPER_TRADING=true
LIVE_TRADING=false
BLOCK_LIVE_ORDER=true
SPOT_V4_PAPER_OWNER=true
```

The RC1.1 patch changed **presentation/delivery only**. It did not reset the RC1 strategy cohort and did not change discovery, generation/rearm, risk, room, SMC, anti-chase, paper settlement, or live-order safety.

## What is active

### ACTIVE PAPER — V4 strategy semantics

The active paper decision path includes:

- V4-native discovery with fresh V4-owned mutable state;
- no v3.3.35 READY or mutable blocker dependency for V4 qualification;
- every recent V4-discovered lineage can enter the bounded V4 rearm universe without requiring legacy WATCH/ARMED admission;
- stable lineage, generation, and plan identities;
- blocker ownership scoped to the current generation instead of permanently poisoning the symbol;
- fresh-generation rearm after a prior blocked/terminal generation when new structure is independently valid;
- fresh base / higher-low continuation acceptance;
- EMA13 hold of at least 4 closed bars where required by the V4 continuation contract;
- fresh room recomputation with the existing minimum room requirement preserved at 4%;
- current-generation risk/stop, SMC, freshness, CVD confirmation/recovery, and anti-chase validation;
- immutable pre-outcome paper candidate freeze;
- V4 paper settlement and cohort reporting.

Do not loosen safety gates solely to increase signal count.

### ACTIVE PRESENTATION — Telegram contract

Canonical user-facing topics are:

```text
🚀 PEMANTAUAN AWAL
🔥 SIAP ENTRY
⚙️ SISTEM
```

Status meaning:

```text
🔵 MENUNGGU TRIGGER
Coin sudah masuk pemantauan, tetapi pemicu entry belum terbentuk.
Belum disarankan entry.

🟠 MENUNGGU KONFIRMASI
Struktur mulai memenuhi syarat dan semakin dekat ke setup valid,
tetapi masih menunggu konfirmasi akhir.
Belum entry sampai status berubah menjadi SIAP ENTRY.

🔥 SIAP ENTRY #<SIGNAL_ID>
Setup sudah lolos kontrak READY sistem dan mempunyai rencana entry,
invalidasi/SL, serta target.
Eligible untuk PAPER TRADE; bukan izin live order.
```

The presentation contract is cross-version invariant unless it is intentionally versioned and approved. Internal generation IDs, runtime-version diagnostics, raw blockers, and debug ownership text must remain in logs/state/audits rather than the trading topic.

See [`docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`](docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md).

## What is research / not promoted

### ACTIVE SHADOW / RESEARCH — RC1 entry timing forensic

The latest 2026-08-15 RC1 forensic refresh contained 19 frozen READY signals: 6 `TP1_FIRST`, 11 `STOP_FIRST`, and 2 `WINDOW_OPEN` (`35.294118%` TP1_FIRST among 17 resolved TP1/STOP outcomes).

`SPOT_V4_ENTRY_TIMING_FORENSIC_V1` evaluates this cohort without mutating RC1. Its contract is deliberately asymmetric:

- preserve existing `TP1_FIRST` paths as winner controls;
- identify `STOP_FIRST` rows whose original TP1 is reached later as timing/invalidation-geometry repair candidates;
- identify weak-recovery `STOP_FIRST` rows as direction-failure candidates only after the bounded post-stop window is complete;
- probe whether rising EMA13 hold-4 confirmation already existed on 1m/3m/5m/15m before RC1 READY;
- treat 1m/3m EMA evidence as diagnostic only, not as an automatic READY rule;
- never invent historical market-intelligence order-book/trade-flow evidence from OHLCV.

Current refresh still contains 2 `REPAIR_LATE_OR_TIGHT_EXECUTION` controls and 9 unresolved STOP cases whose bounded post-stop windows are not yet complete.

See [`docs/SPOT_V4_ENTRY_TIMING_FORENSIC_V1.md`](docs/SPOT_V4_ENTRY_TIMING_FORENSIC_V1.md).

### HOLD / RESEARCH HISTORY — RC2 fast-entry replay V1

`SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1` tested bounded lower-timeframe timing against the latest mature structural generation before RC1 READY.

Validated on VPS at the reviewed V1 SHA:

```text
DOCUMENTATION_SYNC = PASS
TARGETED_TESTS     = 38 passed
FULL_REGRESSION    = 747 passed
FRAME_ERRORS       = 0
```

The replay did not produce a repair conversion for the two known execution-repair controls. It showed that simply moving EMA confirmation to 1m/3m while anchoring only to the latest generation is insufficient.

See [`docs/SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1.md`](docs/SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1.md).

### ACTIVE SHADOW / RESEARCH — RC2 multi-generation fast-entry replay V2

`SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2` evaluates **all mature raw structural generations** inside a bounded pre-READY window. Each generation must have a higher-low confirmed before its trigger. The existing bounded 1m/3m timing primitives are then evaluated against that same generation and the existing room, support/SL, risk, SMC direction, volume confirmation and anti-chase geometry is recomputed point-in-time.

VPS validation at `218552cb9bca0d02d99cbaa07760c3d9a027aed2`:

```text
DOCUMENTATION_SYNC = PASS
TARGETED_TESTS     = 51 passed
FULL_REGRESSION    = 760 passed
FRAME_ERRORS       = 0
```

V2 preserved all six RC1 winners (`WINNER_REGRESSION_STOP_COUNT=0`) but still converted neither original SNDK/ROBO repair control to `TP1_FIRST`. The drill-down established that the two controls should not be treated as one defect class.

See [`docs/SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2.md`](docs/SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2.md).

### ACTIVE SHADOW / RESEARCH — generation-anchored invalidation forensic V1

`SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1` now tests the narrower stop-geometry hypothesis identified by the V2 drill-down.

The point-in-time rule under test is:

```text
latest mature generation before RC1 READY
        ↓
latest mature support geometry from that same generation
before RC1 READY
        ↓
if frozen stop is compressed above the generation structural floor:
replacement stop = min(frozen stop, same-generation support invalidation)
        ↓
preserve RC1 entry and canonical TP1
        ↓
enforce the most conservative existing Main-mode risk cap
        ↓
ordered replay
```

The same tool also splits `STOP_FIRST -> original TP1 later` into either a confirmed tight-execution repair or a valid structural stop followed by a fresh post-stop generation/rearm. Hindsight classification is diagnostic only and is never a READY input.

See [`docs/SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md`](docs/SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md).

The following remain unpromoted unless a later reviewed version explicitly promotes them:

- new hard `volume_ratio >= 1.5` admission;
- SUPPORT_15M-only hard preference;
- tighter chase thresholds beyond the validated RC1 contract;
- changed risk cap, RR threshold, or room threshold;
- adaptive target/profit-lock research as automatic execution management;
- 1m/3m EMA13 hold as a direct READY replacement;
- multi-generation fast entry as canonical READY policy;
- generation-anchored invalidation as canonical READY/SL policy until this replay passes;
- live-money execution.

Historical replay and same-cohort diagnostics are evidence inputs, not permission to silently change the active paper strategy.

## Evidence and limitations

The completed v3.3.35 168h operational acceptance observed 489/489 valid runs, but only 4 READY signals and only 2 terminal READY outcomes. That was operationally healthy but statistically insufficient to claim the desired trading edge.

The v3.3.35 false-negative audit found 42 high movers that reached ARMED before +4% but never became READY. The fixed V4 historical generation-rearm replay recovered 21/42, with 11 TP1-first and 10 stop-first outcomes (`52.381%`). This supported replacing the known-deficient paper decision semantics with V4 RC1 for new forward data, but it did **not** prove live-money readiness.

The active RC1 cohort must be evaluated on its own forward evidence. Current promotion targets remain evaluation gates, not guarantees:

```text
FINALIZED_SCORED >= 50
NET_WIN_RATE     >= 65%
PROFIT_FACTOR    >= 2.0
NET_RESULT       > reference/current management
FRAME_ERROR      = 0
SEMANTIC_ERROR   = 0
```

## System flow

```text
Binance Spot public market data
        ↓
V4 native discovery
        ↓
V4-owned high-mover tracker / journal
        ↓
WATCH / ARMED generation state
        ↓
fresh-generation rearm + room/risk/SMC/CVD/anti-chase revalidation
        ↓
canonical READY_SIGNAL for V4 PAPER
        ├── Telegram presentation adapter
        └── immutable paper freeze
                ↓
          settlement / outcome ledger
                ↓
          RC1 forward cohort report
                ↓
          entry timing forensic
                ↓
          RC2 timing V1 / multi-generation V2
                ↓
          generation-anchored invalidation forensic
          ├── detect compressed frozen stop
          ├── use same-generation point-in-time support only
          ├── preserve entry + canonical TP1 + risk cap
          └── distinguish tight-stop repair from valid stop + rearm
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the current ownership model.

## Current runtime verification

Verify the active RC1.1 runtime with:

```bash
bash /home/coin_screener_v4_0_0_rc1_1/app/scripts/verify_spot_v4_rc1_1_paper_runtime.sh
```

Key invariants include:

```text
STRATEGY_VERSION_UNCHANGED=PASS
COHORT_CUTOVER_CONTINUITY=PASS
APP_SNAPSHOT_INTEGRITY=PASS
NO_OLD_RC1_DISCOVERY_CRON=PASS
NO_OLD_RC1_REARM_CRON=PASS
VERIFY_SINGLE_V4_RC1_1_OWNER=PASS
VERIFY_TELEGRAM_PRESENTATION_CONTRACT=PASS
LIVE_TRADING_FALSE=PASS
BLOCK_LIVE_ORDER_TRUE=PASS
```

## Source / deployment discipline

Git is the source of truth. The active runtime executes a frozen Git archive, not mutable code from the Git workspace.

For reviewed deployments, use an exact branch + SHA and verify it before prepare/cutover. Do not use a blind `git pull` as the deployment contract.

```bash
git fetch origin
git checkout <reviewed-branch>
git reset --hard <exact-reviewed-sha>
git rev-parse HEAD
```

A successor strategy version must use a new reviewed runtime/cohort. A presentation-only hotfix may preserve the existing strategy cohort only when tests and cutover metadata explicitly prove `STRATEGY_CHANGE=NO` and `COHORT_RESET=NO`.

The forensic/replay branches are research tooling only. Checking them out in `/home/bottrade-spot-sync` does not change the frozen RC1.1 runtime.

## VPS storage policy

Current Spot paths:

```text
/home/coin_screener_v4_0_0_rc1_1   active frozen V4 runtime
/home/coin_screener_v4_0_0_rc1     previous RC1 runtime / rollback history
/home/coin_screener_v3_3_35_package historical acceptance/evidence runtime
/home/bottrade-spot-sync            mutable Git workspace

/mnt/spot/ext                       temporary staging/replay/tmp
/mnt/spot/backup                    retained config/evidence/release backups
```

Read [`docs/SPOT_STORAGE_LAYOUT_V1.md`](docs/SPOT_STORAGE_LAYOUT_V1.md) before deploy, cleanup, extraction, or backup work.

## Documentation is part of Definition of Done

Every code/config/script/runtime repair or feature must update documentation in the **same branch/PR before deployment**. At minimum:

- `CHANGELOG.md`;
- `README.md`;
- `RELEASE_MANIFEST.md`;
- the affected domain document under `docs/`;
- exact test/cutover evidence when a new operational baseline is established.

See [`docs/DOCUMENTATION_SYNC_POLICY.md`](docs/DOCUMENTATION_SYNC_POLICY.md).

## Historical information

The long v3.3.x patch history is retained in [`CHANGELOG.md`](CHANGELOG.md). The original V4 development/replay program is retained and currentized in [`docs/SPOT_V4_0_0_UPGRADE_PLAN.md`](docs/SPOT_V4_0_0_UPGRADE_PLAN.md). Current operational truth is summarized by this README and [`RELEASE_MANIFEST.md`](RELEASE_MANIFEST.md).