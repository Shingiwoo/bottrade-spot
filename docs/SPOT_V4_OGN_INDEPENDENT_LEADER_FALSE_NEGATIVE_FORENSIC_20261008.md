# 8 Oct 2026 OGN Independent Leader Miss — Forensic V1

**Mode: READ_ONLY / RESEARCH ONLY.** No canonical READY, Telegram ARM, BE, PAPER, or live order changes.

## Source-backed facts

- Market Movers ranking history on 8 October 2026: OGN rank **#21 at 06:43 UTC** (13:43 WIB), **#6 NEW_GAINER at 08:13 UTC** (15:13 WIB), **#1 GAINER_STABLE at 08:28 UTC** (15:28 WIB), **#1 GAINER_ACCELERATING at 10:13 UTC** (17:13 WIB).
- Market Movers real-time index (10:58:45 UTC): OGN price 0.03376, 1H +22.611%, 4H +49.247%, 24H +60.609%. This source was available within the existing Fresh Rotation payload.
- Capital Rotation latest_close OGN 0.02202 is **closed historical D1 input** with latest_close_source_at **2026-10-05T23:59:59.999Z**. It is intentional historical memory, NOT a live spot price. Do not rewrite historical D1 memory as live.
- Unified Sonar current_price OGN 0.0208 has price_source PURE_BS, an episode/opportunity anchor. Its same snapshot contains Market Movers current change_24h_pct +60.609%, so the pipeline received current mover evidence but exposed an old anchor as current_price.
- Unified Sonar OGN became NORMAL/EXTENDED as latest dynamic flags and pulse decayed, which does **not** mean the coin was not a realized top mover. Capital Rotation LAGGARD_WEAK derives from a separately weighted historical/live score, not a reliable realtime leader label.
- OGN Sonar had earlier historical pulse episodes on **6 October**, but those do not prove a profitable entry on 8 October. The direct 8 October 15:13 rank change provides candidate discovery evidence; full entry readiness would still require replayed 5M/15M candle close, RS, immediate taker flow, and room at that exact timestamp.

## Root-cause classification

1. **PRICE_SOURCE_SEMANTICS_MIX:** historical D1 `latest_close`, Sonar Pure BS episode `current_price`, and Market Movers live `price` were presented without distinguishing valid usage.
2. **REALIZED_LEADER_VISIBILITY_GAP:** Market Movers observed OGN but pre-gainer/early-only qualification and decaying pulse left the coin without a durable independent-leader watch channel.
3. **ENTRY_EVIDENCE_GAP:** Rank changes alone are discovery, not permission to chase +10–60%; BTC same-clock 1H return, post-breakout retest, buyer flow and room were not reconstructable from latest rank index alone.

## Implemented safe research adapter

New pure module `screener_v33/spot_v4/independent_leader_radar_shadow_v1.py` reads existing market-movers rank index with price and capture timestamp. It classifies:
- EARLY_LEADER_WATCH (1H momentum + ranked + 1H liquidity while 24H still moderate),
- SECOND_LEG_RETEST_REQUIRED (10–25% 24H; no entry without fresh reset),
- EXTENDED_NO_CHASE (>=25% 24H or >=15% 1H),
- DATA_STALE,
- EARLY_LEADER_DATA_INCOMPLETE.

A separate one-shot CLI `scripts/spot_v4_independent_leader_radar_shadow_v1.py` writes an atomic **research-only** sidecar. Missing fresh BTC 1H context is explicitly `BTC_1H_UNVERIFIED`; market leader and BTC-independent leader are not falsely equated. Sonar episode anchor gap is shown, never substituted for live price. Outputs `entry_authorized=false`, `decision_authority=NONE`, `execution_effect=NONE`.

### One-shot sample, 18:15 WIB

- OGN: market price 0.03268, old Sonar anchor 0.0208, divergence +57.12%, EXTENDED_NO_CHASE.
- ERA: market price 0.0745, old Sonar anchor 0.0655, divergence +13.74%, EXTENDED_NO_CHASE.
- WIN: market price 0.00006265, old Sonar anchor 0.00005022, divergence +24.75%, SECOND_LEG_RETEST_REQUIRED.
- BTC 1H source not attached in this run: BTC_UNVERIFIED, **not** a claim of verified independence.
- Market Mover data 131.7 seconds old at execution time and within the 20-minute observational freshness window.

## Operator safety and forward acceptance

- Never promote using historical closed-D1 price, old Pure BS episode anchors, or 24H gain alone.
- No live/paper/BE/Binance API writes and **no recurring timer**. The one-shot script is manual by default and uses existing JSON data; no added API poll or VPS load.
- A future production integration must supply fresh BTC same-clock 1H data, OI and immediate flow freshness, and prove **out-of-sample** earlier discovery, false-positive/CHASE rates and incremental TP1 conversion vs baseline on OGN/ERA/NOM + controls. Do not declare probability or PnL improvement from 8 unit tests.
- Do not delete or rewrite historical Capital Rotation/Unified Sonar snapshots.
