# BS HHLL TradingView 5/5 — S2 RED Parity Fixture (2026-10-18 WIB)

**Change ID:** `BS_HHLL_TV5X5_S2_RED_PARITY_20261018`  
**Scope:** isolated tests and documentation only, existing `screener_v33/smc.py` remains unchanged.  
**Sector owner:** existing Structure/Entry research; `DECISION_AUTHORITY=NONE`.  
**State:** **S2 RED REPRODUCED**; comparison limited to a specific Pine-source expression on synthetic closed OHLC; **TradingView GUI/export parity NOT CERTIFIED**, NO S3 GREEN repair, NO paper/READY/SL change, NO deployment.

## Source baseline and validity

- Library `hh-script(1).md`: original user's *HH & LL Scalper (v6) + Toggles*, defaults `lb=5, rb=5`; `hl/zz` filtering, `findprevious()` b–e and four independent `_hh/_ll/_hl/_lh` expressions. **Do not replace these expressions with only a previous-high/previous-low comparison.**
- Canonical `SOP-ANALISIS-CRYPTO-v2.1.md`; V2.2 entry recheck is **EXPERIMENTAL/SHADOW**.
- Git `main` pinned at start of this S2 test branch to `66b1f9aeb8df3d9d6c3b21e4a3218b2b11e66999`. Its `screener_v33/smc.py` blob `5ec8e6bebf5980700fc8bc05046eba9f90026afd` retains the canonical legacy simple last-same-side swing label logic.
- Existing PR #560 research comparator `research/tv_hhll_5x5_reference_v1.py` was closed without merge: not promoted and not used as runtime owner. PR #1239 is still draft. Existing PR #1241 has 4/8 runtime source parity and four scoped drift holds: **not** a new deployed baseline.
- At all steps `pivot_time != available_at`: Pine's `offset=-rb` is a visual plotting backshift, NOT earlier access to the fifth right closed candle.

## One objectively reproducible discrepancy

Fixture `tests/test_bs_hhll_tv5x5_red_20261018.py` has 71 synthetic 15m **closed** OHLCV candles, with extremum centres 12 or more bars apart. Zigzag anchor values (not all exact wick prices) are:

```text
e LOW=2 at index 10
d HIGH=15 at index 22
c LOW=5 at index 34
b HIGH=15 at index 46  (b == d)
a LOW=7 at index 58   (the swing under evaluation)
available_at = close_time of candle index 63
```

Pine v6 as authored by user, for this `a,b,c,d,e`, gives `_hl=False`:

```text
(a >= c and b > c and b > d and d > c and d > e)
  OR (a < b and a > c and b < d)
```

When `b == d`, **both** `b > d` and `b < d` are false. This is distinct from the current `smc.alternating_swing_chain(... left=5,right=5)` rule which compares current LOW a against last LOW c and labels **HL**. Both wick extrema have the same ordering, so substituting the actual ±0.05 wick prices does not change the inequality.

**Observed actual test result**, isolated same source `main` prior to future correction:

```text
pytest -q -p no:cacheprovider tests/test_bs_hhll_tv5x5_red_20261018.py
...x  [100%]
3 passed, 1 xfailed

pytest -q -p no:cacheprovider --runxfail tests/test_bs_hhll_tv5x5_red_20261018.py
...F  [100%]
1 failed, 3 passed
AssertionError: assert 'HL' == None
```

Tests with 3 passing controls check original a–e formula clauses, 5th-right closed confirmation timestamp and stable causal prefix when later candles exist. The discrepancy is explicitly **strict xfail** to preserve runnable branch QA while documenting unfinished functional parity; removal of expected-failure marker reproduces one real failure. It is **not** a hidden PASS or code repair.

**Limit:** The formula-conditional classification is proven against the user's Pine source and the current BS source on a synthetic OHLC sequence; actual TradingView v6 event export (particularly `ta.pivothigh` equality/plateau semantics, same-side cleanup, `valuewhen`, lookback=300 and screenshot positioning) has **not** been independently checked. It would be false to claim 100% Pine pixel/event parity from these four tests. This fixture intentionally has equal **separate** high swings, not a local equal-high plateau. Production FAST uses other current TF spans, so this test does **not** prove this exact five-swing pattern caused a historical STOP_FIRST.

## S2 acceptance and boundary

- Goal: demonstrate at least one precise, causally timed 5/5 structural label discrepancy from original user Pine without modifying canonical BS, and leave runnable local negative/positive controls. **DONE at source level (RED reproduced).**
- Files added: test in existing `tests/` plus this `docs/research/` note; historical immutable plans, `screener_v33/smc.py`, risk/SL, Stage/PAPER, schedules, Telegram and BE unchanged.
- Tests rely on `pytest`, `pandas`, `numpy`, existing BS code; isolated local worktree, no exchange requests or root access.
- No hosted paid GitHub CI; local pytest only.
- Unverified: exhaustive equal plateaus, simultaneous high/low, full `hl/zz`/findprevious() event parity, independent TV data, 300-bar warmup, multi-symbol replay, all-runtime parity, operational acceptance. These are next S3 parity targets, **not passing claims**.
- R0: source test/doc PR ONLY, no runtime deployment. Rollback: revert added files; historical data untouched.

## Smallest next action (S3; independent <=20-minute session)

Implement a **research-only** exact Pine 5/5 candidate sequence and discrepancy comparison, first covering equal-separated highs and right-candle timing, then equal plateaus, same-direction replacement, simultaneous high/low, `findprevious` a–e and `max_lookback=300`. Validate prefix snapshots and independent TradingView export before even considering integration into an existing canonical Structure owner. **No broad pivot parameter replacement, no default all-AND gate, no READY/SL cutover.**
