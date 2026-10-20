# BS L3 Native Pattern/Lane Ledger Rotation V1 — 2026-10-20

Change ID BS_L3_NATIVE_LEDGER_SAFE_ROTATION_V1_20261020
Status SOURCE-ONLY DRAFT / NO ROOT PRODUCTION CUTOVER
Stacked: R3 #1329, R2 #1327, R1 #1324, R0 #1322. Existing unified Opportunity owner only, no second Stage/Pattern/READY producer or trading executor.

## Verified root cause and runtime evidence

SentinelX root read-only audit found 287 valid original Native Pattern/Lane signed receipts (7,976,305 bytes). Writer cap 8,000,000 bytes leaves only 23,695 available; smallest historical receipt 27,457 bytes. Original source explicitly rejects append if size+new payload exceeds 8 MB with NATIVE_LEDGER_MAX_BYTES, then maps broad exceptions into WAIT_SOURCE_PROVENANCE/EXISTING_STAGE_LEDGER_CORRUPT_OR_WRITE_FAILED. Capacity is a high-confidence proximate cause when a new native receipt is attempted, not an observed stack trace. Separate Stage ledger 81 SHA-valid receipts (79 PRE_GAINER, 2 EARLY_IGNITION and 2 verified rollover transitions). Stored data is NOT corrupt.

## What changed

Existing file scripts/spot_v4_unified_opportunity_v1.py now imports load_receipt_ids and append_native_receipt from new internal file screener_v33/spot_v4/native_watch_ledger_rotation_v1.py. The unchanged original owner flock, same original Native WATCH signed row, and no new market-data queries continue to be used.

Under existing exclusive flock, validate full archive+active original signed JSONL history (SHA256 on sorted compact canonical body), duplicate IDs, private regular files, archive index continuity and 8 MB per-segment limit. When a new eligible signed row cannot fit: create same-directory hardlink of existing live file to native_pattern_lane_watch_receipts.part-000001.jsonl (incremental 6-digit sequence), fsync directory, create/fsync private empty temp, atomically replace active file, fsync directory, then append new row/fsync. This preserves original bytes/hash/identity without truncation, deletion or modification. Segment count bounded at 64 and then HOLD unless policy separately evolves.

Interruption after hardlink but before replace is PENDING_SPLIT; same active/archive inode prevents double count, and next NEW signed row completes the atomic split. Unverified/tampered/archive alias/sequence gap/partial record fails closed. A duplicate receipt across original archives and active is ignored only when already authenticated; no stale Generation or READY resurrection.

## Evidence and tests

- Root-only sandbox with a private TEMPORARY COPY of original 7,976,305-byte 287-receipt file: one sandbox synthetic new signed row appended, archive exactly 7,976,305 bytes SHA256 identical to original, new live sandbox file 27,747 bytes at mode 0600; total 288 verified signed records and original VPS production file hash unchanged. NO production ledger mutation.
- 15 focused adversarial rotation unit tests (interrupted link/retry, forged hash, duplicates, mode, symlink, cap, segment limit) PASS on SentinelX.
- Source wiring tests confirm original Opportunity flock and helper call path; these are source integration smoke only, not full publisher market replay.
- No Stage/Entry/Qualification/Target/Signal/READY/BE/PAPER/Telegram/LIVE behavior changed by design.

## Deployment and rollback policy (STOP until reviewed)

Do NOT truncate/delete ledger, chmod/chown, remove native watch receipts, raise 8 MB cap without design, bypass S8 immutable release, or force a mutable production hot patch. Existing P1/S8 immutable SHA staging, independent root release QA, full regression and operator approval must gate cutover.

Any future rollback AFTER real archived rotation must keep all archive segments and active ledger intact; **code-only rollback to old reader is unsafe** because the old reader only knows active JSONL and would miss historical dedup/state provenance. Either archive-aware rollback or intentional fail-closed watcher HOLD with reviewed restore is required. No automatic migration has been performed.

Pending: (1) R3 preflight must become archive-aware before promotion, (2) test whole original owner with simulated producer/watch and fault-injected fsync/ENOSPC, (3) check S8 protected runtime/rollback and exact reviewed immutable Git SHA, (4) only then source promotion and controlled deployment, (5) resume lifecycle roadmap 8 stages/14 patterns/3 lanes and BTC micro/RS/buyer as independent evidence. Source-only tests do not prove live Stage progression.

Binance official Spot market docs https://developers.binance.com/en/docs/products/spot/rest-api ; no Binance client API behavior touched. SOP primary SOP-ANALISIS-CRYPTO-v2.1.md, entry addendum V2.2 remains observational.

Governance: CANONICAL_BEHAVIOR_CHANGE=NO; STAGE_CLASSIFICATION_CHANGE=NO; READY_MUTATION=NO; SL_MUTATION=NO; TP_MUTATION=NO; PAPER_MUTATION=NO; TELEGRAM_MUTATION=NO; BE_MUTATION=NO; LIVE_ORDER_CHANGE=NO; PRODUCTION_LEDGER_MUTATION=NO; DEPLOY=NO; NEW_SCHEDULER=NO.

## QA final exact Git snapshot — 2026-10-20

- Re-fetched all R0/R1/R2/R3 + new writer helper, original-owner integration smoke, frozen fixtures and tests from this research branch into an isolated SentinelX temp directory: **75 PASS / 0 FAIL**, Python ResourceWarning-as-error. None of these tests write to original active root ledger.
- Exact Git blob SHAs: helper `ce1ab1ae14f2d0bc52a492bebcead6b589e5c674`, original owner writer `5bc384c3681d3db9656259224a0694d560c93292`, helper test `d7a024fc9074b1959aa11e82614bda37ab8f13fa`, owner-wiring test `8f81adc2e31c4694b94b7a0e7225424dda1fbf5c`.
- Root SentinelX also executed exactly this helper's read-only loader on original **287 signed receipts**, with no archive at source and 287 valid IDs.
- Isolated copy of the full original 7,976,305-byte receipt log: first new mock signed receipt triggered rotation; old copy archived byte-for-byte with matching SHA256, one new private active row, total 288 validated; original production source SHA unchanged.
- Existing production diagnostics **NOT recovered**: source-only code not deployed. S8/P1 release gate, original owner full runtime integration, disk-failure/fault injection, archive-aware operations preflight, broader pytest, and governed rollback remain required before any release.
