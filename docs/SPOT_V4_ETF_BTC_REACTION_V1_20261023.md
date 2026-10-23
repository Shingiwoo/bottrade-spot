# ETF Flow -> BTC Reaction V1: research-only

Sources: Farside 15 trading-day immutable ETF evidence, Binance public BTCUSDT 1D / 1H *closed* candles, BTC spot ticker. No X paid subscription or API key. No trading/READY/M7 authority.

**This is NOT a reproduction of Hoteliercrypto's X Subscriber strategy.** Its private thresholds and rules have not been read or verified. Public research has questioned the ability of large ETF inflows to predict future BTC returns (DWF Labs, "Do ETF Flows Predict Where Bitcoin Goes Next?", October 22, 2026). Test both wins and failures; treat sample sizes as small.

Two explicitly distinct tracks:

1. RETROSPECTIVE_DESCRIPTIVE: 15 Farside trading-day flows matched to Binance UTC daily closing price on the same calendar date; subsequent UTC daily closes at +1/+2/+3 days and 72h forward daily candle high/low. **This is NOT a publication-anchored backtest**. Unknown ETF public-report timestamps, source revisions, U.S. sessions and BTC 24h markets cause clock mismatch. Do not call these true +24/+48/+72 post-release returns. Do not infer causality.

2. PROSPECTIVE: Immutable first_seen/<date>.json with first time this *tracker* observes an ETF source hash and Binance spot BTC ticker at that time (not the ETF publication timestamp). 6/24/48/72h from tracker observation, using only closed Binance UTC 1H candles at or after horizon and no more than ~1h late. Otherwise PENDING/SOURCE_GAP. Only begins at actual tracker activation; past events never manufactured into post-publication events. Read endpoint rejects source-hash mismatches.

Research classification per issuer (IBIT, entire ETF market), not actual BTC buying: BURST (+$250M on 1 of trailing 2 trading days or +$500M combined 2d), GRADUAL (positive on at least 3/5 trading days with no +$250M single day in 5), large outflow analogous, otherwise MIXED. These thresholds are research heuristics and have no Hoteliercrypto attribution.

Producer runs in isolated sandboxed systemd timer every 30 min; api/v3/macro-roadmap gains "etf_btc_reaction". Presenter /macro has retrospective table and post-observation 6/24/48/72 tracking; Live Monitor modal has compact comparison. No trade, macro M1/2/3/7, technical entry, or entity flow authority. Existing ETF radar unaffected.

Failure mode: stale source, modified first-seen record, missing/malformed price data, or source mismatch → UNAVAILABLE/STALE, never synthetic success. Immutable snapshot evidence with atomic latest pointer; original first observation remains unchanged.
