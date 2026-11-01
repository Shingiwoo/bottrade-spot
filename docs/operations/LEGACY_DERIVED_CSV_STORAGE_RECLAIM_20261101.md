# Legacy discovery derived CSV storage reclaim — 1 November 2026

## Why narrow cleanup
The 387 GB ext4 VPS was at 360 GB used (~93–94%) with rapid 8–10GiB/day canonical S8 discovery generation. Separate from S8, 457 legacy run directories (15–21 October) occupy ~47GiB; these are NOT older than the requested 60-day age retention boundary of 1 September. Broad cleanup is still prohibited without coherent backup and restore.

Legacy completed-run ledger /home/coin_screener_v4_0_0_rc1_1/state/discovery_runs.jsonl contained 6,508 distinct successful completed run receipts, although many old run directories are already absent. The old root is not the active S8 producer root. Inactive legacy housekeeping timer contains a destructive keep-24 rm -rf and was NOT enabled.

Three old finished runs had six out of six byte-identical reconstructions of the exact two derived CSV exports from retained JSON using trusted screener_v33.engine.flatten_for_csv (S8 pinned source): hasil_screener_v3_3.csv and hasil_gainer_diagnostic_v3_3.csv. Source path searches found no live internal Python reader requiring those exact CSV exports. Other CSVs, JSON, JSONL, READY, BS, trading evidence and ledger are not cleanup targets.

## Scoped implementation
- scripts/ops/spot_v4_legacy_derived_csv_cleanup_v1.py copies the already accepted S8 exact reconstruction algorithm, bound to fixed legacy discovery root and its root-owned completion ledger; MUST run as root because that tree is root owned. No arbitrary root path at production.
- Dry-run by default. --execute is explicitly required. Uses only exact CSV export filename whitelist; JSON originals survive.
- Require successful completion ledger evidence and exact absolute output_dir, protect latest 24 runs, require minimum 72 hours age for run and BOTH files; reject symlinks, hardlinks, special files, cross-device, oversized files and changed inode/size/mtime/ctime.
- Reconstruct pandas CSV from JSON and compare SHA256 of complete bytes. Repeat reconstruction and stat proof immediately before unlink. On any mismatch or parse error, that CSV is not removed.
- Bounded 48 CSV and 1GiB allocated per invocation. JSON receipts record source run, filename, old hash and bytes. No deletion of a directory, JSON or JSONL is ever attempted.
- A dedicated oneshot unit is network-disabled, runs root with CapabilityBoundingSet empty, ProtectSystem=strict, ProtectHome=read-only, ReadWritePaths ONLY /home/coin_screener_v4_0_0_rc1_1/discovery, 50% CPU, idle I/O and 1GiB memory max. Timer ~15 minutes, wholly separate from S8 canonical producer and inactive destructive housekeeping.
- Script source is in Git; exact merged-code deployment requires source parity check, eight fixture tests, static systemd verification, bounded two-CSV production canary with SHA256 of JSON and legacy ledger unchanged, production service acceptance, and Web/BS canaries.

## Rollback and limitations
Disable only spot-v4-legacy-derived-csv-cleanup.timer and unit. Already removed derived CSV can be deterministically regenerated only from its retained JSON using the immutable pinned scanner engine; disabling timer does not restore CSV files automatically. This is **not** independent backup of the original JSON/JSONL and does not authorize deletion of legacy or S8 run directories.

## Live evidence
Exact source deploy/canary and measured reclaimed disk bytes are added as separate acceptance once verified. No broad discovery retention is enabled.
