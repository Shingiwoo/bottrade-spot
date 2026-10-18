# BS S7 — Location, Event and Existing Setup Evidence (2026-10-19 WIB)

**Change ID:** `BS_HHLL_S7_LOCATION_EVENT_SETUP_OBSERVATION_20261019`.
**Sector owner:** `ENTRY_RESEARCH`, within existing BS Structure/Entry research; no new scanner, owner, lane, strategy, scheduler, or exchange order source.
**Authority:** `RESEARCH_ONLY`; output is a read-only candidate for **existing qualification recheck**, never a BUY, READY, PAPER, entry SL/TP, or terminal WAIT/SKIP decision.
**Stacked Git baseline:** draft PR #1252 S6 head `560ae53cc895f02b907c1b78893b568e184aded5`. S2 #1244, S3 #1246, S4 #1249, S5 #1251 and S6 #1252 still separate draft PRs at work start; latest independent `main` reached `fe0a8358bc9a5668c6f6f668113da6b5168a4ece` through a different Web read-model track. No implicit merge.

## Business goal, binding constraints, and verified sources

The controlling Library `BS_STRUCTURE_REGIME_HHLL_EARLY_SNR_TRENDLINE_SL_FIRST_SPEC_20261017.md` §§6–7 requires price **location + event + parent thesis + coin regime** before considering the **existing entry methods**. It explicitly forbids treating 5m HH+HL alone as an adequate FAST confirmation within a midrange 15m compression; shallow breakout with legitimate acceptance may still deserve recheck before a confirmed 15m HHHL, rather than imposing the rejected PR #560 B/C/D all-AND conditions. The canonical `SOP-ANALISIS-CRYPTO-v2.1.md` retains macro BTC/USDT.D, risk/targets/flow as external owner responsibilities. Entry Timing V2.2 RECHECK remains shadow/experimental.

Source code read from the exact stacked BS checkout:
- `screener_v33/spot_v4/unified_invalidation_research_v1.py`: modes `NORMAL_RETEST`, `SHALLOW_ACCEPTANCE`, internal 15m structure and 5m execution, actual different original gate requirements retained.
- `screener_v33/spot_v4/target_aware_room_shadow_v1.py`: existing `INSIDE_ACTIVE_RESISTANCE`, room and R:R logic remains owner; no gate altered.
- `screener_v33/spot_v4/sonar_entry_decision_v1.py`: `REACCEL` is **movement mode**, not the FAST/MEDIUM/SWING trading lane.
- Official public Binance Spot API, `GET /api/v3/klines`: `https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market`; check cutoff with confirmed kline close times; no Binance private endpoints or orders called.

## Implementation and source-of-truth boundaries

**Files:** `research/bs_location_event_setup_s7.py` and `tests/test_bs_location_event_setup_s7_20261019.py`. Entrypoint `evaluate_location_setup(...)` only reads supplied as-of source envelopes.

1. **Identity:** exact symbol, `generation_id`, trading lane FAST/MEDIUM/SWING, timezone-aware decision cutoff; S6 coin regime must be `authority=RESEARCH_ONLY`, same generation/symbol, `timeframe=15m`, and already observed (not future). S5 reference SNR20 can be supplied but `REFERENCE_ONLY` cannot replace existing BS ATR-zone; absent reference is `UNAVAILABLE`.
2. **Closed price:** 15m and 5m frames must have `open_time,close_time,open,high,low,close,source_version,generation_id`. Exclude future prices before interpreting the cutoff; reject unclosed interior candles, duplicate or malformed closed-bar geometry. Final reference price is last **closed 5m** candle, not the current forming 15m parent.
3. **Canonical S/R envelope:** independently supplied `bs_atr_zone` must match generation/source version and observed time. Its nearest support/resistance bounds define `AT_SUPPORT`, `NEAR_SUPPORT`, `MID_RANGE`, `AT_RESISTANCE`, `INSIDE_ACTIVE_RESISTANCE`, `BREAKOUT_ABOVE/BELOW` or `UNCONFIRMED`. S1/R1 from Pine S5 are script-order research labels, not a substitute for nearest relevant current resistance.
4. **Events:** accepts only sourced **5m or 15m** event receipts with matching generation and `source_version`, `candle_close_at <= observed_at <= T0` and an exact matching closed source candle. Evidence for `TOUCH`, `SUPPORT_HOLD`, `SUPPORT_BREAK`, `RESISTANCE_BREAK`, `BOS`, `CHOCH`, `RECLAIM`, `RETEST_HOLD`, `RETEST_FAIL`, `FAILED_RECLAIM`, `BREAKDOWN`, `SWEEP_REJECTION` must be consistent with observed candle high/low/close and the **relevant BS owner zone level**. A wick-only break or arbitrary unrelated level cannot be treated as accepted breakout.
5. **Role reversal:** `BREAKOUT_RETEST` requires a prior closed 15m/5m break, a *later* closed retest-hold and separately sourced `role_reversal_observed_at`, `role_reversal_source_version`, `role_reversal_generation_id`, and `role_reversed_from=RESISTANCE`, all available by the **retest's** observed time. Missing/future/wrong-generation reversal flags do **not** prove a retest at T0.
6. **Disjoint setup evidence:** support-hold/reclaim at support → `SUPPORT_BOUNCE` research recheck; accepted resistance break above active zone → `SHALLOW_ACCEPTANCE` research hint on FAST only; proved post-break role reversal retest → `BREAKOUT_RETEST` recheck; touching support without reaction → `WAIT_REACTION_RESEARCH_ONLY`; midrange/compression without event → `WAIT_SOURCE_EVIDENCE_RESEARCH_ONLY`; descending unconfirmed LONG → `LONG_COUNTERTREND_NOT_AUTHORIZED`; failed child evidence → `EXECUTION_FAILED_WAIT_REENTRY` while parent thesis may stay intact. No mandatory all-AND conjunction or unauthorized new canonical setup mode. `SUPPORT_BOUNCE` and `BREAKOUT_RETEST` are **research setup families**, not proof that the active BS engine currently supports those as READY modes.
7. **Barrier:** observe nearest *active supplied* resistance distance and flag `TP1_BEYOND_NEAREST_RESISTANCE_NEEDS_ACCEPTANCE_EVIDENCE` when supplied TP1 is beyond it. No fixed +4% hard gate, no auto TP reduction, SL widening or score adjustment. If absent or already breached, room is explicitly unknown, never estimated from Pine S1/R1.
8. **Authority:** output lists downstream owners still required: existing qualification; macro BTC/USDT.D; flow/liquidity; true parent/child structure; stop scope/buffer; target room, costs and R:R; RS and anti-chase; one canonical READY owner. `research_status` is **not** current production `qualification_status`. No I/O, DB, Telegram, REST endpoint, queue, state mutation or order API.

**Known limitations:** event receipt type/source is supplied externally; this adapter validates candle geometry and zone match but does **not independently certify** an upstream BOS/CHoCH pivot owner, order flow, retest-acceptance count, source-era version mapping or Pine parity. `reference_tolerance_pct=0.35` is an **uncalibrated research-only proximity parameter**, not a universal BS trading threshold. Parent `INTACT` is checked only if separately supplied with source/version. This is not yet integrated into current Strategy/Qualification or live Source/Sonar; historical immutable READY plans are untouched.

## Reproducible QA and evidence

S7 targeted Python test suite: **23 PASS** on synthetic 15m+5m closed OHLC, including distinct support bounce vs touch-only, range/compression mid-zone, FAST-only shallow vs MEDIUM, wick-only break rejection, source price unrelated, chronology of accepted breakout/retest, externally time-verified role reversal, false/future/wrong-generation role reversal, inside resistance, TP1 barrier flag, parent-vs-child invalidation, desc/unknown context, wrong movement/trading lane, future OHLC/event rejection and zero mutation authority.

Isolated VPS checkout: `/home/sentinelx-bot-worktrees/bs-hhll-s6-pr1252-qa-20261019` (S6 HEAD with local untracked S7 research/test for initial pre-publication tests). Existing installed pytest in `/home/sentinelx-bot-worktrees/.venv-pr121/bin/python` and read-only pandas/numpy from existing root runtime virtualenv. No root, no package install, no production file edit.

Combined S2–S7 focused regression before publish: **114 PASS, 1 known S2 strict XFAIL, 17,039 NumPy/pandas deprecation warnings** from earlier suites; S7-only suite **23 PASS, no warnings**. Existing S2 xfail is the canonical SMC vs exact Pine a–e b=d mislabel, **still unresolved**.

Run (same on exact Git PR branch after source push):
```bash
PYTHONPATH=/home/coin_screener_v4_0_0_rc1_1/.venv/lib/python3.14/site-packages:. \
PYTHONDONTWRITEBYTECODE=1 \
/home/sentinelx-bot-worktrees/.venv-pr121/bin/python -m pytest -q -p no:cacheprovider \
 tests/test_bs_location_event_setup_s7_20261019.py \
 tests/test_bs_coin_structure_regime_s6_20261019.py \
 tests/test_bs_tv_snr_tl20_s5_20261018.py \
 tests/test_bs_parent_early_structure_s4_20261018.py \
 tests/test_bs_hhll_tv5x5_s3_green_20261018.py \
 tests/test_bs_hhll_tv5x5_red_20261018.py
```

**Outstanding:** independent TradingView parity, real BS source-event binding, actual 4-plan GMX/GTC/AMP/EDU forensic as-of replay, costs/first-hit/market outcomes, preregistered out-of-sample holdout, forward/paper evidence and any production entry gate are **NOT DONE**. Do not infer win rate improvement from 23 synthetic tests or silently label a historical no-fill plan as a live loss.

## Next S8, rollback and change safety

Next stage S8 performs **read-only four READY signal forensics**: GMX positive TP1-first versus GTC/AMP/EDU SL-first, using exact READY cutoff and immutable plan, BS source packets and Binance closed market paths, without hindsight. This S7 branch does not modify original READY, ATR-zone, S/R gate, stop, TP, PAPER, Telegram, Bottrade-execute, timers, or VPS runtime.

**Rollback:** discard/revert only S7 branch additions (research module, tests, this document, CHANGELOG); no data/production rollback.

**Outcome:** `S7_RESEARCH_LOCATION_EVENT_SOURCE_ONLY_TESTED / NEVER_CANONICAL_READY / MARKET_AND_TV_PARITY_PENDING / NO_DEPLOY`.
