# Capital Rotation — Bounded REST Gap Recovery (22 Oct 2026)

## Scope

The canonical Capital Rotation 1H/D1 archives can be stale by more than seven
days. The history producer previously skipped REST catch-up once the last
archived bar was older than seven days, including for BTCUSDT and ETHUSDT.

This change makes the window **opt-in and bounded**:

- The default remains 7 days; existing callers do not change behavior.
- The low-level producer can accept `rest_tail_max_days` in the range 1–30.
- The public backfill CLI only accepts 8–30 days for 1–10 unique explicit
  `--symbols`, `--workers=1`, no `--max-symbols` truncation, no `--force`, and
  REST tail enabled.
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

## 22 October acceptance and runtime audit (read-only)

**Repository/source validation:** isolated GitHub-branch clone on SentinelX host
`control-plane`; application Python environment with pytest installed into
an isolated worktree-only target directory. The complete set of 48 Capital
Rotation/D1 test modules reports **351 passed, 1 skipped, 39 subtests passed**.
No failing test remains. A pre-existing assertion for HTML asset JS `v=6`
was corrected to `v=8` (already on `main`).

**Runtime read-only observer at 2026-10-22 03:22 UTC:**

| Evidence | BTCUSDT | ETHUSDT |
|---|---:|---:|
| Latest 1H manifest open | 2026-10-06 00:00Z | 2026-10-06 00:00Z |
| Missing 1H closed bars | 386 | 386 |
| 1H rolling coverage | 86.60% | 86.60% |
| Latest D1 manifest open | 2026-10-13 00:00Z | 2026-10-13 00:00Z |
| Missing D1 closed bars | 8 | 8 |
| D1 rolling coverage | 93.33% | 93.33% |

Active event log size: 3,688,678,590 bytes (≈3.44 GiB). Disk free:
121.534 GiB, in the existing 120–130 GiB **WARN** band. Total normalized
compressed OHLCV was 169,138,681 bytes. Retain compressed history; it is
not the source of the disk pressure.

**Official D1 operator preview:** BTC/ETH 2026-10-14–17 tranche has valid
eight-bar continuity, no preview blockers, and resource checks passed at
03:22:50 UTC. The operator explicitly returns `execution_allowed=false`.
This is not write approval. Resource conditions can change between preview
and attempted execution.

**Production status:** data remains STALE. No writer, scheduler, Web API,
PAPER, READY, BE or order state was modified in this patch. The previous
control-plane denial still applies. The full updater/automatic log-rotation
deployment remains pending the separate operator-authorized release gates.

## Read-only 1H/D1 recovery release preflight extension

A separate source-only tool, scripts/spot_v4_cr_recovery_release_preflight_v1.py,
builds a bounded initial recovery plan without importing or invoking any
writer. 1H first tranche is at most 96 closed hours; D1 is 4 closed days.
At Oct 22 06:00Z both BTC and ETH first 1H window is Oct 6 01:00 through
Oct 10 00:00 UTC; D1 first window Oct 14 through Oct 17 UTC.
The latest result reports source_failure_review covered=1 unresolved=0
for each 1H anchor (historical Oct 5 daily ZIP 404 with complete normalized
hourly coverage) and 0 D1 failures. Operator execution_allowed is always
false; previous denied production write gate is unchanged.
