# Capital Rotation P0 — Canonical archive downloader true dry-run no write

Date: 2026-10-21 WIB.
Change ID: `SPOT_V4_CR_P0_CANONICAL_BACKFILL_DRYRUN_NO_WRITE_20261021`
Status: Audit PASS / Repair PASS / Test PASS / protected source staging pending; DATA WRITER HOLD.

## Audit
The existing one-shot Capital Rotation canonical Binance Spot history downloader `scripts/spot_v4_capital_rotation_backfill_v1.py` executes `atomic_json(state_root / "universe.json", universe)` before checking `--dry-run`. Thus even an apparent inspection with `--dry-run` creates directories or overwrites producer receipts. This violates intended read-only inspection when auditing an original D1 replay/recovery. The default actual backfill behavior still needs to write its universe manifest before downloading.

## Repair
- Wrap only the universe manifest writer in `if not args.dry_run`.
- When dry-run, explicitly print `UNIVERSE_MANIFEST=NOT_WRITTEN_DRY_RUN` and `UNIVERSE_MANIFEST_WOULD_BE=<path>`; existing plans and printed model/authority metadata remain.
- Do not change downloader intervals, Binance source, sidecar, backups, resource/load/disk/RAM/4-day gate, READY, PAPER, BE, Telegram, live orders, Web, or cron. All source code remains within the existing Market Data & Intelligence/Capital Rotation owner.
- Dry-run with explicit symbols neither fetches market data nor makes filesystem writes. Don't use automatic universe discovery (no --symbols) when claiming zero network.

## Tests
New isolated CLI tests spawn the existing application Python in isolated -I mode with explicit BTCUSDT/ETHUSDT, bounded Oct6–9 D1 window and temporary paths; assert (a) no directories/files created, (b) preexisting universe.json and latest_summary.json bytes unchanged, (c) correct dry-run receipt output.
60 focused tests PASS across historical backfill, original DQ1B guard, new protected 1–4-day operator and source planner.

## Deployment and verify
Exact reviewed immutable root-only source staged under /opt/spot-v4-trusted-releases after Git merge, import/CLI tests there, confirm no original /app PAPER runner or research files changed, archive/manifests hashes unchanged and Web health HTTP200.
**D1 production writes stay HOLD** until both disk free>=120 GiB and load1<=1.5, RAM>=3GiB, source+8 closed bars and checkpoint pass, protected execution gate/rollback PASS.
As of latest VPS audit, free disk ~117.85 GiB, load fluctuated 1.19–1.90, QA groups 1–5 retired after lossless archive; group6 source deletion denied (do not bypass); groups7–8 unarchived; no log deletion or forced logrotate.
