# BS S9 — Frozen Holdout Baseline Readout & NO-GO (2026-10-19 WIB)

**Change ID:** `BS_HHLL_S9_OUTCOME_BLIND_BASELINE_HOLDOUT_20261019`  
**Sector owner:** `ENTRY_RESEARCH`. **Authority:** HISTORICAL_BASELINE_ONLY.  
**Freeze:** outcome-blind manifest commit `b2eed30338e46322aa1798a41ecff07c32d5a8a8`, followed by the locked protocol commit `52fe1b338ff173671644b1ae0519ea25eb36fedc`, both **before** public Spot prices were read for the selected cohort. The registry sample does not change after observation.  
**Immediate decision:** `NO_GO_FOR_CANONICAL_PROMOTION`; cannot estimate S2–S7 challenger improvement or win rate from this data.

## 1. Data, independent holdout selection and provenance

The manifest `research/fixtures/bs_s9_preregistered_holdout_20261019.json` freezes exactly 30 signal/Opportunity/Generation/plan-hash tuples from 30 different symbols using SHA-256 hash ranking and pre-fixed round-robin strata. Original eligible baseline 111 FAST LONG frozen READY records with complete positive entry/SL/TP1, date 2026-10-12 00:00Z through 2026-10-16 00:00Z exclusive, excluding S8 GMX/GTC/AMP/EDU **by immutable signal ID** (the sample could include a different AMP signal). Source registry snapshot SHA-256: `480edfcd75406b6181a1b27dd18cf96c6077f6775f2a0b021b89f8efb99cf2df` at selection, and manifest SHA-256 `b93debb24c44fb6353c85c73e0524e42919a3b85b38e9b065698546ebd0f467c`.

- Original entry mode strata: NORMAL_RETEST 16; REACCELERATION 9; SHALLOW_ACCEPTANCE 5.
- Original macro labels (from existing BS market context, **not S6 coin regime**): BTC_NEUTRAL_USDTD_RISING 13, BTC_NEUTRAL_USDTD_FALLING 13, BTC_STRONG_USDTD_FALLING 4.
- UTC READY days: Oct 12 (9), Oct 13 (10), Oct 14 (5), Oct 15 (6).
- Each signal ID, generation ID, opportunity ID and immutable source plan hash is preserved. Time of outcome observation never controls sampling.

**Public market source:** official Binance Spot `GET /api/v3/klines` through `https://data-api.binance.vision`, allowed unauthenticated read-only public market endpoint. Source documentation: `https://developers.binance.com/en/docs/products/spot/rest-api` (as checked on 19 October 2026). For every signal, request 5m OHLC open-time strictly after READY, horizon **24h**, include only candles closing on/before the horizon; each has **287** consecutive completed 5m candles by this sample's READY clock alignment. Store SHA-256 of returned valid 5m OHLC tuples, not the full raw array, in `research/fixtures/bs_s9_pre_registered_outcomes_20261019.json`; re-fetch public market data to reproduce the hashes. 1m verification is reserved for dual-barrier ambiguous 5m candles; none required for these 30 outcomes. Missing/partial history fails closed as DATA_UNAVAILABLE.

**Binance endpoint nuance caught in QA:** `endTime` can return an additional last candle whose **open** falls before the horizon but **close** falls after it. Initial raw 5m request returned 288 rows where only 287 were fully inside the 24h cutoff, so the strict draft parser initially labeled all DATA_UNAVAILABLE. After confirming the timestamp contract, the validator was fixed to filter `close_ms <= horizon_end_ms` and re-run **the same exact preregistered IDs, horizon, and 5m rule**. No outcomes were excluded, swapped or reordered. This adjustment is a causal data-boundary correction, **not** sample tuning.

## 2. Results — CONDITIONAL LEVEL FIRST-HIT, not actual trade outcomes

| Original BS setup mode | Cohort | SL_FIRST | TP1_FIRST | NEITHER_24H | Data missing |
|---|---:|---:|---:|---:|---:|
| NORMAL_RETEST | 16 | 11 | 5 | 0 | 0 |
| REACCELERATION | 9 | 5 | 4 | 0 | 0 |
| SHALLOW_ACCEPTANCE | 5 | 3 | 1 | 1 | 0 |
| **Total** | **30** | **19** | **10** | **1** | **0** |

By original macro label:

| Macro label | Cohort | SL_FIRST | TP1_FIRST | NEITHER_24H |
|---|---:|---:|---:|---:|
| BTC_NEUTRAL_USDTD_FALLING | 13 | 9 | 3 | 1 |
| BTC_NEUTRAL_USDTD_RISING | 13 | 10 | 3 | 0 |
| BTC_STRONG_USDTD_FALLING | 4 | 0 | 4 | 0 |

Do not interpret 4/4 in the smallest macro stratum as an expectancy claim. The cohort is small, older READY-only, intentionally stratified rather than exchange-volume representative, and not random from all opportunities.

**Critical entry feasibility:** reference entry `low <= entry <= high` was observed in a *fully closed post-READY 5m candle before the first barrier candle* for **23** cases. In **7** cases a frozen SL or TP1 barrier was touched before any post-READY full candle reached the published entry reference (ALT, CYBER, ATOM, METIS, BEAMX, KITE, CTK); therefore their first-hit statuses **cannot be treated as executed position results**. Even for the 23, OHLC does not prove a user placed an order, fill timestamp, exact sequence of micro price touches, fees or slippage. Published signal reference price is not necessarily a tradable quote at READY.

**Economic sensitivity (illustrative only):** preregistered round-trip stress **10 bps fee per side plus 5 bps slippage per side = 30 bps / 0.30% of entry**. The median modeled stress burden equals **18.24% of the individual frozen stop-distance risk** in this cohort. This is not a measurement of actual Binance account fee tier, liquidity, maker/taker fill, or PnL. Net expectancy, portfolio drawdown and reliable risk-adjusted improvement **not estimable** without feasible entry/order evidence, position sizing, fill/slippage data, and a challenger applied prospectively or without hindsight to source envelopes.

The observed market path after READY is **not** a before/after comparison with S2–S7. S2–S7 are research-only and were neither deployed nor used to issue this historical READY cohort. No counterfactual "would WAIT" or "would profit" statuses were assigned post hoc; stratification used *existing* mode/market context tags.

## 3. Recall and economy blockers

**Missing denominator:** Registry input covers only already-issued `CANONICAL_READY`. It excludes non-READY scanned candidates/alerts, WAIT/SKIP, accepted/unfilled paper admissions, candidates that later achieved +10%, and all causal L0→qualifier timestamps. Therefore `READY recall`, `missed winners`, `WAIT latency`, and real `false negatives` cannot be calculated here. No non-READY universe was invented. This is an independent-of-four-case **descriptive baseline** rather than an independent *challenger holdout*. Macro labels in registry do not independently certify BTC/USDT.D regime.

**Additional promotion blockers from earlier S2–S8:** source-comparator HHLL/SNR/TL Pine event parity and plateau handling not TradingView export certified, known S2 strict canonical XFAIL, S6 geometry thresholds only synthetic/pre-calibrated, S7 BOS/CHoCH/role-reversal sources not bound to original producer at T0, S8 STOP_FIRST only conditional level outcomes, no complete user trade ledger/fills. No false all-AND veto (rejected #560), no auto stop widening, no 5m bullish→READY promotion without existing owner.

**Future proof required before review:** obtain and freeze representative non-READY Universe and outcome-blind entry-source envelopes (same generation, exact T0), register two candidate policies/thresholds with identical opportunity join and timestamp, compare change in READY recall / misses / TP1-first / SL-first / conditional entry reachability, then validate fills/costs, natural forward paper cycles and rollback guard. Statistical uncertainty and the cohort's multiple comparisons must be reported; no threshold fitted on these 30 test outcomes. No production changes allowed during this session.

## 4. Exact artifacts / tests / status

- Frozen preregistration: `research/fixtures/bs_s9_preregistered_holdout_20261019.json` at commit `b2eed30338e46322aa1798a41ecff07c32d5a8a8`.
- Frozen protocol: `docs/research/BS_HHLL_S9_PRE_REGISTERED_PROTOCOL_20261019.md` at commit `52fe1b338ff173671644b1ae0519ea25eb36fedc`.
- Outcomes receipt: `research/fixtures/bs_s9_pre_registered_outcomes_20261019.json`; receipt SHA-256 `7c216733fb8751a5998e7c0d6dfe3d83db167cb359cad4efd309ae8ceebae34d`. Public market 5m array checksums included per signal. Raw Binance price arrays intentionally not committed.
- Read-only validator `research/bs_s9_holdout_validator_v1.py` verifies exact 30 signal/generation/plan cohort pairing, source freeze digest, selection hash, cutoff/horizon, outcome count, mode/macro stratum, 24h completeness, price math, fee assumption and guard flags; tests `tests/test_bs_s9_holdout_validator_20261019.py` (**19 PASS** isolated). Validator **does not re-fetch underlying OHLC**, independently verify producer source plan hash algorithm, or reconstruct trade fills.
- S2–S9 combined focused regression and exact Git QA are separate before PR merge. Keep old S2 XFAIL and old environment warnings explicitly visible.

**S9 state:** `BASELINE_HOLDOUT_PRICE_PATH_DONE / CHALLENGER_EFFECT_NOT_ESTIMABLE / RECALL_NOT_ESTIMABLE / REAL_FILL_COST_NOT_VERIFIED / CANONICAL_DEPLOY_NO_GO`.

No change to immutable original READYs, stop/TP, qualification, ATR zone, macro source, Telegram, PAPER, Bottrade-execute, LIVE, Web service or systemd timers. Rollback means closing the S9 draft PR, no production action.
