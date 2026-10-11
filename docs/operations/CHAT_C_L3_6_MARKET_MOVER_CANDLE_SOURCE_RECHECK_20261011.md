# Chat C L3.6 addendum — Market Movers and four-coin historical candle source rediscovery

Date: 2026-10-11 UTC. Source-only READ-ONLY VPS and public Spot market data forensic.
This corrects the scope of prior SOURCE_INSUFFICIENT findings, not the prior
L3.6 negative-test correctness or permission for trading/production.

## Three distinct source planes

1. Actual V4 Market Movers Web source: spot_v4_web/app.py GET
   /api/v2/market-movers/live, rendered from
   spot_v4_web/static/app.js and spot_v4_web/market_stream.py.
   In-process Binance Spot WebSocket rolling tickers
   !ticker_1h@arr, !ticker_4h@arr, !ticker_1d@arr hold
   1H/4H/24H statistics and are not persisted SMC candle history.
   The user screenshot shows STRK +60.9%, MBL +35.6%,
   CHIP +28.4%, LUMIA +24.3% over 24H, without independent
   exact screenshot capture-time verification.
2. Existing on-VPS incremental frame cache:
   /home/coin_screener_v4_0_0_rc1_1/research/
   spot_v4_incremental_generation_frame_cache_v1/frames/.
   Files STRKUSDT.bin, MBLUSDT.bin, CHIPUSDT.bin and
   LUMIAUSDT.bin ALL exist, and passed the owner's own
   read-only _load_cache model/schema/hash contract.
   Each contains 5m,15m,1h,4h pandas frames with
   open_time, open, high, low, close, volume, close_time,
   quote_volume, trades, taker_buy_base and taker_buy_quote.
   The last closed 5M candle of those file snapshots is:
   STRK 2026-09-20T17:59:59.999Z; MBL 2026-09-20T19:44:59.999Z;
   CHIP 2026-09-03T08:09:59.999Z; LUMIA 2026-09-19T10:39:59.999Z.
   Thus those specific retained frame files do NOT cover
   2026-10-10/11 T0. This does not prove a current collector
   failure or that no other market source exists.
3. Independent public Binance Spot historical Klines:
   official API GET /api/v3/klines, connected read-only Spot
   historical candles, requested UTC 5m, startTime
   2026-10-10T00:00:00Z, endTime 2026-10-11T12:00:00Z,
   limit 440. ALL STRKUSDT, MBLUSDT, CHIPUSDT,
   LUMIAUSDT returned 433 rows, from 00:00 Oct 10
   through 12:04:59.999 Oct 11, with zero 5m open-time
   gaps and all 12 public Kline fields present.
   Count nonzero base volume/nonzero taker-buy quote bars:
   STRK 433/433; MBL 431/418; CHIP 433/432;
   LUMIA 415/402. Zero-trade bars may be genuine
   and MUST NOT be imputed as buyer flow.
   Separate UTC 1h queries 2026-10-01–11 Oct:
   each of four coins + BTCUSDT returned 253 sequential bars,
   zero 1h timestamp gaps. The 12:00–12:59 UTC bar
   was not yet CLOSED at audit and must be excluded
   from an as-of replay before its close.
   Separate UTC 4h queries Sep 15–Oct 11 11:59:
   each coin + BTC returned 159 contiguous closed bars.
   No futures candles, credentials, private endpoint,
   account or exchange order was accessed.

Binance source contracts reviewed:
https://github.com/binance/binance-spot-api-docs/blob/master/web-socket-streams.md
https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md

IMPORTANT: rolling ticker 1H/4H/24H != closed candle gains.
Source frame cache ending in September != no retrievable historical
Oct OHLCV. The previous L3.6 'no 1m file' finding was
correct for ONE outcome cache path but too broad if
communicated as no other system/public market data.
All four have recoverable October Spot OHLCV+trades+taker.

## Stage validation correction, limits and next bounded step

L3_PUBLIC_HISTORICAL_OHLCV=VERIFIED_RECOVERABLE_4_OF_4.
L3_OLD_INCREMENTAL_FRAME_CACHE=STALE_SEPTEMBER.
L3_FULL_NATURAL_STAGE_T0=NOT_YET_PROVEN.
Correct full-stage preconditions still require:
- frozen real Opportunity event T0 and exact closed candle cutoff;
- enough PRE-T0 5M/15M/1H/4H candles to compute causal
  right-confirmed SMC structure, historical RSI/MACD/rVol
  and actual accepted/failed BOS/CHoCH/reclaim;
- BTC-relative strength and matching USDT.D historical
  as-of samples, if usable from the existing source;
- exact per-episode Phase2 snapshot and Phase3/Generation
  lineage without inferring past READY from current state;
- frozen negative failed-ignition controls and absolutely
  no lookahead to future 24H top-gainer outcomes.

The natural public market data availability claim is now corrected;
the FULL L3.6 NATURAL STAGE TRANSITION verdict remains UNPROVEN
until a NEW time-consistent replay is conducted, not a proof
of profitability or a reason to bypass the gate.
Stage carryover remains FALSE on ALL L3.5/L3.6 paths.
No source Python code, scheduler, current production
cache or trading runtime was modified in this documentation batch.

NEXT separate <=20-minute Chat C step: read-only
historical T0 packet preflight across all four coins,
minimum causal lookback, exact cutoffs and negative
BOS/CHoCH evidence, then classify SOURCE_COMPLETE,
PARTIAL or UNAVAILABLE individually. No new engine
or live persistence. Chat B exclusively owns S8 release.
