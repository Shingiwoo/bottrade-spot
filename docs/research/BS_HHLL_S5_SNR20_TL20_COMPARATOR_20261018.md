# BS S5 — Swing HiLo20 S/R and Close Body Trendline20 (2026-10-18 WIB)

**Change ID:** `BS_HHLL_S5_SNR20_TL20_SOURCE_COMPARATOR_20261018`  
**Owner:** `ENTRY_RESEARCH` within existing BS Structure research; **not a new owner or active trading component**.  
**Authority:** `RESEARCH_ONLY`; no READY/PAPER/SL/TP/Telegram/BE/LIVE source, service, timer, or VPS runtime change.  
**Stacked branch base:** S4 draft PR #1249 head `61a5e7c0e394ad7cda2665812bd69cb58bbf832d`. Earlier S2 #1244 and S3 #1246 also unmerged. Latest Git main is independent and is **not** an authorization for source promotion.

## Sources and exact technical contract

- **User Pine source:** Library `smc-snr.md`, TradingView Pine v6 `Smarter SnR (v6 fix)`. **Only** S/R `snrType='Swing HiLo', Period=20` and `periodTL=20, srcI='Close Body'` are in scope; not Pine RSI/quotes/dashboard/volume SnR/other ZigZag logic.
- **Canonical SOP:** `SOP-ANALISIS-CRYPTO-v2.1.md`. V2.2 `RECHECK_ENTRY_NOW` is shadow/research and never BUY.
- **Rejected comparator:** historical closed PR #560 contained `research/tv_trendline_snr_reference_v1.py`. Inspected as source baseline, **not re-promoted**. Previous approximation inserts synthetic alternating pivots and projects close-body lines but does not independently prove full Pine `f_AA/f_offset/fVwSeries` parity.
- **Exchange data:** official Binance Spot REST `https://developers.binance.com/en/docs/products/spot/rest-api` (last modified June 26, 2026), public closed OHLC timestamp contract; no exchange API calls or keys in this session.
- **BS ATR-zone:** remains existing canonical owner. This PR does not change the source or gates that compute nearest support/resistance and maturity; no production zone receipts used in these synthetic tests.

## Delivered code and semantics

`research/bs_tv_snr_tl20_comparator_s5.py` exposes `compare_snr_tl20(frame, decision_cutoff, generation_id, tick_size, bs_atr_zone=None, period=20)`.

1. Restricts input to timezone-aware decision cutoff, explicit close/open times, valid closed OHLC, contiguous trailing unclosed flags, monotone timestamp and exact generation/source-version; future OHLC prices are filtered before as-of computation.
2. Finds wick-high/wick-low **20 left/20 right** confirmed pivots; pivot `available_at` = right candle #20 close, `pivot_time` = original bar open. Equal extreme plateaus are marked `EQUAL_PIVOT_TIE_PINE_RUNTIME_NOT_CERTIFIED`, not fabricated as Pine parity.
3. Builds source-inspired synthetic opposite pivots between consecutive same-kind raw pivots (partial `hA/lA` approximation), then produces chronological recency labels **S1/S2/S3, R1/R2/R3**. Script labels are NOT automatically nearest/current support or resistance. Each result includes `raw_price`, truncated price, source, anchor index, `available_at`, relation to T0 last close, and `active_role=REFERENCE_ONLY_ROLE_UNVERIFIED`.
4. Trendline source is **close price** (not wick). Forms upper only from consecutive **descending close pivot highs**, lower only from **ascending close pivot lows**; projects anchor pairs in price/millisecond; records anchor generation and time. Computes `BREAK_UPPER` / `BREAK_LOWER` on a closed-bar cross of the previous/current line with same anchor generation. No speculative wick break.
5. Reports `CROSSED_OR_EQUAL_REFERENCE_ONLY` / incomplete geometry rather than inventing a valid channel when lines cross or are missing. Does not make either line a hard filter or canonical range boundary.
6. Optionally compares **explicitly supplied, generation-bound** BS ATR-zone support/resistance receipts by observing their boundaries; missing receipts give `BS_ATR_ZONE_UNAVAILABLE`. Stale, future or mismatched-zone identity fails closed. Comparator never fabricates a current BS zone or overrides its original owner.

**Critical qualification: PARTIAL PINE SEMANTIC COMPARATOR, NOT CERTIFIED TRADINGVIEW PARITY.** `f_AA`, `f_offset`, `fVwSeries` and exact Pine `ta.valuewhen` edge ordering are more complex than simple synthetic-between-pivots; the research reconstruction is deliberately marked APPROXIMATION. TradingView equal/plateau pivot ties and `syminfo.mintick` string-rendering/truncation are not independently exported/validated. Break/retest parity and anchor staleness need additional evidence. **Do not claim 100% Pine parity, rewrite a BS S/R gate, or set automated READY based on these levels.**

## Test evidence

Files:
- `tests/test_bs_tv_snr_tl20_s5_20261018.py`: **22 passing S5 tests** covering 20-right confirmation, S1/R1 recency, no future leak, unclosed bars, close-body anchors, crossing lines, script label vs active roles, same-direction pivot synthetic insertions, tie uncertainty, missing/valid/mismatched BS zone provenance, exact cutoff/generation, and break upper/lower timestamps.
- S2/S3/S4 existing regression combined: **62 passed, 1 known S2 xfailed**. XFAIL remains the unresolved original `smc.py` simple-swing-vs-Pine `b==d` discrepancy, not automatically GREEN.
- Focused exact command executed in isolated SentinelX checkout `/home/sentinelx-bot-worktrees/bs-hhll-s5-snr-tl-20261018` using `/home/sentinelx-bot-worktrees/.venv-pr121/bin/python` and read-only existing `pandas/numpy` from `/home/coin_screener_v4_0_0_rc1_1/.venv/lib/python3.14/site-packages`:
```bash
PYTHONPATH=/home/coin_screener_v4_0_0_rc1_1/.venv/lib/python3.14/site-packages:. \
PYTHONDONTWRITEBYTECODE=1 \
/home/sentinelx-bot-worktrees/.venv-pr121/bin/python -m pytest -q -p no:cacheprovider \
  tests/test_bs_tv_snr_tl20_s5_20261018.py \
  tests/test_bs_parent_early_structure_s4_20261018.py \
  tests/test_bs_hhll_tv5x5_s3_green_20261018.py \
  tests/test_bs_hhll_tv5x5_red_20261018.py
```
- **Known environment warning:** 17,039 NumPy/pandas timedelta deprecation warnings reported in the combined isolated run, mostly from creating repeated synthetic timestamps. These are not claimed fixed; successful tests are not zero-warning certification.
- **Not run:** independently exported TradingView Pine same-candle event/pixel parity, immutable four READY plans GMX/GTC/AMP/EDU, independent holdout, forward economic outcomes, controlled deployment.

## Safety / next session

- Source-only S5 additions: `research/bs_tv_snr_tl20_comparator_s5.py`, `tests/test_bs_tv_snr_tl20_s5_20261018.py`, this documentation, `CHANGELOG.md`.
- Existing `screener_v33/smc.py`, all existing ATR-zone calculations and active BS sources remain unchanged; no `READY`/SL changes or new writer/cron/web endpoint.
- **S6 next:** research-only geometric coin regime classifier that keeps global market regime separate. Require slope, touch count, width and T0 evidence; no arbitrary all-AND filter and no promotion without PR.
- **Rollback:** revert S5 branch/close draft PR; no deployed state to restore.

**Checkpoint:** `S5_SYNTHETIC_SOURCE_PARITY_PARTIAL / TESTS_GREEN_WITH_KNOWN_S2_XFAIL / ATR_ZONE_CANONICAL_UNCHANGED / TV_EXPORT_PARITY_PENDING / DEPLOY_NO`.
