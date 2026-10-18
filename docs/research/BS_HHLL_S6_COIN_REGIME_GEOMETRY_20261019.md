# BS S6 — Coin Structure Regime Geometry: observational classifier

**Tanggal:** 19 Oktober 2026 WIB
**Change ID:** `BS_HHLL_S6_COIN_GEOMETRY_REGIME_20261019`
**Scope:** `Shingiwoo/bottrade-spot` only; existing Structure / ENTRY_RESEARCH sector, no new scanner, owner, scheduler, Web endpoint, READY or order source.
**Authority:** `RESEARCH_ONLY` — explicitly **not** a BUY/READY/WAIT/SKIP/SL/TP model.
**Stacked base:** S5 draft PR #1251, exact HEAD `ab527e7517ac738a777156f48c93aacbe1950a0b`; earlier S4 #1249, S3 #1246, S2 #1244 are also still draft. Production `main` has advanced separately; no auto-promote and no source/runtime cutover.

## Goal lock

The source specification is Library `BS_STRUCTURE_REGIME_HHLL_EARLY_SNR_TRENDLINE_SL_FIRST_SPEC_20261017.md`, §5. `SOP-ANALISIS-CRYPTO-v2.1.md` remains canonical; entry timing addendum V2.2 remains experimental/shadow. This session develops a **coin-local shape classifier**, separate from the existing global market (BTC, ETH, USDT.D, breadth, macro) assessment. A 15M `LH+HL` alone cannot be called a horizontal range, and a 5M `HH+HL` alone cannot authorize `NORMAL_RETEST`.

**Relevant verified Binance Spot public documentation:** `https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market`, `GET /api/v3/klines`. The implementation does **not** call Binance or query live prices. A closed candle must be bound to its explicit `open_time` and `close_time`; no use of the present unclosed parent bar as confirmed structure.

## Additive implementation

**Module:** `research/bs_coin_structure_regime_s6.py`, entrypoint `classify_coin_structure(...)`, plus frozen `ResearchGeometryProfile`.

**Input contract and causality**

1. Immutable query scope: `symbol`, `timeframe`, `generation_id`, timezone-aware `decision_cutoff`, and supplied **CLOSED** OHLC source frame with generation/version. Supported temporal widths: 5M / 15M / 1H / 4H / D1 / W1. This does **not** alter original lane authority, including 1M telemetry-only.
2. Independently sourced `CONFIRMED_5X5` high/low receipts each have `price`, `pivot_time`, `available_at`, `source_tf`, `source_version`, `generation_id`, `right_bars=5`. Structural anchor must bind to an exact wick and to the **fifth right closed candle** in the same input frame. Future-unavailable anchors excluded. This attests **input metadata and candle alignment**, not independent certification of TradingView parity (S2/S3 remain partial).
3. Require explicit `EXPERIMENTAL_...` research profile. Profile governs sample count per boundary (at least 3 distinct touches in this implementation), minimum separation in bars, flat slope tolerance, parallelism tolerance, residual error tolerance, minimum corridor width, and event freshness. This is **a synthetic-test hypothesis, not empirically calibrated production thresholds**. Never treat the profile as a new mandatory canonical filter.
4. Calculate least-squares upper bound from recent confirmed HIGH anchors and lower bound from recent LOW anchors, each with **slope normalized to percentage of mean anchor price per TF bar** and diagnostic price slope/intercept. Record number of touches, independent bar separations, max fit residual, width at first common point and now, width slope, crossover/degeneracy, last price and original evidence metadata.
5. Causality fail-closed: discard unknown future price columns *before* validating an as-of prefix; reject mismatched generation, duplicate/nonmonotonic or gapped candle timeline, unclosed interior bar, nonmatching pivot wick, forged right-candle confirmation, and unsupported event source.

**Observable labels** (never gating entry):

| Geometric pattern | Source-derived directional evidence in a configured profile |
| --- | --- |
| `HORIZONTAL_RANGE` | Upper and lower slopes observationally flat, corridor exists, three independent anchors per side |
| `ASCENDING_CHANNEL` / `DESCENDING_CHANNEL` | Both bounds rising / falling, slopes parallel within experimental tolerance |
| `ASCENDING_TREND` / `DESCENDING_TREND` | Both bounds rise / fall but diverge enough to not certify a channel |
| `ASCENDING_TRIANGLE` / `DESCENDING_TRIANGLE` | Flat upper + rising lower / falling upper + flat lower, corridor contracts |
| `SYMMETRICAL_COMPRESSION` | Upper falling + lower rising, width contracts; **not** equivalent to horizontal range |
| `EXPANDING_STRUCTURE` | Upper rising + lower falling, width grows |
| `TRANSITION` | Independently sourced recent **closed-candle** breakout/breakdown/BOS/CHoCH receipt, same generation, **level consistent with confirmed boundary**, and true previous-to-current close cross |
| `UNKNOWN` | Not enough independent anchors, corridor crossed/too narrow, poor regression residual, unbound event, or unresolved geometry |

A supplied **`global_market_regime_ref`** is an opaque external reference: output reports `global_market_regime_evaluated=False`. The function never computes or overrides BTC/USDT.D global regime. No hardcoded permanent breakout filters or spurious channel claims.

The external event label is **not proof of accepted breakout**, buying flow or remaining target room; `TRANSITION` is an observation and requires separate S7 event/location evidence. Missing/not-yet-confirmed evidence returns UNKNOWN rather than categorical bearish/bullish assumptions. `confidence` is a qualitative geometry-evidence label **not a win probability**.

## Tests and recorded evidence

Files:
- `research/bs_coin_structure_regime_s6.py` — pure research classifier, without services, event writes, order access, databases or network;
- `tests/test_bs_coin_structure_regime_s6_20261019.py` — **29 passing S6 synthetic tests** covering all nine measurable geometry categories, independent touches, fifth-right availability, outlier/fit failure, upper/lower projected crossover, time/provenance integrity, source price geometry, macro separation, future leak, wick-only break, stale/already-broken boundary, unrelated fabricated level, late/unclosed event and explicit preregistration.

Expected project regression command (executed on isolated VPS checkout, exact PR SHA independently validated separately):

```bash
PYTHONPATH=/home/coin_screener_v4_0_0_rc1_1/.venv/lib/python3.14/site-packages:. \
PYTHONDONTWRITEBYTECODE=1 \
/home/sentinelx-bot-worktrees/.venv-pr121/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_bs_coin_structure_regime_s6_20261019.py \
  tests/test_bs_tv_snr_tl20_s5_20261018.py \
  tests/test_bs_parent_early_structure_s4_20261018.py \
  tests/test_bs_hhll_tv5x5_s3_green_20261018.py \
  tests/test_bs_hhll_tv5x5_red_20261018.py
```

S6 suite reported **29 PASS** with no warnings after converting new timestamp fixtures to stdlib timedeltas. Other previous suites still carry known NumPy/pandas deprecation warnings and the intentional S2 strict `XFAIL` against old canonical SMC. Full stacked exact SHA QA/governance/docs-sync receipt is verified separately before any PR merge.

**Not yet established:** external TradingView Pine event parity (including plateau/ties), use of S5 SNR20/TL20 actual market data, historical real-coin geometric replay, tuned thresholds/out-of-sample false positive rates, complete macro context, flow, setup, remaining room, TP1-first/SL-first improvement. No production qualification or stop change is authorized by passing synthetic tests.

## Session boundary and next action

R0 S6 is **test/research/documentation only**. `CANONICAL_READY`, qualification source, immutable issued SL and 4 historical FAST plans, original BS ATR-zone owner, systemd timers, PAPER, Telegram, BE, Web and LIVE orders are unchanged. GitHub Actions paid CI are parked.

**Next S7**: research-only `location + closed-bar event + role reversal + regime → existing entry setup` as evidence, with actual BS barrier/ATR source if available; never reintroduce PR #560 C/D all-AND gate. After S7, perform four-plan forensics and preregistered holdout **before** proposing any canonical cutover.

**Rollback:** close stacked S6 PR or revert its two additive research/test files and two docs updates. No VPS runtime rollback is needed.
