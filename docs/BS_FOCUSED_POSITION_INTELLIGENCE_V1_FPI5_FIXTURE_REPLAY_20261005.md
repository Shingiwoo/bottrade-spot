# BS Focused Position Intelligence V1 — FPI-5 Historical / Fixture Replay

Status: **PASS / RESEARCH VALIDATED / SHADOW REMAINS UNPROMOTED**
Date: **2026-10-05**
Change ID: **SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI5**
Parent: **FPI-4 State Engine SHADOW**

## Scope

FPI-5 validates FPI-4 against the fixture matrix frozen in the FPI plan.
It does not create user-visible actions and does not promote shadow thresholds.

Positive fixtures:
- healthy pullback then continuation
- second ignition / reacceleration
- vertical move that must not force exit
- failed reclaim that must warn and then invalidate on HTF failure
- LSK-style delayed / major-mover protection

Negative controls:
- false acceleration
- single reclaimed wick
- one weak taker / reservoir print
- stale internal Sonar
- external-only alert

Artifacts:
- research/spot_v4_focused_position_intelligence_v1/fpi5_fixture_catalog_v1.json
- scripts/spot_v4_focused_position_fixture_replay_v1.py
- research/spot_v4_focused_position_intelligence_v1/fpi5_replay_result_v1.json
- tests/test_spot_v4_focused_position_fixture_replay_v1.py

## Final replay

~~~text
fixtures total       = 10
positive fixtures    = 5
negative controls    = 5
PASS                  = 10
FAIL                  = 0
premature exit fails = 0
~~~

State sequences:

~~~text
healthy pullback
HOLD_HEALTHY -> CONTINUATION_ACTIVE

second ignition
SECOND_IGNITION_READY -> SECOND_IGNITION_ACTIVE

vertical profitable move
PROFIT_PROTECTION

failed reclaim
EXIT_WARNING -> INVALID

LSK-style delayed mover
HOLD_STALLED -> HOLD_DEGRADED -> INVALID

false acceleration
HOLD_DEGRADED

single wick
HOLD_HEALTHY

one weak reservoir print
HOLD_HEALTHY

stale internal Sonar
HOLD_HEALTHY

external-only alert
HOLD_HEALTHY
~~~

## LSK research boundary

The replay uses the existing repository research as a mechanics reference:

~~~text
docs/SPOT_V4_LSK_MAJOR_MOVER_HTF_EXIT_RESEARCH_V1.md
docs/SPOT_V4_CAUSAL_RISE_PROFILE_SELECTOR_VALIDATION_V1.md
~~~

Frozen research facts include LSK G2 entry 0.1135, first Binance Spot 2.0000
touch about 56h30m after entry, old 5M HL->BOS runner exit about +17.752%,
15M close structural runner about +7.75%, 1H close runner about +401.41%,
and 1H wick runner about +473.06%.

These are outcome/replay references only.

~~~text
future outcome / later MFE
-> never passed to FPI state-engine inputs
-> never used to create a production major-mover tag
~~~

The existing Rise Profile remains insufficient as a hard major-mover selector.
FPI-5 validates lifecycle protection mechanics only.

## Defect found by replay

The first replay exposed a real FPI-4 provenance defect:

~~~text
Sonar envelope status = STALE
+
payload still present
-> stale Sonar could still drive SECOND_IGNITION_ACTIVE
~~~

The same class of risk existed for stale optional RS, positioning and external
intelligence.

Repair:

~~~text
optional evidence is consumed only when status = FRESH

stale Sonar
-> available=false
-> supportive=false
-> reacceleration=false
-> major_mover_candidate=false

stale RS / positioning / external intel
-> not consumed for state classification
~~~

This repair remains Git-side shadow research code only in FPI-5.

## False-acceleration fixture correction

The first false-acceleration fixture accidentally left structure acceptable.
The fixture was corrected to contain explicit 15M failed-reclaim while keeping
acceleration evidence present.

Final result:

~~~text
false acceleration -> HOLD_DEGRADED
second ignition     -> blocked
~~~

This was a fixture defect, not a state-rule defect.

## Safety findings

No premature EXIT was produced by:
- healthy pullback
- single reclaimed wick
- one weak reservoir print
- stale Sonar
- external-only alert
- vertical move with HTF intact
- LSK-style micro weakness with HTF intact

Clear failure progressed:

~~~text
15M failed reclaim + 5M collapse + RS deterioration
-> EXIT_WARNING

confirmed 1H shadow failure
-> INVALID
~~~

## Validation

~~~text
fixture replay      = 10/10 PASS
python compile      = PASS
expanded regression = 83/83 PASS
known stale asset-version tests deselected = 2
~~~

Additional guards now cover stale internal Sonar, stale RS and stale
positioning.

## Promotion verdict

~~~text
PROMOTION_VERDICT = HOLD_SHADOW_FOR_FORWARD_EVIDENCE
AUTOMATIC_PROMOTION = NO
~~~

Fixture/replay PASS is necessary but not sufficient. Natural manual-position
forward evidence does not yet exist, so FPI-4 thresholds remain research-only.

## Authority and runtime boundary

~~~text
decision_authority                  = NONE_CANONICAL
execution_effect                    = NONE
recommendation                      = null
user_visible_action                 = null
ready_mutation                      = false
paper_mutation                      = false
canonical_telegram_signal_mutation  = false
be_mutation                         = false
live_order_change                   = false

PRODUCTION_RUNTIME_CHANGE = NO
WEB_API_ROUTE_CHANGE       = NO
UI_CHANGE                  = NO
NEW_SERVICE                = NO
NEW_TIMER                  = NO
MI_SERVICE_CHANGE          = NO
~~~

Next phase: **FPI-6 Root Web UI**.
