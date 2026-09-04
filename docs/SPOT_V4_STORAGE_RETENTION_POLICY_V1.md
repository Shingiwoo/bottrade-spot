# Spot V4 Storage Retention Policy V1

Status: canonical source/operations contract
Scope: Spot V4 and retired legacy Spot state only
Out of scope: Binance Futures, Alpha, Market Intelligence

## Purpose

The September 4, 2026 storage audit found that unbounded or oversized diagnostic artifacts had pushed the VPS root filesystem to 80% usage. A controlled non-Futures cleanup reclaimed 33.426 GiB and reduced root usage to 57% without changing strategy, READY, Telegram, paper execution, or live-order behavior.

This document makes the resulting storage policy durable in Git so that future source deployments and operations do not silently restore unbounded retention.

## 1. Discovery run retention — canonical

`/home/coin_screener_v4_0_0_rc1_1/discovery/run_*` contains per-cycle diagnostic artifacts. These directories are not the canonical paper, research, settlement, frozen-signal, or strategy-evidence stores.

Canonical source policy:

- model: `SPOT_V4_DISCOVERY_RUN_RETENTION_V1`
- retain all valid `run_YYYYMMDDTHHMMSSZ` directories whose timestamp is within the latest 6 hours;
- always retain at least the newest 24 valid run directories;
- a run may be deleted only when it is both older than 6 hours and outside the newest-24 floor;
- ignore non-canonical names, ordinary files, and symlinks;
- never traverse outside the discovery root;
- retention errors are observable and bounded; they must not expand deletion scope.

At the normal ~15-minute discovery cadence, this keeps approximately six hours of diagnostics while preventing the previous ~14 GiB/96-run footprint from becoming the steady-state storage contract.

The retention implementation lives in `scripts/spot_v4_discovery_cycle_rc1.py` and is contract-tested by `tests/test_spot_v4_discovery_retention_contract_v1.py`.

## 2. Canonical evidence is not discovery cache

Discovery retention must not remove or use outcome data from:

- `paper/`
- `research/`
- frozen signal snapshots
- settlements
- persistent setup episodes
- Strategy Matrix evidence
- Causal Geometry evidence
- Entry Planner evidence
- Entry Structure / Post-Invalid Rearm evidence
- canonical state journals required by the active Spot runtime

Storage cleanup must not be used as a shortcut to alter trading behavior or research denominators.

## 3. Operational housekeeping guard

On September 4, 2026 the VPS installed an hourly guard:

- `/usr/local/sbin/spot-v4-storage-housekeeping`
- `spot-v4-storage-housekeeping.service`
- `spot-v4-storage-housekeeping.timer`

The guard keeps the newest 24 valid discovery run directories and exists as an operational safety net while source retention is reconciled/deployed. The native source contract above is authoritative for future code releases. Do not remove the operational guard until a deployed source version has demonstrated equivalent bounded retention and storage remains stable.

## 4. Retired old BotTrade Spot state

The old state directory

`/srv/bottrade/workspaces/bottrade-dev/runtime_state/spot_signal`

was retired on September 4, 2026 after dependency proof showed:

- no running process reference;
- no open-file reference;
- no systemd unit reference;
- no Docker mount/reference;
- last state modification was August 28, 2026.

Only the stale runtime state was removed. The BotTrade workspace/code was preserved.

Future Spot components must not recreate a runtime dependency on this retired state path without an explicit migration decision and new contract.

## 5. Spot replay/research cache retention

`/mnt/spot/ext/replay` is research/replay storage, not permanent hot storage.

Operational policy used in the September 4 cleanup:

- old large replay directories may be moved to cold archive when they are at least 50 MiB and older than 7 days;
- create a `.tar.gz` archive first;
- verify the archive with a full tar listing before removing the raw directory;
- preserve the archived evidence under `/mnt/spot/ext/replay_archive`;
- do not apply this policy to `/mnt/future`.

The cleanup compressed 25 old Spot replay directories; raw replay fell to approximately 412 MiB and verified cold archives occupied approximately 990 MiB.

## 6. Journald storage cap

Host operations policy:

```ini
[Journal]
SystemMaxUse=1G
SystemKeepFree=5G
SystemMaxFileSize=128M
MaxRetentionSec=7day
RuntimeMaxUse=256M
```

Expected config path:

`/etc/systemd/journald.conf.d/20-bottrade-storage-cap.conf`

Do not remove this cap during unrelated deploys. Journal retention is an infrastructure policy, not a trading-strategy setting.

## 7. Spot backup retention

- `/mnt/spot/backup` is canonical Spot backup storage and must be preserved unless a separate backup lifecycle decision explicitly changes it.
- temporary/hotfix backup collections may keep the newest 5 generations after the corresponding deployment has been accepted and rollback evidence is no longer needed.
- deletion of backups must never include Futures, Alpha, or Market Intelligence by implication.

## 8. Safety boundaries

Storage retention changes must maintain:

```text
FUTURES_MUTATION=NO
ALPHA_MUTATION=NO
MARKET_INTELLIGENCE_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
TELEGRAM_MUTATION=NO
PAPER_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

A storage task must be reviewed separately if it would cross any of these boundaries.

## 9. September 4, 2026 acceptance evidence

Controlled non-Futures cleanup result:

```text
ROOT_BEFORE=193G total / 143G used / 51G free / 75%
ROOT_AFTER=193G total / 110G used / 84G free / 57%
GIB_FREED=33.426
DISCOVERY_RUNS=97 -> 24
OLD_BOTTRADE_STATE_REMOVED=YES
CANONICAL_SPOT_BACKUP_PRESERVED=YES
FUTURES_MUTATION=NO
FINAL_VERDICT=PASS_STORAGE_CLEANUP_NON_FUTURE
```

VPS evidence root:

`/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/storage_cleanup/20260904T094651Z/`

The source repository should treat this document and its retention tests as the durable reminder for future Spot deployments.
