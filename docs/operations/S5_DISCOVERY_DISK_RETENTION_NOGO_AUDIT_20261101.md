# S5 — Discovery retention safety and capacity NO-GO (1 November 2026)

STATUS: METADATA INVENTORY PASS, DATA DELETION NO-GO, DISK 93%, PRIORITY URGENT.

## Owner and scope
S8 Unified BS producer and legacy discovery roots were inspected read-only. Nothing was stopped, removed, renamed, quarantined or compacted. Existing M21 READY, M22 PAPER, Telegram, BE/LIVE, trading rules and Web services are untouched.

Relevant historical source documents: SPOT_V4_S8_P06_WRITER_CRON_CGROUP_FREEZE_RUNBOOK_20261011.md, SPOT_V4_S8_P07_SNAPSHOT_CAPACITY_RESTORE_COVERAGE_20261011.md, SPOT_V4_S8_P012B_REAL_BACKUP_RESTORE_PASS_RECEIPT_20261012.md and SPOT_V4_RESEARCH_STORAGE_RETENTION_V1.md. P0.7 prohibits direct delete-by-age without verified owner, backup, restore and rollback. P0.12B attested a 2,755-file scoped PAPER restore of about 1.88GB, NOT independent complete discovery recovery.

## Root findings
VPS CET about 09:00 on 1 Nov: /dev/sda1 ext4 disk 387GB total, ~360GB used, ~28GB free (93%). S8 canonical /var/lib/bottrade-spot-s8/bs/discovery owner spotv4bs:spotv4bs, ~83GiB, actively generates runs. Legacy /home/coin_screener_v4_0_0_rc1_1/discovery root:root, ~47GiB, last run dated 21 Oct.

The legacy housekeeping timer spot-v4-storage-housekeeping.timer is DISABLED/INACTIVE. Its installed /usr/local/sbin/spot-v4-storage-housekeeping wrapper performs rm -rf --one-file-system on all but 24 legacy run directories and invokes the research retention script in execute mode. Do NOT enable this timer blindly; it is not an approved policy for new S8 canonical discovery.

The backup path /mnt/spot/backup resolves to the SAME /dev/sda1 ext4 filesystem, not independent protection. The three root-private P012B checkpoint groups total ~21GiB, and none is an attested complete off-host copy of both discovery roots. No verified full restore, independent backup, exhaustive consumer graph, writer freeze, or approved S8 discovery retention exists in the inspected evidence.

Observed S8 discovery run allocation: Oct27 8.792GiB (75 runs), Oct28 9.912GiB (73), Oct29 8.830GiB (73), Oct30 8.311GiB (82), Oct31 9.447GiB (82). Thus ~28GB free could be exhausted in several days if similar growth continues (conditional projection only).

## Metadata-only S5 dry-run, never authorized deletion
Script: scripts/ops/spot_v4_s5_discovery_retention_inventory_v1.py
Ran as nonroot spotv4bs with only lstat/scandir metadata; zero file content and zero filesystem modification. Guards detect root/child symlinks, hardlinks, nested/unrecognized entries and cross-device traversal; the two roots returned unsafe_runs=0 and non_run_entries=0. Five fixture tests passed.

Run allocation using file st_blocks*512, two distinct hypothetical scenarios:
- S8 discovery: 780 run folders, 86,175,526,912 bytes outside latest 24; 24,886,247,424 bytes in 238 runs older than 7 days AND outside latest 24.
- Legacy discovery: 457 runs, 45,685,706,752 bytes outside latest 24; 45,685,706,752 bytes in 433 runs older than 7 days AND outside latest 24.
- TOTAL: 1,237 runs, 131,861,233,664 bytes outside latest 24; more conservative 70,571,954,176 bytes in 671 runs in the seven-day scenario.

These bytes are NOT proven safe or fully reclaimable: consumer/history requirements, coherent backup and restore are unverified; hardlink sharing/sparse storage accounting, ongoing writes and filesystem free-space behavior need separate review. The script always outputs delete_authorized=false, filesystem_modified=false and NO_GO_DELETION, or NO_GO_INVENTORY_INCOMPLETE on any error. It contains NO delete/move/stop commands.

Repeat after merge (read-only):
    runuser -u spotv4bs -- /usr/bin/python3 /home/bottrade-spot-sync/scripts/ops/spot_v4_s5_discovery_retention_inventory_v1.py

## Gates for a separately authorized reclaim session
1. URGENT: provision additional capacity or independently mounted/off-host backup before fullness; do not copy tens of GB to /mnt on same root filesystem.
2. Establish exact writer/reader lineage across BS, M21, PAPER, research replay, crons, systemd and any other consumer; review per-root versioned retention, existing legal/audit requirements.
3. Produce independently verifiable coherent backup with manifests, per-file SHA256 and true restore rehearsal covering EXACT target run directories and necessary ledger/dedup/READY/presentation references, not only scoped P012B.
4. Use a reviewed minimum-writer pause/drain and quiescence/FD proof, avoid blanket stopping services; preflight candidate manifest and atomic rollback. Same-filesystem quarantine alone does not free disk bytes. Only purge with approved policy AFTER independent restore.
5. On any missing owner/backup/restore/rollback evidence, NO-GO and preserve original timer state (legacy housekeeping was disabled).
6. Existing S4 monitor logs disk WARN >=90% and CRITICAL >=95% to journald, not external push. It is NOT a storage fix.

FINAL: S5_METADATA_PASS__DELETE_NO_GO__INDEPENDENT_BACKUP_NO__RESTORE_NO__DATA_UNCHANGED__DISK_93PCT.

## Follow-up: confirmed storage growth root cause
Detailed run-by-file measurements, in-memory gzip ratios, legacy versus S8 retention coverage and archive-reader constraints are in S5_DISCOVERY_GROWTH_ROOT_CAUSE_20261101.md. The previous NO-GO for destructive deletion is unchanged. The storage risk remains urgent until a verified independent archive/restore and S8-specific bounded retention mechanism are deployed.
