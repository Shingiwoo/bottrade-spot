# S8 compact JSON flag forwarding correction — 1 Nov 2026

## Observed production mismatch
Initial source PR #1865 enabled scanner --compact-json but the deployed S8 native launcher passed only --omit-csv even though the S8 service environment contained BOTH opt-ins. Live process argv was observed and confirmed: --omit-csv true, --compact-json false. Therefore **the initial deployed change is CSV omission only**; no new compact JSON output had been proved. Do not claim compact-output success from initial release a6c0f75b.

## Correction
One S8 native launcher conditional now forwards --compact-json only when SPOT_V4_S8_DISCOVERY_COMPACT_JSON=1; default behavior remains unchanged. Pure-BS EXPECTED_BLOBS pins the new launcher Git SHA. A new runner-captured fixture verifies both flags are present under explicit opt-ins and absent by default. This is only scanner file-format behavior, no strategy/READY/PAPER/Telegram/BE/LIVE or external market API changes.

## Production acceptance
Use an immutable exact-merged-SHA S8 release and a versioned Web-independent unit override, retaining old release for rollback. Test natural completed scanner run output: zero result CSV, compact JSON byte-for-byte, original incremental JSONL/READY readable, successful BS/Pure/Fresh operation, and Web healthy. No forced concurrent writer or deletion of historical JSON/JSONL. Initial deployed opt-in remains unproven for compact JSON until this test passes.

## Exact deployment and observed canary outcome
- Source PR #1867 merged as ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251.
- Corrected immutable release installed at /opt/bottrade-spot/releases/ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251. It is copied from the a6c0f75b initial storage-opt-in stage with 3555 files byte-identical; exactly two new source files replaced with verified merged Git content (native discovery launcher and Pure-BS source blob pin).
- Python Pure-BS source_parity on corrected release: ALL THREE expected blobs PASS, including new launcher hash bef8c1651fffaef53cdafeb1237c4aebfa96fa5a.
- Focused 62 regression tests PASS, including runner-captured real run_cycle command with both --omit-csv and --compact-json under the two env opt-ins and neither flag by default. No market-data or order API changes.
- A subsequent S8-only systemd override zz...-m37-compact-forward-20261101.conf was added 2026-11-01 11:26:30 CET, selecting corrected exact-SHA app, PYTHONPATH and trusted venv. Original S8 source owner, existing strict FS sandbox, network boundaries, active timer and opt-ins were unchanged. No running writer forcibly restarted.
- First live native scanner canary from PRE-correction release a6c0f75b was run_20261101T102009Z. Its discovery cycle status PASS, 0 CSV files, all 3 JSONL files present, but 7/7 result JSON files were still pretty-printed (compact_json_files=0), as expected from the missing flag. Its bytes MUST NOT be represented as compact production results.
- **Corrected-release full native-run canary NOT YET OBSERVED** in this 20–30-minute bounded session. Accepting CLI/fixture tests and source SHA parity is not equivalent to verifying a completed full market scanner cycle. This remains a mandatory follow-up before declaring 39% savings live.
- No deletion of legacy S8 JSON/JSONL or historical run directory. Disk remains ~93%, and the original 8–10GiB/day rate is still a storage-risk baseline. Do not advertise full resolution.

## Operational rollback
Only if corrected native cycle or downstream consumer fails: remove the newest zzz...-m37-compact-forward-20261101.conf from the S8 unit drop-in directory and systemctl daemon-reload, preserving currently active process natural drain. This falls back to a6c0f75b CSV-only source. To restore pre-session e82dba9 source, additionally remove zzz...-m37-s8-storage-20261101.conf and reload. Verify systemctl show ExecStart, exact S8 source SHA, spotv4bs UID, read-only network restrictions, BS timer status, Web health and preservation of all run data. Never delete a partially written run or restart BS during an active scan solely to change storage settings.
