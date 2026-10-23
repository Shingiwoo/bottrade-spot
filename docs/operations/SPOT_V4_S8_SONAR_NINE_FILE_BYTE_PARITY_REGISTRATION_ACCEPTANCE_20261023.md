# Sonar original nine-file backup versus live source: parity acceptance

Date: 2026-10-23 18:02 WIB. Scope: protected historic Sonar cohort, READ-ONLY. Does NOT activate producer.

## Actual VPS evidence

- Original root-only archive /var/backups/bottrade-spot-sonar-legacy-20261023-0725 and the running source directory /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_attention_sonar_v1 each contain the SAME nine canonical historical files (latest/state, v1 forward latest/state, v2 forward latest/state, pulse_events, events and audit JSON). Total **954,546,364 bytes**.
- Each of the 18 file reads independently matched the trusted original backup manifest exact SHA256 and byte count. All were regular one-link files, not symlinks. Source file inode, size and mtime were checked before/after each streaming hash. Original source is **already byte-identical** to protected archive.
- Parsed true original registration maps and latest rows: forward v1 has exactly **74,081 unique registration IDs** and corresponding 74,081 latest rows with bijective pulse_id matching; causal v2 has **40,561 unique registration IDs** and 40,561 rows with the same bijective condition. Both counts agree with audit.json. This verifies snapshot correspondence as well as SHA and bytes.
- Conclusion: **NO HISTORICAL FILE RESTORE/COPY NECESSARY** at the current instant. Overwriting an already exact source needlessly risks lost provenance. This does not establish an indefinitely frozen single writer, unbroken newer watermarks, fresh Micro source or live Web Sonar; those remain separately gated.
- Added read-only source verification script scripts/ops/spot_v4_s8_sonar_original_nine_file_parity_v1.py. It rejects incorrect manifest/source, changed file, symlink/hardlink, inconsistent SHA/size, duplicate pulse IDs and unequal state/latest registration sets. It never sends Binance market requests or changes production state and emits only bounded summary. Three focused synthetic tests PASS.

## Outstanding Sonar activation

1. Independently verify and freeze canonical real Sonar writer, scheduler/cgroup/fd ownership and source checkpoint before any future registration append.
2. Complete global Binance IP quota governor with actual enforceable no-bypass Web+BS+PAPER cutover.
3. Resume UID980 Micro market-only natural refresh under live quota and verify several fresh cycles.
4. Reuse the intact nine historical files in place after provenance/watermark and single-writer checks; then run natural Sonar producer and verify Web source freshness.

Verdict: NINE_ORIGINAL_FILES_AND_114642_REGISTRATIONS_PARITY_PASS / ORIGINAL_BACKUP_COPY_UNNECESSARY / WRITER_FREEZE_NOT_YET_PROVEN / SONAR_LIVE_HOLD.
