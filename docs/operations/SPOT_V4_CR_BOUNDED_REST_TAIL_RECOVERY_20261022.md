# Capital Rotation — Bounded REST Gap Recovery (22 Oct 2026)

## Scope

The canonical Capital Rotation 1H/D1 archives can be stale by more than seven
days. The history producer previously skipped REST catch-up once the last
archived bar was older than seven days, including for BTCUSDT and ETHUSDT.

This change makes the window **opt-in and bounded**:

- The default remains 7 days; existing callers do not change behavior.
- The low-level producer can accept `rest_tail_max_days` in the range 1–30.
- The public backfill CLI only accepts 8–30 days when explicit `--symbols` are
  provided, `--workers=1`, `--force` is absent and REST tail is enabled.
- A real write still requires successful **exact-pair Binance Spot delisting
  preflight** and the existing externally authorized deployment/operator path.
- Closed UTC candles and source provenance remain unchanged; no READY, PAPER,
  BE, Telegram or order path is modified.

## Example: dry-run only

```bash
python3 -I scripts/spot_v4_capital_rotation_backfill_v1.py \
  --data-root /mnt/bottrade-data \
  --start 2026-10-06 --archive-end 2026-10-06 \
  --symbols BTCUSDT --intervals 1h \
  --workers 1 --rest-tail-max-days 30 --dry-run
```

The above command does not call Binance and does not write files.

## Safety boundary

This is a **source-only compatibility fix**. It does **not** grant permission to
write historical partitions, automate a previously rejected writer, invoke
the privileged guarded D1 operator, or rotate/delete production data. Do not
schedule an indirect writer to bypass control-plane denial.

Required before production write activation:

1. Explicit operator review and approval for a canonical updater service and
   root-only backed-up, verified write operation.
2. Verified official D1 tranche gate with exact source SHA and checkpoint;
   1H requires equally strict backup, writer locking and rollback.
3. Full CI regression, isolated replay, external control-plane authorization,
   exact-commit deploy and runtime verification.
4. Once historical BTC/ETH 1H/D1 gaps are repaired, enable a legitimate
   scheduled updater with post-close checks, per-symbol delisting eligibility,
   bounded catch-up, resource gates and alerting.
5. For storage, inventory `events.jsonl` (3.5 GiB as of this audit) and
   downstream readers before implementing lossless event segmentation/retention.
   Never truncate an active append-only log or prune canonical compressed
   OHLCV archives as a shortcut.

This source fix is not a claim that Rolling Data Manager auto-updates or
automatic storage rotation are active.

## Read-only storage visibility

The existing hourly health monitor now reports the size of the active
Capital Rotation `events.jsonl` outside the normalized candle tree. Values are
`null` if the file is absent or unreadable; missing is not treated as zero.
A 2 GiB size flag warns that future event-log archival must be designed with
reader compatibility and exclusive-writer coordination. No file rotation,
truncation, deletion, or additional scheduler is enabled by this change.
