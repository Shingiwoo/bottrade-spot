# Capital Rotation P0 — Complete multi-month rollback closure

Date: 2026-10-21 WIB
Change ID: SPOT_V4_CR_P0_D1_MULTIMONTH_ROLLBACK_CLOSURE_20261021
Status: AUDIT PASS / REPAIR PASS / TEST PASS / SOURCE DEPLOY PENDING / D1 DATA WRITE HOLD.

## Finding
PR #1389 introduced a protected on-demand D1 tranche writer with original source trust, data resource checks and byte/owner/mode restoration. A further audit of `backfill_symbol_interval()` found that a <=4-day window may span **two calendar months**. Its original `_targets` backed up only `tranche_end` month, leaving the prior-month partition unprotected if the writer failed after partial changes. This is a real rollback correctness gap, even though no D1 writer had run in production.

## Repair
- Backup and rollback enumerate **all** monthly partitions in the inclusive `start_utc..end_utc` window using bounded pure UTC calendar-month arithmetic (no transitive market package import).
- Keep one per-symbol manifest in backup; restore all originally existing monthly partition bytes plus UID/GID/mode; remove only newly created partitions on a failed job.
- Fail closed if backup's date window is zero, reversed or more than 4 days, matching the existing MAX_MISSING_DAYS.
- Pass exact start/end through both backup and rollback; no changes to the existing producer, source-data API, historical events, PAPER/READY/BE, Telegram or live orders.
- Original CPU, RAM and disk guards remain unmodified; no new daemon, market collector or scheduler.

## Fixed-fixture and original regression checks
Tests for Oct 30–Nov 2 and Dec 30–Jan 2 prove the target set includes two months plus manifest. A mixed originally-existing + newly-created month fixture verifies rollback repairs original bytes and metadata and removes only the newly-created file. Additional reversed/>4-day window negative tests. 61 focused tests plus 3 subtests PASS across operator, D1 planner, original DQ1B, historical source and capacity.

## Resource and retention audit
The real VPS at 2026-10-21 shows root disk free around 115–116 GiB, below original 120 GiB minimum, and load1 fluctuating above original 1.5 threshold. `/mnt/spot/ext/tmp` occupies ~12 GiB spread over hundreds of mixed roadmap QA release candidates; `/home/coin_screener_v4_0_0_rc1_1/discovery` ~39 GiB; `research` ~38 GiB; canonical Capital Rotation `events.jsonl` ~3.5 GB and still being appended; `/var/log/syslog.1` ~1.8 GB and journald ~1 GB. These datasets/logs have retention and dependency concerns. **Do not delete other owners' QA candidates, research run snapshots, release backups or append-only source evidence to force disk gate.** Root ext4 has zero reserved blocks, so changing reserved percentage cannot yield legitimate headroom.

Next action is a separately approved file-level retention inventory and exact rollback/restore before any cleanup. Do not touch running log fd, logrotate layout, global manifests or disk permission thresholds as shortcuts.

## Deploy and acceptance
Commit to Git main once governance/doc-sync PASS. Stage only the reviewed exact merged code into fresh immutable root-only release under `/opt/spot-v4-trusted-releases` with verified Git SHA and no shared objects. Retire the previously staged `cr-p0-d1-8bf4c151` operator from write eligibility by moving it to non-executable audit quarantine only after replacement release has passed all gates; do not tamper with old git tracked files.
Run protected **preview** and explicit execution refusal under current resource HOLD, verifying original BTC/ETH monthly D1/manifest SHA identical before and after. No historical D1 write is permitted while resource checks fail.
