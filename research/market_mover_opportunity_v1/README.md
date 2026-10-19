# Market Mover Opportunity Journal R1 — Research Shadow

**Owner:** isolated research observer. **Authority:** NONE. **Orders/READY/PAPER/Telegram:** no effect.

## Why
On 19 Oct 2026 at about 05:00–05:40 WIB, six coins (ALT, OSMO, SENT, ENA, ERA, AMP) were discovered by observing Market Movers 4H / 24H while interpreting a **mixed / defensive, conditional BTC macro forecast**. We need to reconstruct the actual *discovery-time* context before judging outcomes. A rising 24H winner is not necessarily a good entry now.

## Per-minute causal journal
- Fetch existing **live** Binance Spot Market Movers GET, each window 1H/4H/24H, 10 gainers and 10 losers. Only fresh and ready ticker snapshots admitted.
- Persist each minute's actual Top 10 **rank, price, percent changes, quote volume, event time** in SQLite WAL.
- Record **first-seen per coin/window/side/WIB day**. The recorder's first 30 minutes are flagged `bootstrap_censored` because some coins were already in Top 10 before recording started.
- Freeze BTC **5M closed price, 15M and 1H return, current BTC-led/mixed/risk-off regime**, ETH/BTC, available USDT market-share proxy quality, and current as-of **weekly macro forecast baseline ID and conditional bull/bear switches**.
- Weekly macro baseline is accepted **only after both real `generated_at` and pointer `activated_at`**, regardless of calendar `valid_from`. For example the V2 baseline of 19 Oct was generated at **08:21 WIB** and activated at **08:24 WIB**, **not** available to an observer at 05:40.
- Optional operator-recorded user BTC thesis can be imported with its **real first-evidence registration time**, not backdated to an earlier date merely because its content says so. Macro forecast remains **a conditional risk context, not an executable entry signal**.
- Independently fetch public Binance Spot prices for all ranked and pending candidates + BTC. Record observed tick at collection time, including coins that have **left Top 10**, so later outcome is not biased toward survivors.
- After 15/30/60/120 real minutes, record sampled last return, sampled max favorable excursion (MFE), sampled adverse excursion (MAE), BTC-relative return, completeness. Do not treat high wick in historical candle as available at discovery. Missing quotes, gaps >190 sec, or bootstrap period are **CENSORED**, never positive hit.
- Candidate time-of-day statistics are grouped by WIB hour, **BTC regime and as-of macro thesis**. De-duplicate coin/day across multiple rank windows. Minimum **30 complete discoveries and 5 distinct dates per bucket** before displaying a provisional best hour.
- Results are **observational performance**, not executable net trading P&L. Sampled MFE may miss intra-minute extremes. No slippage, spread, latency or fees modeled.

## One-shot isolated CLI
```bash
python3 -m research.market_mover_opportunity_v1.recorder capture
python3 -m research.market_mover_opportunity_v1.recorder status
python3 -m research.market_mover_opportunity_v1.recorder candidates --window 4h
python3 -m research.market_mover_opportunity_v1.recorder candidates --window 24h
python3 -m research.market_mover_opportunity_v1.recorder report --horizon 60
python3 -m research.market_mover_opportunity_v1.recorder report --horizon 120
python3 -m unittest research.market_mover_opportunity_v1.test_recorder -v
```

Default database: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_market_mover_opportunity_journal_r1/journal.sqlite3`. The observer **must** run on a one-minute schedule with one process at a time, and with separate `WorkingDirectory` set to an approved root-owned, pinned Git release. No shared trade producer modification. If the Web endpoint/Binance/macro data is stale, fail or mark unavailable; do not silently extrapolate.

A dedicated systemd timer may be commissioned only after deployment gate. Verify source trust, root-owned repo, WAL permissions, JSON capture outcomes, 1-hour no-gap cadence, a day of sample collection and undo path. Research reports should initially show `recommended_hour:null` / `INSUFFICIENT_SAMPLE`.

## Historical 19 Oct anchor
Original user BTC macro analysis (context around 05:04 WIB) described BTC **NEUTRAL–BEARISH / RECOVERY_UNCONFIRMED** with mixed defensive macro conditions and conditional levels: sustain 81,760 → test 82,295 → 82,940; loss of 80,684 → risk of 80,000–79,800. The original transcript was first surfaced as a file at approximately **05:20 WIB**; recording that text is not proof that all 05:00 observations already possessed it. This study should not mix it with the weekly VPS baseline published at 08:24.

**Best historical scanning hour has not yet been statistically established.** The 19 Oct 05:00–05:40 incident is an important test case, not a general market-hour rule.

## Release boundary
R1 should first run as an isolated **shadow research recorder**, not on the Web/engine event loop, and without access to exchange account credentials. No automatic promotion to READY, PAPER, BUY or Telegram. A later Web report can show sample counts, first-seen timeline and candidate alerts only once the causal recorder is independently validated.

### Existing research cadence (NO NEW TIMER)
Architecture freeze prohibits a new independent scheduler, collector authority or timer. The research journal will use the **existing** `spot-v4-research-feed-v2.timer` every-minute cadence. A failure-isolated `ExecStartPost=-...` hook runs one bounded `capture` operation after the normal research feed publisher (without changing its ExecStart or schedule). The hook reads the local P8 public Market Movers and regime endpoints, plus verified BTC macro, and writes only its own SQLite research DB. Exact pinned Git SHA root-owned research source, no new unit/timer.

To disable: remove only the research-feed drop-in, run `systemctl daemon-reload`; leave the base timer, base publisher and journal data untouched. Verify source and runtime, hook time <15 sec, no publisher regression.

### Reading results
Use `candidates --window 4h` or `--window 24h` to list WATCH-only leads. `report --horizon 60` calculates WIB-hour statistics, but the recommended hour is null until 30 complete observations across five days per BTC-regime and as-of-macro group. This is discovery research, never an entry command.
