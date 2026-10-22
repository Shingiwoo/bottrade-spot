# L4 — FAST 15m Exact Source Gate (22 October 2026)

**Scope:** existing Unified Opportunity / native Pattern-Lane WATCH, source-only.
**Decision:** TESTED_SOURCE_REPAIR / NO LIVE PROMOTION / P5 FORWARD HOLD.

## Issue confirmed in Git at base `209af1774cfdc5c16fa0b5d0ac72eb24347f47f7`

`build_lane_pattern_confluence_watch_v1()` accepted an *embedded*
`native_htf.timeframes["15m"]` because it copied every timeframe from the
higher-timeframe source with `frames = dict(frames)`. The FAST validator could
therefore return `PASS_OBSERVATIONAL` even **without** the optional separately
attested `fast_15m` source. This violated the existing contract that current
FAST 15m observation must carry **same symbol, Opportunity ID, Market Context
ID, episode index, as-of, causal close and no-execution flags**.

This is a testable *provenance bypass* of WATCH evidence admission, not proof
that real exchange candles, READY or LIVE orders were manipulated.

## Minimal change

- Sanitize native HTF before lane evaluation: remove any native `15m`
  timeframe (expected HTF owns `1h`, `4h`, `1d`).
- Only the existing independently validated `fast_15m` packet can supply
  `frames["15m"]`; it must pass exact episode/Market Context/time/ownership
  checks and the existing 14-pattern closed-candle/anchor verification.
- Missing or mismatched FAST source => `FAST=PARTIAL`, with
  `15m:DATA_UNAVAILABLE` or `15m:INVALID_FAST_SOURCE_OR_EXACT_IDENTITY`.
- MEDIUM and SWING retain valid independent HTF evidence; neither is
  invalidated by FAST failure. The native source projections do not publish
  injected `15m` pattern labels, and all READY/PAPER/Telegram/BE/LIVE flags
  remain false.
- No new lane, strategy matrix cell, scanner, scheduler, network endpoint,
  pattern detector, trade authority or separate owner.

## Regressions

1. Native HTF `15m` injection alone cannot promote FAST WATCH.
2. Genuine separately attested FAST 15m packet still completes FAST WATCH.
3. Stale external episode cannot silently fall back to embedded 15m.
4. `1h` confirmed pattern cannot substitute for missing 15m confirmation.
5. Higher-level native Pattern source does not project injected 15m evidence,
   while MEDIUM / SWING remain intact.

QA: 30/30 focused source tests PASS; 184/184 across 10 related
Pattern/Lane, lifecycle, timing and provenance suites PASS before merge.
Documentation/governance and exact merged SHA must be checked separately. Existing historical P1 stage timeout test expects
55s while current runner uses 70s; this unrelated baseline mismatch is not
silently attributed to the FAST gate.

## Validation and promotion boundary

SOP-ANALISIS-CRYPTO-v2.1 remains primary; v2.2 entry timing addendum is
observational. Binance Spot official `GET /api/v3/klines` supports the 15m
interval and close timestamps; this change **does not** alter Binance
requests, close-bar finality implementation or market-data broker.

Next steps: verify exact-commit isolated replay with authentic 15m source,
subsequent movement-stage/Generation causal alignment, independent FAST
forward detection/false-alert metrics, and Web WATCH rendering before
allowing any production writer upgrade. Do not modify current canonical
READY, BE, LIVE or Telegram routing as a workaround.

Canonical objective: one Opportunity lifecycle, separate FAST/MEDIUM/SWING
observations, and exactly one canonical trading owner. This patch improves
L4 provenance integrity only, not predictive accuracy or profitability.
