# Capital Rotation Rolling Health V1 — 2026-10-22

This is the automated **read-only monitoring** part of the rolling data manager. It does not write market data, query Binance or prune storage. Historical backfill writes were rejected by external safety controls, so a new writer or indirect writer scheduler is deliberately **not** included.

## What the hourly observer does

- Reads normalized compressed candle files and manifests under /mnt/bottrade-data/market/binance/spot/capital_rotation_v1.
- Checks **120 days** of closed UTC 1H and D1 candles for BTCUSDT and ETHUSDT, finds missing/duplicate bars and source failures.
- Counts all manifest checkpoint freshness separately; 604 historical symbols may include delisted/inactive assets, so this is NOT a claim they should all have a latest live candle.
- Generates bounded 4-day catch-up proposals from the existing manifest watermark (six windows maximum and the remaining bars), but **does not execute** them.
- Reports exact storage bytes for normalized, manifests, control, memory and replay. Warn below 130 GiB disk free, critical below 120 GiB. No retention deletion is enabled.
- Outputs compact JSON to stdout and journald. Its FRESH health only describes this observer's BTC/ETH 1H/D1 120-day evidence, **not** the Capital Rotation API decision authority.

## Deployment

Two optional systemd files in deploy/ launch the exact installed script once each hour. The unit runs under the sentinelx account and bottrade-data group, read-only system mounts, CPU 25%, memory 512 MiB, network denied, no privileges, journald only.

Run focused regression tests plus existing history/backfill-dry-run regressions before install. Existing production D1 normalized files, Web, PAPER, BE, Telegram, historical backups, and timer cadence are left unchanged.

## Root-cause evidence

At 2026-10-21 23:57 UTC BTC/ETH 1H manifests stopped 2026-10-06 00:00 UTC, 382 1H bars behind, 120-day coverage 86.74%. BTC/ETH D1 stopped 2026-10-13, 7 D1 bars behind on Oct21 UTC, 120-day coverage 94.17%. 466 historical manifests with checkpoint in each interval were stale, while 138 have no checkpoint; caution about inactive symbols applies. The full compressed normalized directory occupies only around 161 MiB, so do not throw away valuable closed candle history as a storage measure.

## Safe followup, not in this release

Separately authorize the **existing** guarded writer, then install an updater that resumes checkpoint hourly/daily and catches >7-day gaps through official archive+REST source provenance. Preserve minimum 120-day active coverage; keep older closed candles compressed for backtesting and archive old replay/cache only after independent proof of unused data. Do not bypass the current control-plane denial.

## Rollback

Disable the newly created rolling-health timer. No writer, existing timers, market state or BE code needs rollback because none is changed.

## Additional manifest/archive reconciliation (source candidate 22 Oct)

The read-only health scanner now reports latest_normalized_open_utc and
first_missing_open_utc from actual compressed closed-candle partitions.
Each BTC/ETH anchor has an explicit recovery_status independent of the
manifest-only missing_since_checkpoint count.

Catch-up preview windows are included only if the manifest checkpoint
equals the latest normalized closed candle and there are no invalid
partitions or duplicate bars. If checkpoint and bytes disagree, a future
checkpoint is found, or an internal hole is present, status is HOLD_*
and windows=[]. Such cases need causal source review, not blind tail replay.

Actual read-only check at 2026-10-22 04:29:48 UTC:
BTCUSDT and ETHUSDT both report TAIL_GAP_PREVIEW for 1H and D1.
Normalized and manifest latest 1H: Oct 6 00:00Z; D1: Oct 13 00:00Z.
Each anchor has 387 missing 1H and 8 missing D1 closed candles.
First missing 1H: Oct 6 01:00Z; D1: Oct 14 00:00Z.
Disk free 120.252 GiB (WARN) vs critical limit 120 GiB.

Preview is NOT evidence of production writer permission. Source-only.
No normalized data, scheduler, trading authority or live pipeline changed.

## 22 October source failure classification and interior hole correction

The updated read-only health gate now refuses a 1H/D1 tail tranche if a
normalized closed candle is absent at or before the latest confirmed
normalized checkpoint, even when additional candles are missing at the tail.
Unresolved source failure entries also hold the tranche.

One strictly limited exception recognizes old 1H Binance daily ZIP HTTP 404
(status NOT_AVAILABLE, source_key daily:YYYY-MM-DD, integer http_status 404)
when its day is before the checkpoint day AND every preceding 120-day
closed normalized candle is present with no duplicates/invalid rows.
The original failure remains in manifest, reported as historical covered
rather than deleted. Unknown or recent errors always HOLD.

Live read-only at 2026-10-22T06:00:15Z: both BTCUSDT and ETHUSDT have
one historical October 5 1H ZIP 404, classified covered=1 unresolved=0.
Both verified 1H tails begin Oct 6 01:00Z, with 389 missing closed bars.
Both D1 tails begin Oct 14 with 8 missing bars. No source writes performed.
See docs/operations/SPOT_V4_CR_RECOVERY_RELEASE_PREFLIGHT_20261022.md.

## Exact close-time and bounded historical failure evidence

Additional regression requires close_time_ms equal open_time_ms + step_ms - 1.
Invalid close times are excluded from valid candle coverage and trigger
normalized-data hold. Historical Binance 1H daily ZIP 404 entries may be
treated as covered only if their day lies within the observed 120-day
window and full normalized pre-tail continuity is proven.
Read-only audit of 20,018 real stored BTC/ETH 1H/D1 bars found zero
close-time mismatches. No compressed source files were changed.
