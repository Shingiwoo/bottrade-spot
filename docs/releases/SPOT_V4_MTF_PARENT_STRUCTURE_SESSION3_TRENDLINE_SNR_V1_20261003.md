# SPOT V4 — PR #560 Session 3 Trendline20 + Swing HiLo20 Reference

Date: 2026-10-03
PR: #560
Authority: RESEARCH_ONLY
Runtime deployment: NONE

## 1. Session scope

This session implements the two remaining read-only reference families required before A/B/C/D replay:

- TV_TRENDLINE20_CLOSE_BODY_REFERENCE
- TV_SNR_SWING_HILO20_REFERENCE

Existing canonical BS causal SMC and ATR-normalized multi-timeframe support/resistance remain unchanged.

## 2. Pytest environment

The active runtime venv exists at:

/home/coin_screener_v4_0_0_rc1_1/.venv

It did not contain pytest and is not writable by the SentinelX user. A direct pip install was rejected by filesystem permissions.

To avoid root/ownership changes to the production runtime, a dedicated test venv was created in the PR worktree:

/mnt/spot/ext/tmp/pr560-mtf-parent-20261003/.venv-test

Installed test/runtime-compatible packages:

- pytest 9.1.1
- pandas 2.3.3
- numpy 2.5.3
- project requirements from requirements.txt

No production package set was changed.

## 3. Trendline reference

Implementation:

research/tv_trendline_snr_reference_v1.py

Model:

TV_TRENDLINE20_CLOSE_BODY_REFERENCE

Source semantics frozen from the user-provided Smarter SnR v6 fix:

- period = 20 default
- source = Close Body
- pivot high = confirmed pivot of close
- pivot low = confirmed pivot of close
- upper family is created from two confirmed pivot highs where latest high is lower than previous high
- lower family is created from two confirmed pivot lows where latest low is higher than previous low
- line is projected from pivot-bar time
- pivot becomes usable only after the right-period confirmation bar closes
- upper break mirrors Pine close-body cross above the projected upper line
- lower break mirrors Pine close-body cross below the projected lower line

Required output now includes:

- upper_tl_anchor_1 / upper_tl_anchor_2
- upper_tl_price_now / upper_tl_slope
- lower_tl_anchor_1 / lower_tl_anchor_2
- lower_tl_price_now / lower_tl_slope
- price_vs_upper_pct / price_vs_lower_pct
- upper_break_confirmed
- upper_retest_hold
- lower_break_confirmed
- lower_reclaim_confirmed
- between_trendlines
- trendline_width_pct
- line_order
- crossed_geometry

Upper and Lower are preserved as anchor-family names even after projected line order crosses. The engine does not reinterpret Upper as permanent resistance or Lower as permanent support.

Derived research semantics, not Pine-native outputs:

upper_retest_hold:
post-break, same anchor family, a later bar trades to/below the projected upper line and closes at/above it.

lower_reclaim_confirmed:
post-break, same anchor family, a later closed candle crosses from at/below the projected lower line back above it.

These are telemetry only and do not mutate canonical SL, PRE_TP1 failure exit, READY, or strategy qualification.

## 4. Swing HiLo20 reference

Model:

TV_SNR_SWING_HILO20_REFERENCE

Frozen semantics:

- Swing HiLo period = 20 default
- raw support pivots use low
- raw resistance pivots use high
- pivot availability is delayed until the right-period confirmation close
- S1/S2/S3 are the three most recent fixed low-family levels
- R1/R2/R3 are the three most recent fixed high-family levels

The Pine Fix Zigzag behavior is represented by inserting the intervening opposite extreme when consecutive same-side raw pivots occur:

two consecutive LOW pivots
→ intervening highest HIGH
→ current LOW

two consecutive HIGH pivots
→ intervening lowest LOW
→ current HIGH

The synthetic opposite point is not available before the second same-side pivot confirms.

When Binance tick size is supplied, reference prices use Pine-style truncation to tick-decimal precision. Without tick size, full precision is retained and explicitly labeled as such.

## 5. Canonical BS S/R comparison

Added observational comparison:

TV_SNR_SWING_HILO20_VS_BS_ATR_ZONE_COMPARISON_V1

It reports:

- reference S1/S2/S3
- reference R1/R2/R3
- BS nearest support
- BS nearest resistance
- BS support/resistance zone bounds
- support maturity
- role-reversal state
- reference-vs-BS distance delta
- inside_active_resistance
- current room telemetry and room gate policy

Canonical rule is preserved:

INSIDE_ACTIVE_RESISTANCE remains a hard structural blocker.

Finite resistance distance remains observational and does not become a new universal 4% room gate.

## 6. Verification

Pytest comparator/parent suite:

15 passed

Covered:

- existing HH/HL 5/5 no-lookahead
- parent hierarchy and extension invalidation
- Trendline pivot availability
- upper-line break
- upper retest hold
- crossed geometry without family relabeling
- fixed Swing HiLo synthetic intervening extreme
- Swing HiLo confirmation cutoff
- BS comparison preserving active-resistance block
- research-only safety contract

Canonical compatibility regression:

32 passed, 6 existing NumPy timedelta deprecation warnings

Files:

- tests/test_patch_3331_snr.py
- tests/test_spot_v4_room_semantics_revalidation_r1.py
- tests/test_spot_v4_tp1_room_decoupling_v1.py
- tests/test_spot_v4_target_aware_room_shadow_v1.py

The warnings originate from existing test timedelta construction and are unrelated to PR #560.

Current session aggregate:

47 pytest tests PASS

py_compile PASS
git diff check PASS

## 7. Safety

READY_MUTATION = NO
PAPER_MUTATION = NO
STRATEGY_MUTATION = NO
CANONICAL_SNR_REPLACEMENT = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
SERVICE_CHANGE = NO
TIMER_CHANGE = NO
RUNTIME_DEPLOY = NO

## 8. Session verdict

SESSION_3_TRENDLINE_REFERENCE = PASS
SESSION_3_SNR_REFERENCE = PASS
CANONICAL_SNR_COMPATIBILITY = PASS
PYTEST_AVAILABLE_FOR_PR = YES_ISOLATED_TEST_VENV
PRODUCTION_PYTHON_ENV_MUTATED = NO
PROMOTION_AUTHORITY = NONE

Next:

Session 4 — causal A/B/C/D replay on the same opportunity/cutoff set.

Fixture replay must not invent screenshot timestamps. INIT has usable causal records in existing research data; OPN/DIA/NOM/SCR/ENSO require exact fixture-window resolution from source evidence before they are used as claimed screenshot-parity fixtures.
