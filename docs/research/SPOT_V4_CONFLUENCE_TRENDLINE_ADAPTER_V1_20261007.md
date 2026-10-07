# Spot V4 — Confluence Trendline Adapter V1

Status: **SESSION 3 COMPLETE / RESEARCH SHADOW ONLY / NO RUNTIME MUTATION**  
Date: **2026-10-07**  
Parent plan: SPOT_V4_CONFLUENCE_THESIS_LAYER_IMPLEMENTATION_PLAN_V1_20261006.md

## Source reuse

Session 3 reuses the preserved causal Trendline20 implementation from:

~~~text
branch = research/timing-advisor-v3-mtf-trendline-stack-20261004
source_commit = f8858715bfe3055c6967702f313817baf87df4e7
source_path = research/tv_trendline_snr_reference_v1.py
source_sha256 = fb847cae104fc1b8740359edbd8eee06f8e342dc5198c0f951ad1f4bc5763df1

reference_test_path = tests/test_spot_v4_tv_trendline_snr_reference_v1.py
reference_test_sha256 = d8b30a259ae9375e7a885b87733872663ccf46d5678b625e9106717d46ae2369
~~~

The source and its original causal/parity tests were restored byte-for-byte.
No Trendline20 algorithm was rewritten.

## Adapter

New research-only adapter:

~~~text
screener_v33/spot_v4/confluence_trendline_evidence_v1.py

MODEL = SPOT_V4_CONFLUENCE_TRENDLINE_EVIDENCE_ADAPTER_V1
schema_version = 1.0.0
decision_authority = RESEARCH_SHADOW_ONLY
execution_effect = NONE
evidence_role = CONFIRMATION
~~~

The adapter only:

1. calls the preserved Trendline20 engine;
2. normalizes existing line slope into percent-per-timeframe-bar;
3. maps existing geometry into Session-2 evidence states;
4. mirrors existing canonical horizontal S/R descriptively;
5. emits TF-tagged shadow evidence.

Supported TF evidence:

~~~text
4H / 1H / 15M / 5M
~~~

## Evidence fields

The adapter exposes:

~~~text
trendline_available
trend_direction
trend_slope_normalized_pct_per_bar
upper_line_state
lower_line_state
supportive
adverse
break_confirmed
break_direction
upper_break_confirmed
lower_break_confirmed
reclaim_confirmed
retest_hold
failed_retest
distance_to_line_pct
dynamic_support
dynamic_resistance
location_state
~~~

The preserved source does not contain a native failed-retest detector.
Session 3 therefore emits:

~~~text
failed_retest = null
failed_retest_status = UNAVAILABLE_IN_PRESERVED_REFERENCE_V1
~~~

No new detector was invented.

## Interpretation boundary

Trendline remains evidence, not a universal entry gate.

Examples:

~~~text
LONG:
ascending dynamic support hold        -> CONFIRM
upper break + preserved retest hold   -> CONFIRM
lower break without preserved reclaim -> CONTRADICT

SHORT:
descending dynamic resistance hold    -> CONFIRM
lower break without reclaim           -> CONFIRM
upper break + retest hold              -> CONTRADICT
~~~

Because Trendline role is CONFIRMATION, a contradiction is represented by the
Session-2 contract as NON_BLOCKING_CONTRADICTION. It cannot directly block
canonical READY.

Frozen:

~~~text
trendline_engine_reimplemented = false
canonical_snr_replacement = false
universal_hard_gate = false
touch_equals_buy = false
~~~

## Horizontal S/R coexistence

Existing horizontal S/R remains the owner. The adapter only mirrors already
provided values such as nearest support/resistance, active-resistance state,
room telemetry, and support maturity.

No new proximity threshold is introduced.

~~~text
canonical_snr_replacement = false
~~~

## Causal behavior

The preserved invariant remains:

~~~text
PIVOT_AVAILABLE_ONLY_AFTER_RIGHT_PERIOD_CLOSES
~~~

The adapter consumes the reference decision cutoff as source_event_at and the
Session-2 contract rejects future/noncausal asserted evidence.

## SOP v2.1 alignment

The current Library SOP v2.1 requires minimum sufficient confirmation rather
than adding redundant confirmation until entry is late. Session 3 therefore
keeps Trendline as one evidence family and does not require every timeframe or
indicator to agree.

## Binance documentation check

Official Binance Spot REST documentation was rechecked before Session 3.
The current Kline/Candlestick endpoint remains GET /api/v3/klines and supports
the intervals used by this adapter path, including 5m, 15m, 1h, and 4h.

Session 3 changes no Binance request, collector, authentication, or order
semantics. It consumes already-produced causal frames.

## Validation

Targeted test bodies:

~~~text
tests/test_spot_v4_confluence_evidence_contract_v1.py
tests/test_spot_v4_tv_trendline_snr_reference_v1.py
tests/test_spot_v4_confluence_trendline_evidence_v1.py
~~~

The host does not have the pytest package installed. No dependency was
installed. The existing runtime Python with pandas/numpy was used with a small
compatibility runner implementing only pytest.raises and pytest.approx, so the
actual test bodies could run unchanged.

Result:

~~~text
Session-2 contract tests              = 14 PASS
Preserved Trendline20 reference tests =  7 PASS
Session-3 adapter tests               = 12 PASS
TOTAL                                 = 33 PASS
FAILED                                =  0
~~~

Python compilation also passed for the preserved engine, Session-2 contract,
and Session-3 adapter.

## Main baseline

Latest main checked during Session 3:

~~~text
15bd66f4d062e22f4a40eb935a4441a68feb6698
Merge PR #953 — Global Taxonomy V2 T7 confidence provenance audit
~~~

PR #953 does not touch the confluence contract, Trendline reference, Parent
Thesis, Lane Entry Timing, or READY admission surfaces.

## Final status

~~~text
PRESERVED_TRENDLINE_SOURCE_PARITY = PASS
PRESERVED_REFERENCE_TESTS = 7/7 PASS
CONFLUENCE_CONTRACT_TESTS = 14/14 PASS
TRENDLINE_ADAPTER_TESTS = 12/12 PASS
TOTAL_TARGETED_TESTS = 33/33 PASS

TRENDLINE_ENGINE_REWRITE = NO
CANONICAL_SNR_REPLACEMENT = NO
UNIVERSAL_TRENDLINE_GATE = NO
RUNTIME_MUTATION = NO
READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO

FINAL_STATUS = PASS_SESSION3_REUSED_TRENDLINE_EVIDENCE_ADAPTER
~~~

## Next allowed session

Session 4 only: complete the confirmed SOP Analysis Data Packet MACD(12,26,9)
multi-timeframe gap for D1 / 12H / 8H / 6H / 4H / 1H / 15M / 5M and wire
already-existing evidence sources into the reconciliation schema.

Do not create duplicate EMA, RSI, ATR, volume, taker, OI, funding,
spot-vs-futures, order-book, relative-strength, or market-context engines.
