# Unified storage housekeeping — auto-compress + unused-data retirement (1 Nov 2026)

Status at source acceptance: ONE EXISTING TIMER / AUTO-COMPRESS S8 / 60D ARCHIVE EXPIRY / UNUSED LEGACY REMOVED / 50% FREE TARGET.

## Goal lock
The original existing spot-v4-storage-housekeeping.timer previously controlled discovery retention, but its wrapper still targeted the retired legacy path while canonical S8 moved to /var/lib/bottrade-spot-s8/bs/discovery. The timer was inactive and S8 accumulated about 8–10 GiB/day of raw run output. Temporary parallel cleanup timers were added during emergency repair, conflicting with the repository HARD FREEZE. Goal: restore the single existing housekeeping owner, automatically compress completed historical S8 runs, expire archives at >=60 days, invoke already-reviewed scratch/derived-CSV helpers under that one owner, and reclaim unused non-BS storage. No trading/READY/PAPER/Telegram/BE/LIVE behavior changes.

## Architecture/source review
Reviewed current README, AGENTS, change control, ARCHITECTURE, SPOT_STORAGE_LAYOUT_V1, SPOT_V4_RESEARCH_STORAGE_RETENTION_V1, S5/S8 storage runbooks and 1 Nov emergency receipts. Historical production acceptance on 2 Oct proved the existing housekeeping timer recurrence and compression model; the old discovery step kept only 24 raw runs. New policy is more conservative: at least 24 hours raw/hot, verified compressed archive thereafter.

Comparison research: Freqtrade supports compressed JSON (jsongz) and columnar formats for historical data; Jesse documents automatic TimescaleDB compression for older history. BS retains its current filesystem architecture and Python stdlib gzip/tar, avoiding a new database, service, timer or storage engine.

## Real unused data removed
All removals had zero active process cwd/exe/fd references and, where services referenced a retired project, every known unit was inactive + disabled with PID0.

1. Retired legacy discovery /home/coin_screener_v4_0_0_rc1_1/discovery: no active reader/writer; temporary legacy CSV timer disabled/removed. df available increased 48,363,593,728 bytes. Small legacy state/discovery_runs.jsonl retained.
2. Retired project/data roots:
   - /home/ai-binance-futures-paper-trading-v3.1.4_r3.4.1-paper (~26G)
   - /home/alpha-coin-research (~9.2G)
   - /home/bottrade-dev (~9.2G, zero static refs)
   - /home/coin_screener_v3_3_35_package (~5.1G)
   Disabled static service files remain historical configuration; ACL helper explicitly skips missing paths.
3. P012B restore rehearsal duplicates only: three restore_test directories (~1.5G, 1.8G, 7.0G). All three original snapshot directories remain.
Combined item 2+3 df available increased 63,631,462,400 bytes.

Immediate current-session verified free-space gain = 111,995,056,128 bytes (~104.3GiB). Root changed from about 309G used/79G free (80%) after legacy first step to about 250G used/138G free (65%) after retired project/P012B restore-test cleanup. Concurrent S8 writes can move rounded values.

## Existing-housekeeping S8 compression
Existing scripts/spot_v4_research_storage_retention_v1.py is extended; no new module/service/timer.

Policy:
- raw/hot S8 run directories: keep at least 24 hours;
- eligible historical run_YYYYMMDDTHHMMSSZ directories: gzip level1 tar archive under existing same-filesystem evidence root /mnt/spot/backup/evidence/spot_v4_research_retention_v1/s8_discovery_runs/;
- catch-up cap: max 96 runs / 16GiB source allocation per housekeeping invocation;
- every member must be a single-link regular file on the source device; no symlink/special/cross-device entry;
- fail closed if any process cwd/exe/fd is inside the run before or after archive creation;
- compute SHA256 for every source member, create deterministic tar.gz, stream-read archive, verify every restored member byte count + SHA256, re-hash unchanged source, then and only then remove raw run directory;
- archive manifest records per-file SHA256, source allocated bytes, archive SHA256 and verified_restore=true;
- existing archive/source collision fails closed; no overwrite;
- normal compressed archive expiry minimum 60 days and only when manifest says verified restore and current archive SHA256 still matches;
- pressure guard: while filesystem free ratio is below 50%, verified archives whose original run timestamp is >=7 days old are eligible for oldest-first pressure expiry after the same SHA/manifest validation; archives younger than 7 days are never pressure-deleted;
- 50% free-space target and before/after ratio are reported in every retention JSON receipt. Pressure expiry stops being eligible once the target is reached; it never deletes raw/hot runs or unverified archives.

Production dry-run before merge: initial 24-run safety cap selected 3.085GiB source with no mutation; final catch-up cap selected 96 runs / 9.702GiB source, PASS and still dry-run only. Current 50% target is about 193.4GiB free; after large unused-data cleanup about 138GiB remained, with measured shortfall about 56.0GiB before compression.

## Single scheduler ownership
deploy/spot_v4_storage_housekeeping_v2 no longer contains blind rm -rf against retired legacy discovery. It calls:
1. existing research retention, now including verified S8 run compression/expiry;
2. existing installed S8 exact-derived CSV cleanup as spotv4bs;
3. existing installed disposable scratch cleanup.

After exact-source deployment, temporary spot-v4-s8-derived-csv-cleanup.timer and spot-v4-safe-scratch-retention.timer are disabled; existing spot-v4-storage-housekeeping.timer becomes the sole storage scheduler again. No new scheduler is introduced.

## Rollback
Before rollout retain exact old root wrapper and retention script copies. To rollback, disable existing housekeeping timer, restore the two exact previous files, and restore timer state. Already verified compressed run archives are lossless but raw directories are not automatically recreated; restore with tar only for a specifically requested historical replay. Do not delete archive/manifest during rollback.

## Definition of done
- focused retention tests + previous research retention tests PASS;
- production dry-run selects only >24h S8 runs and reports target gap;
- merged exact source deployed only to existing housekeeping script/wrapper;
- one real archived-run canary verifies archive+manifest and removes raw source only after round-trip check;
- temporary parallel storage timers disabled; existing housekeeping timer active/waiting;
- one controlled full housekeeping execution succeeds; Web/BS remain healthy;
- Git documentation updated.


## 50% free-space pressure guard addendum
Normal retention remains 60 days when capacity permits. A hard operational target of >=50% free space requires a bounded pressure path because 60 days of compressed 8–10GiB/day S8 history would eventually fill the filesystem again. Under pressure only, already verified S8 archives whose source run is at least 7 days old may be removed. The source run has already survived the raw >=24h window, full tar/gzip round-trip verification and manifest SHA check. This preserves at least the most recent 24h raw plus 1–7d compressed history while capacity is constrained, which is substantially more history than the old keep-24-run policy. Thirteen focused tests cover normal expiry, pressure expiry, <7d preservation and invalid pressure ages.
