# Capital Rotation P0 — Chronological D1 Tranches (read-only gate)

Date: 2026-10-21, WIB
Change ID: `SPOT_V4_CR_P0_D1_TRANCHE_PREVIEW_20261021`
Stage: **Audit PASS / Source Repair PASS / Tests PASS / Producer Deploy HOLD**.

## Purpose and boundaries

Incremental restoration must never bypass the original DQ1B backfill authority. Keep the frozen existing owner (#1 Market Data & Intelligence / Capital Rotation), use the existing Binance Spot public archive handler only in an independently authorized future release, and create no new collector, timer, trade decision or separate dashboard. The planning utility `scripts/ops/spot_v4_cr_p0_d1_tranche_plan_v1.py` is **read-only on-demand source code**, with **no execution option**. Its `execution_allowed` field is always false, even if the plan and resource checks pass.

The user-mandated sequence applies to **each** tranche: Audit → Repair → Test → Deploy → Verify. On any failure HOLD or rollback; do not claim that a plan or Git merge fixes production bars.

## Verified current source truth (VPS, 2026-10-21)

- 466 D1 symbol directories; 406 last October D1 bars at 2026-10-05 UTC, 60 have no October file (not assumed to be active or missing until taxonomy/universe reconciled).
- The actual BTCUSDT and ETHUSDT archives each contain eight-plus contiguous historical closed D1 bars up to October 5 **across September/October**.
- Existing DQ1B helper `_read_current_daily_cutoffs` previously read only October on Oct 21, because `now-13 days` was still Oct 8. This caused a **false incomplete-8-day status** even though Sep 28–30 existed.
- Bounded source repair changes only month selection to the current and preceding two calendar months; retains canonical close timestamp validation, existing MAX_MISSING_DAYS=4, max 10 symbols, load 1.5, disk 120 GiB, 3 GiB RAM, root-data-path SHA checks and all executor guards.
- Existing source would reject the full 15-day gap even if server resources passed; **do not interpret the read-only tranche plan as an executable authorization**.
- Resource sample load1 1.92→2.30 (above 1.5) and disk free ~116.4 GiB (below 120); still two independent blockers. No request to relax thresholds or delete archived evidence.

## Proposed chronological checkpoints — BTC + ETH proof of concept

| Tranche | Closed UTC D1 dates | Days | Checkpoint |
| --- | --- | ---: | --- |
| T1 | Oct 6–9 | 4 | UTC D1 Oct 9, prior 8 bars contiguous |
| T2 | Oct 10–13 | 4 | UTC D1 Oct 13, prior 8 bars contiguous |
| T3 | Oct 14–17 | 4 | UTC D1 Oct 17, prior 8 bars contiguous |
| T4 | Oct 18–20 | 3 | UTC D1 Oct 20, prior 8 bars contiguous |

This sequence is a **proposal only**. Tranches must not be downloaded/written using current DQ1B CLI because its full-gap guard intentionally blocks. A separately reviewed existing-owner small-batch execution control must prove both the unchanged resource gates and atomic/causal partition merging, explicit operator write authority, protected root source SHA, idempotence, artifact backup/rollback and checkpoint after each tranche. No concurrent global manifest modification or automatic retry.

## How to inspect safely

From an isolated checkout of this source revision (the same Git tree as the planner):

```bash
PYTHONPATH=. python scripts/ops/spot_v4_cr_p0_d1_tranche_plan_v1.py \
    --symbols BTCUSDT ETHUSDT \
    --expected-last-date 2026-10-05
```

The program makes zero network requests and zero storage mutations, returns explicit per-symbol archive checks and each window, and always emits `execution_allowed=false`. The existing DQ1B executor has not been modified to permit an overdue full-gap recovery. Ignore time-inconsistent cached examples: current UTC closed bar date determines the last requested day.

## Tests and release gates

- Existing Bounded DQ1B tests and 11 new targeted tests cover month/year rollover, missing prior month, incomplete bars, expected cutoff mismatch, malformed symbols/timezone, >90-day backlog, 4-day max window, fail-closed execution and immutable original source bytes. **27 focused tests PASS.**
- Strict project governance and docs-sync PASS must precede Git merge.
- **Source-only acceptance is not production restoration:** no active timer, original Capital Rotation producer, Web 8877, READY/PAPER/BE/Telegram or live order changes.
- Actual first tranche: **HOLD** until load/disk pass and separately reviewed guarded resume CLI exists, is source-trusted, and itself passes testing. Do not count planned T1 as downloaded.

## After actual D1 restoration

Even if BTC/ETH become fresh, full 390/406-sector coverage remains unverified. Do not promote P1 7D Sector Breadth before benchmark continuity, member denominator, sector sample coverage and negative controls pass. Keep current Web banner and `NOT_READY` while sources are stale.
