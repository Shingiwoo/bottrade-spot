# BS Focused Position Intelligence V1 — FPI-4 State Engine SHADOW

Status: **IMPLEMENTED / SHADOW ONLY / PREDEPLOY VALIDATED / NOT WIRED TO PRODUCTION**  
Date: **2026-10-05**  
Change ID: **SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI4**  
Parent: **FPI-3 Position Truth + MFE/MAE**

## 1. Scope

FPI-4 adds the internal shadow state engine required by the frozen FPI plan.

Implemented state vocabulary:

~~~text
HOLD_HEALTHY
HOLD_STALLED
CONTINUATION_READY
CONTINUATION_ACTIVE
SECOND_IGNITION_READY
SECOND_IGNITION_ACTIVE
PROFIT_PROTECTION
HOLD_DEGRADED
EXIT_WARNING
INVALID
DATA_STALE
~~~

The engine is not user-facing authority.

~~~text
shadow_only         = true
automatic_promotion = false
recommendation      = null
user_visible_action = null
~~~

No Web UI action, Telegram action, BE instruction or live order is generated.

## 2. Baseline revalidation

Implementation was rebased and revalidated on:

~~~text
BS main
= 90f52ac70e5f093a631602aa0fa6177ed21f7460

MI main
= dd4532be74e50ff3e64504c22939be1f114259e4

BF main
= d1fae6e7c4d0fb79385213bf63c817a9b28f9222

production presentation
= account-ui-reporting-v2-b118cdb58db8d25118c3f04fdef066aa6c58c090

MI live provider
= inactive / disabled
~~~

Official Binance developer documentation was rechecked before implementation.
FPI-4 introduces no Binance endpoint and no new market-data collector.

## 3. New implementation

~~~text
spot_v4_web/focused_position_state.py
tests/test_spot_v4_focused_position_state_shadow_v1.py
~~~

FPI-2 evidence packets now contain:

~~~text
state_shadow
state_engine_applied     = true
state_engine_shadow_only = true
recommendation           = null
~~~

Compact fuel-history rows also preserve the current shadow state for later
FPI-5/FPI-9 replay and transition analysis.

## 4. State-engine evidence hierarchy

The engine follows the frozen FPI evidence priority:

~~~text
1. actual manual position truth / hard invalidation
2. 1H thesis-health shadow proxy
3. 15M pullback/reclaim shadow proxy
4. 5M immediate flow
5. relative strength vs BTC
6. internal Unified Attention Sonar
7. BTC/USDT.D context through existing market reference
8. external CoinSonar as amplifier only
9. reservoir/positioning as secondary evidence
~~~

External intelligence cannot independently create EXTEND/EXIT semantics.

## 5. Hard guards

### DATA_STALE

~~~text
packet data quality = DATA_STALE
→ shadow state = DATA_STALE
→ no aggressive shadow classification
~~~

### Hard user invalidation

If a fresh current price is at/below the user's explicit invalidation:

~~~text
state = INVALID
~~~

A candle wick alone is not used for this hard-invalid path.

### 1H thesis failure shadow proxy

A 1H failure requires closed bars only and a conservative combination of:

~~~text
two closes below EMA21
+
latest close below prior swing-low proxy
~~~

This may yield:

~~~text
state = INVALID
~~~

but remains explicitly:

~~~text
canonical_structure_authority = false
~~~

FPI-5 replay must validate whether this proxy is appropriately conservative.

## 6. 15M pullback/reclaim shadow proxy

Possible internal 15M states:

~~~text
HEALTHY
RECLAIMED
WICK_RECLAIMED
BROKEN_PENDING_RECLAIM
FAILED_RECLAIM
NEUTRAL
UNAVAILABLE
~~~

Important safety rule:

~~~text
low pierces support proxy
+
close reclaims support
→ WICK_RECLAIMED
→ not automatic EXIT
~~~

This implements the frozen “single wick != EXIT” requirement.

## 7. 5M immediate-flow proxy

Closed 5M bars are classified into:

~~~text
STRONG
RECOVERING
NEUTRAL
WEAK
COLLAPSE
UNAVAILABLE
~~~

Inputs are limited to:

~~~text
3-bar return
EMA13 relationship
recent-3 vs prior-6 volume ratio
~~~

This is a shadow research feature, not canonical strategy logic.

## 8. Relative strength

Current exact-symbol Unified Market Context is used for:

~~~text
5M / 15M / 1H RS state
15M coin-vs-BTC pp
~~~

When compact fuel history exists, current 15M relative strength is compared
against the prior stored sample.

Research-only shadow deltas:

~~~text
improving     >= +0.15 pp
deteriorating <= -0.15 pp
~~~

Without prior history, simultaneous 15M + 1H OUTPERFORMING is treated as
stable/supportive, not as proof of acceleration.

## 9. Internal Sonar

Internal Sonar is supportive when current state/pulse evidence is meaningful.

Reacceleration may be detected from current causal evidence such as:

~~~text
new pulse
new trigger key
pulse-count increase vs stored prior snapshot
state escalation vs stored prior snapshot
SECOND_LEG motion/activity tag
~~~

Second ignition requires internal Sonar plus structure/flow/RS confluence.

External CoinSonar cannot substitute for this internal requirement.

## 10. Second ignition

### SECOND_IGNITION_READY

Requires:

~~~text
1H healthy
+
15M accepted/reclaimed
+
5M flow recovering or strong
+
RS stable/improving
+
internal Sonar supportive
+
reacceleration not yet active
~~~

### SECOND_IGNITION_ACTIVE

Requires the same base plus:

~~~text
internal Sonar reacceleration
+
5M flow STRONG
~~~

External CoinSonar may append a supportive reason code but cannot create the
state by itself.

## 11. Continuation

Continuation states require accepted structure and internal evidence.

~~~text
CONTINUATION_READY
→ accepted structure
→ recovering flow
→ no confirmed RS degradation
→ internal Sonar supportive

CONTINUATION_ACTIVE
→ accepted structure
→ strong immediate flow
→ internal Sonar supportive
~~~

This was tightened during testing after an initial version proved too
optimistic without internal Sonar support.

## 12. Profit protection

PROFIT_PROTECTION is separate from INVALID.

Research-only initial thresholds:

~~~text
MFE >= 8%
giveback >= 2 pp
giveback >= 25% of MFE
and
vertical proxy true
and
1H not broken
and
current return still positive
~~~

Vertical proxy:

~~~text
large MFE within <= 6h
or
current >= EMA13 15M by >= 3%
~~~

Output remains shadow-only.

The engine explicitly records:

~~~text
NOT_AUTOMATIC_EXIT
~~~

Vertical price action does not become an automatic EXIT for an existing holder.

## 13. Exit warning

EXIT_WARNING requires multi-factor degradation.

Examples implemented:

~~~text
15M FAILED_RECLAIM
+
5M WEAK/COLLAPSE
+
RS weak/deteriorating
~~~

or:

~~~text
1H DEGRADED
+
15M FAILED_RECLAIM
+
5M WEAK/COLLAPSE
~~~

or:

~~~text
reservoir weakening
+
15M FAILED_RECLAIM
+
5M WEAK/COLLAPSE
~~~

A single external alert, one weak taker print, or 5M weakness alone cannot
produce EXIT_WARNING.

## 14. Major-mover protection

An advisory major-mover candidate may be inferred only from current causal
Sonar leader/SECOND_LEG evidence.

It is never assigned from future MFE.

Safety behavior:

~~~text
major mover + 5M weakness only
→ no EXIT_WARNING / INVALID

major mover + healthy 1H
→ warning suppressed unless
   15M failed reclaim + weak flow + weak RS all agree

1H confirmed shadow failure
→ INVALID shadow path still allowed
~~~

This preserves the delayed-mover protection requirement for FPI-5 validation.

## 15. HOLD states

### HOLD_HEALTHY

Used when:

~~~text
1H is not broken
15M pullback/reclaim is acceptable
no persistent immediate-flow collapse
no confirmed RS degradation
~~~

### HOLD_STALLED

Initial research-only stalled criteria include:

~~~text
age >= 60m
abs(current return) <= 1%
MFE <= 2%
no internal Sonar support
no thesis break
~~~

It can also act as the conservative fallback when core evidence is insufficient
for a stronger shadow state.

## 16. HOLD_DEGRADED

Used for meaningful deterioration without enough confluence for EXIT_WARNING:

~~~text
15M failed reclaim without full warning confluence
15M broken pending reclaim
1H degraded
RS weak/deteriorating
~~~

No execution action is emitted.

## 17. Threshold governance

All numeric FPI-4 thresholds are declared in:

~~~text
SHADOW_THRESHOLDS
~~~

They are explicitly:

~~~text
RESEARCH_ONLY
NOT_CANONICAL
NOT_USER_VISIBLE
NOT_EXECUTION_AUTHORITY
~~~

They must be tested in FPI-5 fixtures/replay before any promotion discussion.

## 18. Validation

Focused FPI-1 through FPI-4:

~~~text
62/62 PASS
python compile = PASS
~~~

Expanded relevant regression after rebase on latest main:

~~~text
74/74 PASS
2 known stale asset-version assertions deselected
~~~

Required FPI state cases covered:

~~~text
healthy pullback → HOLD
single wick reclaimed → NOT EXIT
failed 15M reclaim + weak flow + weak RS → EXIT_WARNING
closed 1H failure → INVALID shadow
vertical profitable move + giveback + HTF valid → PROFIT_PROTECTION
second-ignition confluence → SECOND_IGNITION_ACTIVE
second-ignition setup without reacceleration → SECOND_IGNITION_READY
external-only alert → cannot EXTEND/EXIT
major mover + only 5M weakness → cannot hard EXIT
stale packet → DATA_STALE
WATCH_ONLY → no position state
all mutation flags remain false
~~~

## 19. Production-shaped live dry-run

A read-only dry-run selected the current first eligible internal Sonar symbol
and used an ephemeral manual position only in memory.

Observed sample:

~~~text
symbol              = 牛来USDT
packet data quality = DATA_PARTIAL
position truth      = COMPLETE
current return      ≈ +2.6478%
MFE                 ≈ +3.2882%
MAE                 ≈ -0.2463%
giveback            ≈ 0.6404 pp

1H shadow proxy     = NEUTRAL
15M pullback        = HEALTHY
5M flow             = RECOVERING
RS 15M/1H           = OUTPERFORMING
internal Sonar      = IGNITION / reacceleration true
major mover tag     = true

shadow state        = HOLD_HEALTHY
confidence          = MEDIUM
recommendation      = null
user-visible action = null
~~~

The state remained HOLD_HEALTHY rather than EXTEND because the conservative
second-ignition contract requires 1H HEALTHY, not merely NEUTRAL.

No registry write and no runtime state mutation occurred.

## 20. Authority boundary

~~~text
shadow_only                        = true
automatic_promotion                = false
decision_authority                 = NONE_CANONICAL
execution_effect                   = NONE
recommendation                     = null
user_visible_action                = null
ready_mutation                     = false
paper_mutation                     = false
canonical_telegram_signal_mutation = false
be_mutation                        = false
live_order_change                  = false
~~~

## 21. Runtime boundary

FPI-4 remains Git-side reviewed source only.

~~~text
PRODUCTION_RUNTIME_CHANGE = NO
WEB_API_ROUTE_CHANGE       = NO
UI_CHANGE                  = NO
NEW_SERVICE                = NO
NEW_TIMER                  = NO
MI_SERVICE_CHANGE          = NO
READY_MUTATION             = NO
PAPER_MUTATION             = NO
CANONICAL_TELEGRAM_MUTATION= NO
BE_MUTATION                = NO
LIVE_ORDER_CHANGE          = NO
~~~

Next phase: **FPI-5 Historical / Fixture Replay**.
