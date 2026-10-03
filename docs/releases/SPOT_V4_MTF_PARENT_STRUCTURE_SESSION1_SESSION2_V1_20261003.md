# SPOT V4 — PR #560 MTF Parent Structure Session 1–2 Closeout

Date: 2026-10-03
PR: #560
Original PR head: 1da43d0efb2b0089b92407b601865696b6c90694
Latest main verified before implementation: 50640b4a06d457c21049408f878b3800d0b6131b
Authority: RESEARCH_ONLY
Runtime deployment: NONE

## 1. Branch provenance

PR #560 was documentation-only and had diverged materially from current main:

- main-only commits versus PR head: 433
- PR-only commits: 6
- merge base: addd2f58c3bbfe2e184eb88ab71a0ab19b94b85c

The PR branch was merged with current origin/main in an isolated worktree before code was added. The merge completed without conflict. No production runtime was mutated.

## 2. Sources verified

The implementation was checked against:

1. PR #560 research plan.
2. The user-provided HH & LL Scalper (v6) + Toggles Pine source.
3. SOP-ANALISIS-CRYPTO-v2.1.md.
4. Current screener_v33/smc.py causal pivot/event semantics.
5. Current Binance Spot REST kline documentation and changelog.

Binance public kline support still includes 5m, 15m, 1h, 4h, 12h, and 1d. No exchange semantic change was found that requires changing the PR #560 causal closed-candle contract.

## 3. Implemented

### research/tv_hhll_5x5_reference_v1.py

Model: TV_HHLL_REFERENCE_5X5

Frozen semantics:

- left bars = 5
- right bars = 5
- pivot availability = close of the fifth right-side candle
- pivot_time and available_at are both retained
- Pine same-direction filtering and inconsistent-direction cleanup are mirrored
- HH/HL/LH/LL uses the exact a/b/c/d/e boolean formulas from the reference source
- TradingView visual back-offset is never interpreted as causal availability

### research/mtf_parent_structure_v1.py

Model: MTF_PARENT_STRUCTURE_V1

Implemented hierarchy:

D1 → 12H → 4H → 1H → 15M → 5M

Staged evaluation:

- D1 → 12H → 4H
- 12H → 4H → 1H
- 4H → 1H → 15M
- 1H → 15M → 5M

This prevents a high-timeframe parent from jumping directly to 5M evidence.

5M is the structural floor. 1M is explicitly rejected as decision-bearing structure and remains telemetry-only.

State/provenance support now includes:

- CANDIDATE
- LTF_REVERSAL
- LTF_STRUCTURE
- EARLY_VALIDATED
- FINAL_CONFIRMED_5X5
- INVALIDATED_BY_EXTENSION

Terminal HH/LL extension comparator semantics are frozen as:

attempted = wick/high-low crosses old candidate

accepted = closed 5M break beyond old candidate plus one later closed 5M candle holds on the breakout side

This is research-only comparator semantics. It does not mutate canonical entry/qualification policy.

A saved candidate can resolve to FINAL_CONFIRMED_5X5 only when the later 5/5 reference exposes the matching pivot at its true causal available_at.

## 4. Verification

The project/runtime venv does not currently include pytest, so this session does not claim a normal pytest-suite run. The added plain assertion tests were loaded and executed directly with the runtime Python.

Results:

TARGETED_SELFTEST = 8/8 PASS
PY_COMPILE = PASS
GIT_DIFF_CHECK = PASS

Covered invariants:

1. 5/5 pivot unavailable before five right-side bars close.
2. Exact Pine HH/HL/LH/LL formulas.
3. HH candidate INVALIDATED_BY_EXTENSION.
4. LL symmetric INVALIDATED_BY_EXTENSION.
5. 1M cannot become decision-bearing structure.
6. Recursive D1→12H→4H→1H→15M→5M staging.
7. Later FINAL_CONFIRMED_5X5 does not backdate confirmation.
8. READY/PAPER/Telegram/BE/live mutations remain false.

## 5. Runtime safety verification

Production runtime remains:

/home/coin_screener_v4_0_0_rc1_1

No mtf_parent_structure research module exists in the active runtime research directory after this session.

No service/timer was created. No deploy was performed.

Safety:

READY_MUTATION = NO
PAPER_MUTATION = NO
STRATEGY_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO

Existing BS causal SMC and ATR-zone S/R are not replaced.

## 6. Fixture status

PR #560 defines OPN as the primary parent-child fixture and INIT as the dedicated TradingView-vs-BS comparison fixture, with DIA/NOM/SCR/ENSO as additional fixtures.

The repository/Library material available in this session preserves fixture identities and qualitative/manual levels, but does not provide a reliable exact historical replay timestamp/window for every OPN/DIA/NOM/SCR/ENSO screenshot.

Exact replay windows were therefore not invented or hindsight-fitted. They remain a prerequisite before Session 4 A/B/C/D replay.

## 7. Deliberately not implemented yet

Per PR #560 session staging:

Session 3:
- TV_TRENDLINE20_CLOSE_BODY_REFERENCE
- TV_SNR_SWING_HILO20_REFERENCE
- preserve R/S family and Upper/Lower anchor family
- compare, do not replace, existing BS ATR-zone S/R

Session 4:
- A/B/C/D replay
- OPN + INIT first
- then DIA/NOM/SCR/ENSO
- entry lead
- entry price improvement
- RR
- MFE/MAE
- TP1-first / SL-first
- +4/+8/+10/+20
- false early validation
- chase/direct-SL

Session 5:
- keep/reject/promotion-candidate review

Any promotion to canonical BS remains a separate PR.

## 8. Session verdict

SESSION_1_PROVENANCE_AND_SEMANTICS = PASS_WITH_FIXTURE_WINDOW_PENDING
SESSION_2_HHLL_PARENT_STRUCTURE = PASS_TARGETED_SELFTEST
RUNTIME_MUTATION = NONE
PROMOTION_AUTHORITY = NONE
NEXT = SESSION_3_TRENDLINE_SNR
