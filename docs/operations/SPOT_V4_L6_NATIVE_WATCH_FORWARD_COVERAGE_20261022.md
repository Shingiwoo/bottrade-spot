# L6 Native WATCH forward-attribution coverage — 2026-10-22

Scope: existing Web read model only. SOP v2.1 primary; v2.2 timing RECHECK experimental shadow, not READY.

## Audit
VPS UID979 S8 Native WATCH: 26 signed observational receipts on 17 symbols, 16 recent and 89 historical pattern confirmations by six-closed-bar heuristic. These are not 26 independent trades. Stage cycle at 05:26:07Z: 5 checked, 0 appended; blockers NO_CAUSAL_NEW_STAGE_EVENT=3, PHASE3_GENERATION_EXACT_CAUSAL_JOIN_FAILED=2. Native WATCH appended 3 of 5. Web deliberately reports movement_stage_current=None; no exact Generation v2.2 RECHECK join is published. Thus **Stage → Pattern → Timing → entry outcome has zero causally attested samples**. No win rate or profitability is established.

Binance public Spot 5m closed candle pilot (non-random four receipts, no fills, fees or entry validity): first closed 5m bar at or after receipt+15m compared to latest 5m close available at receipt. APTUSDT at 04:19:19Z: -0.189%; XRPUSDT at 04:41:31Z: +0.394%; AUSDT at 04:41:31Z: +0.848%; CAKEUSDT at 04:41:31Z: +0.273%. APT +1h +0.025%; other +1h horizons were not yet mature. No sampled receipt had a recent bullish Pattern; this is not a statistically valid experiment. Public endpoint: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market

## Repair and safety
Existing candidate reconciliation gains native_watch_forward_quality_coverage (read-only). It reports current WATCH observation denominator and distinct Generation count, timeframe-specific recent/historical bullish/bearish evidence, and explicit Stage NOT_PUBLISHED / Timing NOT_JOINED coverage blockers. It always refuses a forward **entry outcome** or performance claim without the missing causal links. No added scheduler or market requests, no mutation of signed native receipt or any READY/PAPER/BE/LIVE/Telegram service.

Admission: tests (including malformed counts, duplicate Generation, absence), exact current S8 Web regression, documentation/governance, then immutable Web-only release and HTTP200 FRESH with rollback. If tests or source/owner fails, HOLD. Next roadmap step requires real Stage transition, v2.2 RECHECK and canonical decision evidence per exact opportunity/episode/Generation; negative controls and full market universe denominator before promotion.
