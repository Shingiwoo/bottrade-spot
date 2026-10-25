# ETF Flow -> BTC Reaction V1: research-only

Sources: Farside 15 trading-day immutable ETF evidence, Binance public BTCUSDT 1D / 1H *closed* candles, BTC spot ticker. No X paid subscription or API key. No trading/READY/M7 authority.

**This is NOT a reproduction of Hoteliercrypto's X Subscriber strategy.** Its private thresholds and rules have not been read or verified. Public research has questioned the ability of large ETF inflows to predict future BTC returns (DWF Labs, "Do ETF Flows Predict Where Bitcoin Goes Next?", October 22, 2026). Test both wins and failures; treat sample sizes as small.

Two explicitly distinct tracks:

1. RETROSPECTIVE_DESCRIPTIVE: 15 Farside trading-day flows matched to Binance UTC daily closing price on the same calendar date; subsequent UTC daily closes at +1/+2/+3 days and 72h forward daily candle high/low. **This is NOT a publication-anchored backtest**. Unknown ETF public-report timestamps, source revisions, U.S. sessions and BTC 24h markets cause clock mismatch. Do not call these true +24/+48/+72 post-release returns. Do not infer causality.

2. PROSPECTIVE: Immutable first_seen/<date>.json with first time this *tracker* observes an ETF source hash and Binance spot BTC ticker at that time (not the ETF publication timestamp). 6/24/48/72h from tracker observation, using only closed Binance UTC 1H candles at or after horizon and no more than ~1h late. Otherwise PENDING/SOURCE_GAP. Only begins at actual tracker activation; past events never manufactured into post-publication events. Read endpoint rejects source-hash mismatches.

Research classification per issuer (IBIT, entire ETF market), not actual BTC buying: BURST (+$250M on 1 of trailing 2 trading days or +$500M combined 2d), GRADUAL (positive on at least 3/5 trading days with no +$250M single day in 5), large outflow analogous, otherwise MIXED. These thresholds are research heuristics and have no Hoteliercrypto attribution.

Producer runs in isolated sandboxed systemd timer every 30 min; api/v3/macro-roadmap gains "etf_btc_reaction". Presenter /macro has retrospective table and post-observation 6/24/48/72 tracking; Live Monitor modal has compact comparison. No trade, macro M1/2/3/7, technical entry, or entity flow authority. Existing ETF radar unaffected.

Failure mode: stale source, modified first-seen record, missing/malformed price data, or source mismatch → UNAVAILABLE/STALE, never synthetic success. Immutable snapshot evidence with atomic latest pointer; original first observation remains unchanged.

## 2026-10-25 — Existing ETF→BTC Reaction source and timer production recovery

- **Incident:** old `spot-v4-etf-btc-reaction-v1.timer` `enabled/inactive` after 23 Oct shutdown. The service-specific `97-g1b-macro-independent-binance-rest-hold-20261024.conf` forced the old release `PYTHONPATH` and Binance REST HOLD, unrelated to the original research publisher. Web API returned `STALE/REACTION_REFRESH_OVERDUE`.
- **One issue repair, existing components:** back up/remove ONLY that named ETF Reaction service drop-in, return to installed original `/home/coin_screener_v4_0_0_rc1_1/app` native code with original read-only Binance Spot BTC and ETF flow reference; `systemd daemon-reload` and unit verification. Existing timer restarted unmodified, no new collector, network route, G1B owner, feature, subscription or trading authority.
- **Validation:** 8 focused ETF Reaction tests PASS as `sentinelx` with original module; controlled service run started 2026-10-25T01:12:56Z, `Result=success`, exit 0; published hash-checked evidence `ec348a278126cb2068618bc703abad0846743b6189e3a4ec2496a09338bb7dda`, source ETF trade date `2026-10-22`, computed at `2026-10-25T01:12:56.338155Z`, 2 matured closed-price horizons. Existing Web Macro API HTTP 200 and `etf_btc_reaction.status=AVAILABLE`; all decision/READY/execution effects `NONE`. Original timer active/enabled, with next trigger Sun 2026-10-25 02:30 CET (08:30 WIB). Next natural poll pending.
- **Bounded interpretation:** ETF trade date remains 22 Oct because the validated Farside data source has not published newer eligible 15-day history. The reaction tracker freshly recomputes against the existing verified reference; do NOT call that a 25 Oct ETF trading session, new issuer inflow/outflow, first publication time, or proof of causality. On Monday, separate ETF source/data-quality issue may remain.
- **Rollback:** original unit drop-in/service and scoped historical state checkpoint stored root-only at `/opt/bottrade-spot/rollback/etf-btc-reaction-native-recovery-20261025`; on failure restore only the named service drop-in following writer drain and daemon-reload, then verify source provenance. Do not overwrite more recent valid evidence or any M1/M2/M3/M7 baseline/READY/PAPER/BE/LIVE records.

