# S8 derived-CSV retention — verified exact reconstruction (1 Nov 2026)

## Purpose and scope
Reduce disk growth without deleting canonical JSON, JSONL, READY, BS ledger, Telegram, PAPER, BE, LIVE or immutable release. Not broad S8 retention. Only two whitelist derived exports: hasil_gainer_diagnostic_v3_3.csv and hasil_screener_v3_3.csv. Matching JSON is retained as reconstruction source and must generate byte-identical SHA256 CSV.

## Production proof before code change
On 1 November three complete runs (20261101T080016Z, 20261101T030015Z, 20261031T051502Z) had all 28 tested CSV files reproduced byte-for-byte from JSON with pandas and scanner's exact flatten_for_csv. Individual gainer/screener CSV files ~5–12 MiB. Searches in active immutable code and Git found no consumers of these exact two CSV filenames. Known active readers use JSON/JSONL. External human CSV readers cannot be ruled out; document storage contract change.

## Algorithm and safety
Standalone script scripts/ops/spot_v4_s8_derived_csv_cleanup_v1.py dry-run by default, explicit --execute as S8 owner spotv4bs only. Fixed exact S8 discovery root and discovery_runs.jsonl completion ledger. Require exit_code=0, same run path and >=24h inactivity for both run and file; protect 24 latest runs. Reject nonregular, symlinks, hardlinks, cross-device and files >=128MiB. Reconstruct CSV exactly using pinned active engine flatten_for_csv and validate both CSV/JSON SHA256 and stable inode/device/size/mtime/ctime twice immediately before unlink. Only CSV can be removed; original JSON/JSONL/READY/ledger unchanged.

Bounded <=12 CSV and <=256MiB allocated per invocation. Fail-closed on mismatch; other separately verified candidates may proceed with partial error status. Re-runs skip already absent derived CSVs. Strict unit runs as spotv4bs, no network, private home, strict filesystem mount with narrow ReadWritePaths to discovery, 768MiB memory, 50% CPU and idle I/O. Separate ~15-minute timer; disabled legacy housekeeping untouched.

This is not delete-by-age: deletion requires complete exact byte reconstruction from a retained primary JSON. It is NOT independent backup or permission to prune primary scanner data/run directories.

## Operator verification and rollback
After reviewed unit deployment run non-root dry-run with installed script and active immutable Python + PYTHONPATH. Confirm systemctl timer active, journal CSV receipts, df free, BS and Web unchanged. To stop new deletions: disable and stop only spot-v4-s8-derived-csv-cleanup.timer; optionally remove its service/script after dependency review. Deleted CSVs can be regenerated from retained JSON using same immutable engine, but rollback does not automatically recreate them.

## Status
Initial source stage: acceptance and deployment evidence to be added after exact-source merge and bounded production canary. Full independent backup/restore and broad JSON/JSONL retention remain separate unresolved storage risks.

## Production deployment acceptance — 1 November 2026

- Source PR #1863 merged SHA 56e540eeb5316f614444f8071d5dc386fee9c829. Exact reviewed script installed as /usr/local/libexec/spot-v4-s8-derived-csv-cleanup-v1.py; S8-only systemd unit and timer installed separately. No immutable S8 source, scanner engine, M21/PAPER/Telegram/BE/LIVE or Web release was replaced.
- Focused regression: **20 PASS** (eight derived CSV safety fixtures plus 12 existing S5/S8 archive/inventory fixtures). Three existing completed runs: 28/28 CSV/JSON pairs byte-perfect reconstruction across all scanned export families. Only the two whitelisted largest CSV exports are eligible for removal.
- Real nonroot dry-run: first complete run_20261012T104339Z, two qualified CSV, 14,065,664 allocated bytes, zero errors. Real controlled deletion by source owner then removed exactly those two derived CSV and verified SHA256 of BOTH retained JSON and discovery_runs.jsonl ledger unchanged; df available increased by 14,151,680 bytes.
- Actual strict systemd one-shot canary (source owner, ProtectSystem=strict, ProtectHome=yes, PrivateNetwork, narrow ReadWritePaths, 50% CPU, idle I/O) removed 12 verified derived CSV, ~109,211,648 allocated bytes, zero errors, no Web PID change.
- Timer enabled and first automatic trigger at 10:53:19 CET succeeded, removing a further 12 derived CSV, ~110,993,408 allocated bytes, zero errors. Next run announced for 11:08:58 CET (17:08:58 WIB); actual 24h cadence has NOT yet been observed.
- Script prints only SHA256/byte names in journald receipts; JSON, JSONL, READY, state ledger and all primary scanner results remain present. The observed scope is **lossless derived-format reclamation**; original raw CSV files are gone, but deterministic recovery from retained JSON was tested. Reversing the timer does NOT automatically restore deleted CSV files.
- This does not reduce 8–10 GiB/day to zero; estimated effect is only the two derived CSV families (roughly 1–2 GiB/day under comparable output composition). Independent storage and approved S8 JSON/JSONL archival retention are still urgently required. Disk remained ~93–94% in the bounded observation.

### Additional bounded backlog cleanup
After successful automatic first trigger, four further manual systemd runs under the same strict sandbox each completed PASS, 12 CSV files each and zero mismatch/errors. Their allocated file bytes were respectively 85,069,824 / 86,024,192 / 58,564,608 / 49,303,552 (sum 278,962,176 bytes). Measured available disk increase across those four runs was 227,540,992 bytes because other S8 producers continued writing during observation.

**Combined scope in this session:** one 2-file owner canary + one 12-file systemd canary + one 12-file automatic timer trigger + four 12-file manual systemd batches = **74 deleted derived CSV files**, combined **513,232,896 allocated file bytes**. Each removal used exact retained-JSON reconstruction and two-phase SHA256/identity checking; journals show zero errors for observed batches. Do not confuse sum of allocated file bytes with a measured net free-space increase.

S8 discovery production code, historical source JSON/JSONL/READY files, state ledger, Telegram, PAPER, BE, LIVE, active Web release and BS timer were not modified. Original housekeeping remains inactive. Source owner-only unit/timer is active for ~15-minute recurrence. This cleanup does not solve JSON/JSONL output growth, and independent backup/storage remains urgently needed.
