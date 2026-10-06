# BS Focused Position — WOF-4 Focused → MI Demand Continuity

Date: 2026-10-06
Status: SOURCE VALIDATED / NO RUNTIME CUTOVER
BotTrade base main: ab95dad5400b3f9657e3c9339df6883adec17fbc
MI reference main audited: dd4532be74e50ff3e64504c22939be1f114259e4
MI WOF-4 merged main: 60469018fa7a20b7c51e257fc70ef8d536e702c1
Production presentation runtime baseline: 44369fef12d52da51b5fa26046e91b3d6cf751cb

## Canonical change manifest

~~~text
CHANGE_ID: SPOT_V4_FOCUSED_WOF4_MI_DEMAND_CONTINUITY_V1
PLAN: BS_FOCUSED_POSITION_INTELLIGENCE_V1 / WOF-4
CHANGE_TYPE: DEMAND_CONTINUITY_WIRING
CANONICAL_BEHAVIOR_CHANGE: NO
DIRECTLY_AFFECTED: Focused observer demand export + MI dynamic consumer demand source
EXPLICITLY_UNCHANGED: WOF-3 state logic, Unified BS, READY, PAPER, Telegram, BE, LIVE order
RUNTIME_CUTOVER: NO
LEGACY_MI_REACTIVATION: NO
DOCUMENTATION_UPDATED: YES
~~~

## Problem confirmed

FPI-2 already implemented the registry-driven contract:

~~~text
SPOT_V4_FOCUSED_POSITION_DEMAND_V1
source_name    = SPOT_FOCUSED_POSITIONS
priority_class = CURRENT_MONITORED
priority_hint  = 20
~~~

but runtime production wiring remained incomplete:

~~~text
DEMAND CONTRACT / WRITER = IMPLEMENTED
OBSERVER WRITER CALL      = NOT WIRED
MI CONSUMER SOURCE        = NOT WIRED
~~~

The standalone legacy service remains intentionally inactive/disabled:

~~~text
market-intelligence-live-provider.service
active  = inactive
enabled = disabled
~~~

WOF-4 does not reactivate it.

## BotTrade producer wiring

The Focused observer now refreshes:

~~~text
research/spot_v4_focused_position_intelligence_v1/mi_demand_latest.json
~~~

on every observer cycle from the active Focused Position Registry.

Important ordering:

~~~text
read active focused registry
→ write focused MI demand artifact
→ build per-symbol focused evidence
~~~

Therefore demand continuity is independent of whether one evidence adapter build
temporarily fails.

The demand artifact is refreshed for both WATCH_ONLY and
ACTIVE_MANUAL_POSITION and contains current-cycle timestamps.

Stopped focused symbols disappear from the next demand snapshot.

## MI consumer wiring

The latest MI Dynamic Consumer Universe contract was audited from
Shingiwoo/market-intelligence main.

WOF-4 adds a demand source named SPOT_FOCUSED_POSITIONS at:

~~~text
/home/coin_screener_v4_0_0_rc1_1/
research/spot_v4_focused_position_intelligence_v1/
mi_demand_latest.json
~~~

with priority CURRENT_MONITORED / 20.

This is stronger than broad discovery priority and therefore a focused symbol
remains demanded even when it is absent from current discovery ranking.

The consumer uses payload timestamps. File mtime is not used to fabricate
freshness.

## Safety boundary

This change is demand plumbing only.

~~~text
new market collector       = NO
new Binance endpoint       = NO
new scheduler              = NO
legacy MI service start    = NO
legacy MI service enable   = NO
MI scoring mutation        = NO
MI promotion mutation      = NO
Unified BS mutation        = NO
READY mutation             = NO
PAPER mutation             = NO
Telegram mutation          = NO
BE mutation                = NO
LIVE order change          = NO
~~~

WOF-2/FPI existing backend price/candle providers remain the evidence source
for Focused Position Intelligence until the reviewed WOF-6 production cutover.

## Binance documentation verification

Official Binance Developer documentation was rechecked on 2026-10-06.
Public market-data endpoints still include GET /api/v3/klines and
GET /api/v3/ticker/price.

WOF-4 introduces no new direct Binance request and no new exchange connection.

## Validation

~~~text
BOTTRADE TARGETED REGRESSION       = 37/37 PASS
MI DYNAMIC CONSUMER TESTS          = 20/20 PASS
FOCUSED DEMAND BEFORE EVIDENCE     = PASS
ADAPTER FAILURE DEMAND CONTINUITY  = PASS
STOPPED SYMBOL REMOVAL             = PASS
FOCUSED > BROAD DISCOVERY PRIORITY = PASS
DISCOVERY-INDEPENDENT DEMAND       = PASS
LEGACY MI REACTIVATION             = NO
RUNTIME CUTOVER                    = NO
~~~

Next scope: WOF-5 — Live Alert + UI semantics.
