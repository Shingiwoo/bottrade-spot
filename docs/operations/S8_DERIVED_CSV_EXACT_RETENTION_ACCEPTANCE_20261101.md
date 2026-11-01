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
