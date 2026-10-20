# R2 — S6/S7 price lifecycle read-only bridge, 20 October 2026

Authority: RESEARCH_ONLY. Stacked on PR #1324, with upstream S6 PR #1252 and S7 PR #1254 still DRAFT, not promoted or merged.

R2 imports only existing R1 and accepts externally produced exact-source S6/S7 results. It does not create a new regime detector or implement the experimental S6/S7 generators. S6 emits confirmed 5x5 15m geometry regime. S7 emits closed-bar 5m price location, 15m/5m events, parent and child failure observation. R2 validates exact generation, observed cutoff no later than original READY, source model/version, experimental profile, no mutation flags and S6/S7 regime coherence. BTC 1m/3m/5m source receipts still pass via R1 unchanged; real BTC micro producer and ERA replay are not yet connected.

R2 fills only 15m regime and 5m location. Phase BASE_FORMATION, demand/supply zone type, other timeframe regime, actual orderflow and 1m/3m micro status remain UNKNOWN until source data confirms them. Midrange range/compression is flagged but NEVER blocks GMX or changes READY. S7 parent/child failure can recommend reevaluation by existing BS Qualification; it is NOT an invalidation or post-READY event. Post-READY revalidation requires an identity-bound new decision-time stream, not backdating into historical plans.

QA: bounded original GMX/GTC/AMP/EDU immutable signal fixtures plus synthetic S6/S7 envelope tests. These are contract tests, NOT real S6/S7 source-output replay or financial outcomes. Respect source chronology: last 5m close <= S7 decision cutoff <= historical READY; S6 15m cutoff <= S7 cutoff. No future candles or outcome leakage.

Sources: SOP-ANALISIS-CRYPTO-v2.1.md is primary SOP; Entry V2.2 research addendum remains noncanonical. Binance official Spot klines https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market ; kline 1m/3m/5m close timestamps must be verified upstream. This patch calls no Binance API.

Pending: integrate S6/S7 actual producer with genuine source evidence, BTC micro events from existing market-data owner, per-lane independent lifecycle stage/base-demand/supply, post-ready exact-generation status changes, real ERA replay and independent holdout.

CHANGE_ID BS_LIFECYCLE_S6_S7_BRIDGE_R2_20261020
CANONICAL_BEHAVIOR_CHANGE NO
READY_MUTATION NO
SL_MUTATION NO
TP_MUTATION NO
PAPER_MUTATION NO
TELEGRAM_MUTATION NO
BE_MUTATION NO
LIVE_ORDER_CHANGE NO
DEPLOY NO
TIMER_CHANGE NO

## Exact-Git SentinelX QA receipt — 20 Oct 2026

- Before Git push: isolated bounded R2 source-contract unittest: 15 PASS / 0 FAIL.
- After source hardening: R2 17 PASS / 0 FAIL (S6 closed-bar source_versions required, explicit experimental preregistration, no promoted claim).
- Full stacked R0 + R1 + R2 exact Git re-fetch under temporary Python stdlib unittest: 42 PASS / 0 FAIL, ResourceWarning configured as error. Source R2 Git blob e32f8a56d6124c04f88a9fbeec0c0da6f83ab3eb; test blob 2b9b9a9e95900369573772f89694685de368437a.
- No full repository tests, real S6/S7 source replay, independent Binance/ERA micro 1m/3m/5m replay, post-READY state-event validation, financial holdout, or production deployment. Neither original READY nor SL/TP altered. Documentation-only follow-up after these tests.
