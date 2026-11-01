# S5 follow-up — Discovery data growth: root-cause audit (1 Nov 2026)

**Status: ROOT CAUSE IDENTIFIED; RETENTION_FIX_NOT_DEPLOYED; DISK_93_PERCENT; DELETE_NO_GO.**
This audit did not change any producer, timer, permissions, retention policy, artifacts, BE/LIVE/PAPER/Telegram/READY state, or user-facing Web.

## Why roughly 8–10 GiB/day?
- S8 writes raw scanner output to per-generation directories under /var/lib/bottrade-spot-s8/bs/discovery/run_YYYYMMDDTHHMMSSZ. Daily observed allocation on Oct27/28/29/30/31: **8.792 / 9.912 / 8.830 / 8.311 / 9.447 GiB**, with **75 / 73 / 73 / 82 / 82** runs respectively. Thus dozens of runs per day each duplicate a full set of diagnostic / scanner artifacts. Oct31 alone has 76 of the last 110 observed runs, so a sample window must not be confused with an entire daily census.
- Last 110 S8 runs: largest cumulative files (GiB) are signal_incremental_v3_3.jsonl **2.330**, scan_incremental_v3_3.jsonl **2.008**, hasil_gainer_diagnostic_v3_3.json **1.746**, hasil_screener_v3_3.json **1.597**, hasil_gainer_diagnostic_v3_3.csv **1.259**, hasil_screener_v3_3.csv **1.120**. They total about 10.06 GiB across 110 runs, before remaining results. Every run stores a substantial uncompressed scanner/research evidence set; it is not primarily a Web cache or API log problem.
- On two completed runs (20261101T074512Z and T073014Z), tested gzip level 1 entirely in memory without writing or altering data. Representative six files compressed individually to **11.0–14.4%** of raw bytes (roughly 85.6–89.0% potential savings for those sampled files). This is a compression feasibility measurement, NOT a verified whole-directory savings or permission to remove originals.
- hasil_screener_blocked_v3_3.json and hasil_screener_blocked_trade_plan_v3_3.json had identical SHA256 within each of those two runs, an additional minor duplicated output. Do not silently deduplicate as hardlinks/symlinks, which could change reader/writer and safety invariants.

## What cleanup/compaction already exists and why it failed to control S8
1. The installed /usr/local/sbin/spot-v4-storage-housekeeping wrapper hardcodes **/home/coin_screener_v4_0_0_rc1_1/discovery** and keeps 24 old-root runs by destructive rm -rf of older names. Its spot-v4-storage-housekeeping.timer is **disabled/inactive** as of Nov 1. This policy does NOT target the S8 root /var/lib/bottrade-spot-s8/bs/discovery. Enabling it now would mutate legacy data, not solve the active S8 growth, while full restore proof is incomplete.
2. scripts/spot_v4_research_storage_retention_v1.py implements gzip/rotation for **research/spot_v4_signal_dev_paper_v1/events/fast_strength_first.jsonl** and four explicitly listed historical scheduler logs. It does not gzip/prune S8 discovery run results.
3. scripts/prune_shadow_acceptance_v3335_v1.py is an unrelated fail-closed cleanup for the special v3.3.35 168-hour shadow_acceptance_v3335 acceptance root. It checks its own completed audit/producer contract; it is not a general S8 discovery scheduler.
4. Existing S8 script spot_v4_discovery_cycle_rc1.py constructs a new run_ timestamped output directory, passes it as --output-dir to the inherited scanner, and appends a discovery_runs.jsonl receipt. No general S8 output pruning/compaction step was identified in that cycle source.
5. Existing consumer examples demand raw historical formats: spot_continuation_rearm_research_v1.py iterates run dirs and opens scan_incremental_v3_3.jsonl as plain text; spot_paper_signal_sidecar_v1.py enumerates run dirs and expects hasil_ready_signal_v3_3.json by name. Therefore blindly renaming files to .gz or removing old runs risks silently removing evidence needed by replay/PAPER. No claim that these are the complete consumer graph.

## Why no immediate rm/gzip replacement
- The S5 metadata-only inventory counted ~780 S8 and 457 legacy run dirs; 70.57 billion allocated bytes in a hypothetical 7-day-plus-keep24 selection is **not** verified safe deletion, not a reclaim receipt.
- /mnt/spot/backup resides on the same root /dev/sda1 ext4 device as the source. P0.12B real scoped restore covers ~1.88GB of specific PAPER state, NOT an independent full archive/restore of the two discovery trees.
- The inspected S8 P0.6/P0.7 runbooks prohibit direct by-age deletion before exact writer/reader ownership, independent coherent backup, verified isolated restore, and transactional reconciliation/rollback.
- Creating .gz while leaving originals unchanged increases space temporarily; overwriting/removing originals before consumer compatibility and backup proof is a data-loss risk. Ext4 root filesystem does not transparently gzip these application files.

## Implementation contract for scoped remediation (not yet implemented)
A. First inventory all runtime readers/reference indices, replay lineage, READY/PAPER/Telegram dependencies, protected run IDs and retention policy. Define an explicit archive manifest per complete run, including checksums, byte lengths, provenance and completeness.
B. Write lossless gzip/zstd to a verified **independent** destination, not same exhausted /dev/sda1, and verify full round-trip extraction plus a representative real replay; update relevant readers to handle archived output or transparently restore on demand, without changing strategy/TF/READY authority.
C. Protect in-progress generations and the last 24 runs; verify minimum seven-day age, no active file descriptors, strict source-owner permissions and two quiescence checks. Never run legacy rm -rf on S8 root. Preserve exact index references/rollback identities.
D. After an approved coherent backup and independent restore PASS, enable a separate S8-specific retention service with bounded batches, stable manifest, fail-closed guard, rollback and monitored disk utilization. Retention should not be coupled to the disabled legacy housekeeping timer.
E. Resource monitoring must issue an operational storage alert as disk approaches exhaustion; the installed S4 monitor currently reports journal-only WARN at >=90% and CRITICAL at >=95%. Do not pretend the alert itself frees disk.

## Decision
**Cause = per-run uncompressed scanner outputs + missing active S8-owned retention/compaction, compounded by disabled legacy-only housekeeping.**
**Current action = evidence and safe remediation contract only.**
**Unresolved = real backup/restore, complete consumer graph, archive-aware readers, deployable S8 retainer, and actual disk recovery.**
