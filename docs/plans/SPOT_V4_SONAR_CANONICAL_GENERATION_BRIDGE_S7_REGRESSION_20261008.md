# SPOT V4 Sonar Canonical Generation Bridge — Session 7 Regression / Governance

**Date:** 2026-10-08  
**PR:** #942  
**Scope:** Session 7 only  
**Runtime deployment:** NO

## 1. Objective

Prove the S2-S6 repair is ready for merge/deploy review without weakening:

- #865 entry-quality gates;
- #875/#916 MEDIUM/SWING behavior;
- Canonical READY authority;
- Signal Dev PAPER ownership;
- Telegram routing;
- LIVE-order hard block;
- causal/no-future-leakage guarantees.

No package installation was performed.

## 2. Base reconciliation

S7 began by reconciling PR #942 onto:

`2076d8a5dde45926ee28b83a336d6154ba062377`

The newer main commits were Capital Rotation B3 room/resistance work and related
canonical documentation. They did not touch the Sonar-generation repair source
surface. Main content was preserved and PR #942 overlays were reapplied.

Reviewed source head before documentation-only closeout:

`ddd9c57c350d3c9f400be4cae617052d3534aa39`

## 3. Binance verification

Official Binance Spot documentation was rechecked before regression closeout.

Still applicable:

~~~text
New Spot order authority:
POST /api/v3/order
signed TRADE endpoint

Exchange execution filters include:
PRICE_FILTER
LOT_SIZE
MIN_NOTIONAL
NOTIONAL
~~~

PR #942 does not change these exchange-facing rules and does not enable LIVE
orders.

## 4. Affected regression

The host has no project-local pytest/pandas/numpy environment and S7 did not
install one.

An existing pytest environment was reused:

`/home/ai-binance-futures-paper-trading-v3.1.4_r3.4.1-paper/.venv/bin/python`

Temporary import isolation was used only to avoid executing the unrelated
`screener_v33/__init__.py` pandas dependency during collection. For the two
Phase-6 runner tests, `BinancePublicClient` was replaced by a temporary inert
test stub because those tests verify state-writer/default-path behavior and do
not call Binance.

Executed affected suites:

~~~text
sonar_generation_request
unified_generation_requalification
final_entry_policy
final_qualification
final_target_exit
canonical_bs_plan_ready
fast_strength_first_admission
S6 causal replay
~~~

Result:

~~~text
192 PASS
0 FAIL
~~~

## 5. Broad cross-contract regression

Executed:

~~~text
entry_quality_s7_replay
entry_quality_s8_closeout
medium_swing_canonical_admission
PR916 S6 causal replay
lane_native_target_exit
ready_authority_cutover
final_signal_telegram_dryrun
sonar_generation_entry_timing
~~~

Result:

~~~text
69 PASS
0 FAIL
~~~

This covers the preserved #865 entry-quality outcomes through replay/closeout
and the #916 MEDIUM/SWING controls.

## 6. PR #916 frozen provenance refresh

Initial #916 replay comparison had one failure.

Forensic comparison proved:

~~~text
MEDIUM/SWING cases equal       = TRUE
FAST #865 controls equal       = TRUE
required outcomes equal        = TRUE
behavioral parity              = PASS
~~~

Only the source SHA256 values changed for:

~~~text
canonical_bs_plan_ready_v1.py
final_target_exit_plan_research_v1.py
~~~

Those are expected PR #942 source changes.

Therefore the frozen #916 artifact was refreshed for **source provenance only**.
No #916 expected decision, WAIT/PASS state, fixture result, or causal outcome
was changed.

The rerun passed.

## 7. Signal Dev PAPER regression

The repository's built-in manual Signal Dev harness was executed using the same
branch source.

Result:

~~~text
PHASE9_SIGNAL_DEV_TARGETED_TESTS = 24/24 PASS
~~~

It includes controls for:

- retroactive admission blocked;
- new post-activation READY only;
- canonical geometry use;
- lifecycle presentation;
- no generic Telegram route;
- duplicate-owner reconciliation;
- pre-TP1 failure behavior;
- execution-geometry rejection;
- trigger-only ownership.

Signal Dev remains the sole PAPER writer.

## 8. Telegram controls

Additional Telegram BF-style tests:

~~~text
10 PASS
0 FAIL
~~~

Together with:

- Signal Dev `existing_telegram_surface_and_no_generic_route`;
- final Signal Telegram dryrun in the 69-test broad batch;

this verifies the S7 Telegram route required by the plan without granting a
new Sonar Telegram writer.

## 9. Dependency-blocked suites

The following direct suites were **not** claimed PASS:

### Raw entry-quality forensic fixture collector

Blocked by unavailable `numpy`.

Replacement evidence used:

- entry-quality S7 replay;
- entry-quality S8 closeout;
- direct Phase-6 gate tests;
- PR #916 FAST #865 controls.

### Telegram initial-detection / presentation direct suites

Blocked by unavailable `pandas` through `screener_v33.config`.

Replacement evidence used:

- Signal Dev Telegram surface regression;
- final Signal Telegram dryrun;
- Telegram BF-style 10/10.

### lane_native_compatibility

Blocked because its qualification-evidence helper imports `pandas`.

Replacement evidence used:

- MEDIUM/SWING canonical admission;
- PR #916 replay;
- exact owner-source hash parity against main.

No package was installed merely to make these tests collect.

## 10. Static / ownership invariants

Changed Python files:

~~~text
py_compile = PASS
~~~

MEDIUM/SWING owners are byte-for-byte unchanged from main:

~~~text
canonical_medium_swing_admission_v1.py = SAME
lane_parent_thesis_lifecycle_v1.py      = SAME
lane_entry_timing_v1.py                 = SAME
~~~

Static scan of new/modified bridge owners found no direct:

~~~text
/api/v3/order writer
create_order/new_order/send_order
Telegram send writer
~~~

Signal Dev ownership checks:

~~~text
Signal Dev persists fast_strength_first gate = PASS
Sonar request sidecar is request-only         = PASS
PAPER owner preserved                          = PASS
~~~

## 11. S7 totals

Executed, non-overlapping regression paths:

~~~text
affected S2-S6          = 192 PASS
broad cross-contract    =  69 PASS
Signal Dev manual       =  24 PASS
Telegram BF style       =  10 PASS
--------------------------------
TOTAL                   = 295 PASS
FAIL                    =   0
~~~

## 12. Acceptance matrix

~~~text
FAST healthy controls reachable       = PASS
no unexplained all-WAIT collapse      = PASS
duplicate Generation                  = 0
duplicate PAPER identity              = 0
retroactive READY/admission           = 0
stale READY rebind                    = 0
lifecycle regression                  = 0 observed
MEDIUM/SWING behavior                 = unchanged
#865 entry-quality behavior           = preserved
Telegram owner                        = unchanged
Signal Dev PAPER owner                = preserved
LIVE order change                     = NO
future leakage                        = 0
runtime deployment                    = NO
~~~

## 13. Machine-readable evidence

`research/fixtures/spot_v4_sonar_canonical_generation_bridge_s7_regression_v1.json`

## 14. S7 verdict

~~~text
S7_FINAL_STATUS = PASS_PREMERGE_REGRESSION
READY_FOR_S8_MERGE_DEPLOY_REVIEW = YES
RUNTIME_DEPLOYED = NO
LIVE_ORDER_CHANGE = NO
~~~

## 15. Stop point

S7 stops here.

S8 has **not** started. The next bounded session must:

1. re-check current main/PR mergeability;
2. merge the reviewed PR;
3. deploy the exact merged SHA Git-first;
4. prove runtime source/hash parity;
5. run natural Unified BS + Sonar + Signal Dev PAPER acceptance;
6. verify Telegram consistency;
7. create deployment receipt.

No runtime mutation or restart occurred in S7.
