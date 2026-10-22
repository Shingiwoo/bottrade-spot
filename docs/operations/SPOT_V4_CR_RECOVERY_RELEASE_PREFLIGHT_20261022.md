# Capital Rotation 1H/D1 release preflight — 22 Oct 2026 (READ ONLY)

## Scope and security boundary

This research-only source reports real closed-bar coverage, normalized-vs-manifest
checkpoint consistency, bounded first recovery tranche, historical source failure
classification, and event-log archive-copy storage eligibility.

**It cannot write history, run network data download, execute a trading order,
schedule a writer, deploy a release, rotate/truncate an active event journal, or
authorize itself.** Both execution_allowed fields always remain false.
Actual D1 and 1H production writes require independent root-only operator
approval, a protected clean exact-SHA checkout, backups and rollback proof.
The existing D1 operator is separate; an equally guarded 1H writer operator
has not yet been authorized.

Run in read-only mode from the reviewed branch:

    python3 -I scripts/spot_v4_cr_recovery_release_preflight_v1.py \
      --data-root /mnt/bottrade-data \
      --runtime-root /home/coin_screener_v4_0_0_rc1_1 \
      --event-root /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_capital_rotation_v1

The preflight reads 120 days of normalized 1H and D1 data for the requested
symbol anchors; initial defaults are BTCUSDT and ETHUSDT. Output is stdout
JSON only. Maximum 10 unique uppercase USDT symbols; no network.

## Fail-closed candle and source checks

- HOLD_MANIFEST_ARCHIVE_MISMATCH: manifest checkpoint differs from actual normalized last bar.
- HOLD_INTERNAL_GAPS: any 120-day missing bar before/equal to checkpoint, even with a tail gap.
- HOLD_NORMALIZED_DATA_QUALITY: duplicate or invalid normalized closed candles.
- HOLD_SOURCE_FAILURES: source errors still unresolved.
- TAIL_GAP_PREVIEW: verified continuous normalized history before pure
  trailing gap; first tranche at most 96 closed 1H bars or 4 D1 bars.

Source failure exceptions are narrow: a historical Binance daily YYYY-MM-DD
1H ZIP with exact NOT_AVAILABLE, integer HTTP 404 and archive date strictly
before the normalized checkpoint day can be classified as historical covered.
Only when the first missing normalized bar starts exactly at checkpoint +1H,
and duplicate and invalid candle counts are zero. Any internal gap, new 404,
other status, malformed entry or D1 ZIP error remains an unresolved HOLD.
No original manifest errors are deleted or rewritten.

## Verified live read-only evidence

At 2026-10-22T06:00:15Z:

| Anchor | 1H missing | Initial 1H tranche | D1 missing | Initial D1 tranche |
|---|---:|---|---:|---|
| BTCUSDT | 389 | Oct 6 01:00–Oct 10 00:00Z, 96 bars | 8 | Oct 14–17, 4 bars |
| ETHUSDT | 389 | Oct 6 01:00–Oct 10 00:00Z, 96 bars | 8 | Oct 14–17, 4 bars |

The latest normalized 1H bar for both is Oct 6 00:00Z. Each 1H manifest
records one 404 for October 5 1H daily ZIP, with the earlier bars fully
covered by normalized data (covered 1, unresolved 0). D1 failures are zero.
**No writes authorized.**

Archive COPY preview: 130.311 GiB free, eligible for storage gate,
0 completed segments, no source rotation/truncation and zero disk reclaimed.
The margin above 130 GiB is just 0.311 GiB: preserve operational headroom.

Existing D1 root-guarded operator preview for Oct 14–17 returned
eligible_at_preview true, zero blockers, execution_allowed false.

## Acceptance

50 Capital Rotation test modules: 393 PASS, 1 skipped, 39 subtests PASS,
0 failures; canonical governance PASS. All source-only and read-only VPS probes.

## Remaining operator-dependent work

1. Independent protected-release review and exact SHA approval; do not bypass earlier write denial.
2. Approved existing guarded D1 tranche October 14–17, then verify original artifacts and rollback proof.
3. Equivalently protected root-only 1H operator with bounded backups of all
   monthly normalized CSVs and manifests, exact SHA, writer exclusion, and rollback.
4. Recheck 1H/D1 tail after each tranche with exact-pair Binance delist guard.
5. Archive COPY separately only with authorization and sufficient space.
   Inventory all downstream readers before true active-log rotation.
6. Do not change READY, PAPER, BE, Telegram, live orders, or trade authority.

## Closed-candle byte-level completeness refinement

Real BTC/ETH 1H and D1 monthly CSVs contain both open_time_ms and
close_time_ms. A read-only audit of all 20,018 stored BTC/ETH rows found
zero close-time mismatches. The rolling monitor now requires the exact
closed UTC bar relation close_time_ms = open_time_ms + interval_ms - 1
inside its 120-day window; a malformed close time does not count as a
valid closed candle and contributes to invalid-data HOLD.

A historical daily ZIP 404 can be deemed covered only when the date also
lies inside the independently verified 120-day window; 404s older than
that window are not assumed covered. The original manifest remains intact.
