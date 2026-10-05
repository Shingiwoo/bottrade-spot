# BS Focused Position Intelligence V1 — FPI-2 Evidence Adapter

Status: **IMPLEMENTED / PREDEPLOY VALIDATED / NOT WIRED TO PRODUCTION**  
Date: **2026-10-05**  
Change ID: **SPOT_V4_FOCUSED_POSITION_INTELLIGENCE_V1_FPI2**  
Parent: **FPI-1 Focused Position Registry**

## 1. Scope

FPI-2 builds one normalized, read-only evidence packet per active focused
position:

~~~text
SPOT_V4_FOCUSED_POSITION_EVIDENCE_V1
~~~

This phase does not implement HOLD / EXTEND / WATCH / PROTECT / EXIT logic.

~~~text
recommendation      = null
state_engine_applied = false
~~~

No canonical or execution authority is introduced.

## 2. Baseline revalidation

Rechecked immediately before implementation:

~~~text
BS main
= 45c9623bf0b97e9f065d95cff462df5a6d91844c

MI main
= dd4532be74e50ff3e64504c22939be1f114259e4

BF main
= d1fae6e7c4d0fb79385213bf63c817a9b28f9222

production presentation
= account-ui-reporting-v2-b118cdb58db8d25118c3f04fdef066aa6c58c090

market-intelligence-live-provider.service
= inactive / disabled

/run/market-intelligence/latest.json
= missing
~~~

MI service state was inspected only. It was not started, enabled or restarted.

Official Binance Developer documentation was also rechecked for the existing
backend Spot kline and USD-M positioning/open-interest endpoint families before
implementation. FPI-2 adds no new derivatives HTTP client.

## 3. New implementation

~~~text
spot_v4_web/focused_position_adapter.py
tests/test_spot_v4_focused_position_adapter_v1.py
~~~

The adapter consumes FPI-1 registry records and existing source artifacts.

## 4. Evidence packet

Top-level packet contains:

~~~text
position_truth
market_price
bs_context
  opportunity
  market_context
  qualification
sonar
external_intelligence
mi_live
bs_positioning
market_reference
bf_historical_reference
candles
  5m
  15m
  1h
historical_fuel
observation_demand
source_priority_contract
source_summary
data_quality
~~~

Every source envelope exposes:

~~~text
source_id
provider_family
status
reason
model
schema_version
source_path
observed_at
age_seconds
freshness_threshold_seconds
data
~~~

Provider families are explicit:

~~~text
BS
MI
BF
EXTERNAL
BINANCE_SPOT
FPI
~~~

## 5. No synthetic evidence

Missing, stale or non-matching sources are not inferred from adjacent sources.

Examples:

~~~text
MI live file missing
→ MI = UNAVAILABLE / SOURCE_MISSING

focused symbol absent from current discovery
→ BS opportunity = UNAVAILABLE / SYMBOL_NOT_PRESENT
→ focused packet still exists

current market price unavailable
→ current price = UNAVAILABLE
→ no replacement with latest candle close

external intelligence missing
→ external amplifier = UNAVAILABLE
→ core packet remains valid

positioning row missing
→ BS positioning = UNAVAILABLE
→ no new direct futures fetch inside FPI adapter
~~~

Packet declares:

~~~text
synthetic_evidence             = false
duplicate_derivatives_collector = false
browser_binance_connections    = 0
~~~

## 6. Position truth

FPI-2 preserves the FPI-1 manual truth contract.

~~~text
actual_entry       = operator entry
entry_at           = operator entry time
user_invalidation  = USER SL / invalidation only
user_targets       = USER TP only
~~~

It does not replace these fields with canonical BS geometry.

~~~text
USER_SL absent      → UNSET
USER_TARGETS absent → UNSET
~~~

System checkpoints are not implemented in FPI-2.

## 7. Current market price

Preferred caller input is an existing backend market-stream snapshot.

Expected contract:

~~~text
symbol
price
observed_at
source
~~~

If it is unavailable, the adapter may use a fresh Unified Attention Sonar
current price with explicit source identity:

~~~text
BS_UNIFIED_ATTENTION_SONAR_CURRENT_PRICE
~~~

It does not synthesize a current price from candle history.

Current-price freshness threshold in V1 adapter:

~~~text
30 seconds
~~~

A stale/unavailable current price drives packet quality to DATA_STALE. It does
not create a recommendation because FPI-4 has not been implemented.

## 8. Existing BS context reuse

Read-only runtime artifacts:

~~~text
SPOT_V4_UNIFIED_OPPORTUNITY_V1
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1
SPOT_V4_UNIFIED_ATTENTION_SONAR_V1
SPOT_V4_EXTERNAL_INTELLIGENCE_SHADOW_V1
SPOT_V4_MAJOR_MOVER_CONTEXT_V1
~~~

Joins are exact by symbol. No nearest-symbol or rank-based substitution is
allowed.

BTC, USDT.D and relative-strength context is projected from the exact symbol
Unified Market Context row.

## 9. Candle source

FPI-2 reuses the existing backend-only:

~~~text
spot_v4_web.chart_data.SPOT_KLINE_CACHE
~~~

Intervals:

~~~text
5m
15m
1h
~~~

Bound:

~~~text
180 candles per interval
~~~

FPI does not create a second Binance Spot candle client.

CW presentation overlays are intentionally removed from the FPI evidence
projection:

~~~text
presentation_overlays_excluded_from_bs_authority = true
~~~

This preserves the existing rule that CW visual HH/HL/SnR overlays are not BS
structure authority.

## 10. MI contract

When present, FPI reads only the existing:

~~~text
MARKET_INTELLIGENCE_LIVE_PROVIDER_V1
~~~

and validates:

~~~text
execution_effect = NONE
advisory_only    = true
~~~

The current MI live document exposes normalized fusion/component evidence. It
does not expose the raw DerivativesContextFrame or CrossVenueFlowFrame in its
published V1 document.

Therefore FPI records explicitly:

~~~text
raw_derivatives_frame_exposed = false
raw_cross_venue_frame_exposed = false
~~~

No hidden reconstruction is performed.

At implementation time the production MI provider is inactive/disabled and its
live output is missing, so production-shaped dry-run correctly reports:

~~~text
MI = UNAVAILABLE / SOURCE_MISSING
~~~

Future MI wiring remains additive and must use the existing provider/dynamic
universe, not a new derivatives collector.

## 11. Existing BS positioning reuse

The adapter consumes persisted:

~~~text
SPOT_V4_MAJOR_MOVER_CONTEXT_V1
~~~

when the focused symbol already has a positioning row.

If the symbol is not present:

~~~text
BS positioning = UNAVAILABLE / SYMBOL_NOT_PRESENT
~~~

FPI-2 does not call:

~~~text
fapi.binance.com
/futures/data/*
~~~

and contains no urllib/urlopen derivatives client.

A later observer may refactor/reuse the existing BS positioning provider for
focused-demand symbols; it must not copy its network collector.

## 12. BF boundary

BF is represented only as historical/reference availability:

~~~text
funding/<symbol>
mark/<symbol>
klines/<symbol>
~~~

The FPI packet marks it:

~~~text
usage                = REPLAY_REFERENCE_ONLY
live_decision_source = false
status               = AVAILABLE_REFERENCE
~~~

No BF trading lifecycle is imported.

## 13. Focused demand independent of discovery

FPI-2 defines:

~~~text
SPOT_V4_FOCUSED_POSITION_DEMAND_V1
source_name    = SPOT_FOCUSED_POSITIONS
priority_class = CURRENT_MONITORED
priority_hint  = 20
~~~

Functions:

~~~text
build_focused_demand(...)
write_focused_demand(...)
~~~

The artifact is derived from ACTIVE focused positions, not Unified Discovery
rank.

Therefore the contract can keep a focused symbol demanded after it leaves
discovery ranking.

Important runtime boundary:

~~~text
DEMAND CONTRACT / WRITER = IMPLEMENTED
MI PRODUCTION CONSUMER WIRING = NOT ACTIVE
~~~

The MI runtime is currently disabled, so FPI-2 does not claim that production
MI observation continuity is already active.

## 14. Compact fuel history

FPI-2 adds bounded derived history support:

~~~text
fuel_history.jsonl
model = SPOT_V4_FOCUSED_POSITION_FUEL_HISTORY_V1
~~~

Only normalized focused evidence is retained:

~~~text
market price
MI normalized state
BS positioning
Sonar
market reference
source statuses
~~~

Not persisted:

~~~text
raw market ticks
full candles
external raw event stream
~~~

Per-position history is bounded to 2048 rows.

History is filtered from actual manual entry time when entry time exists.

## 15. Data quality

Packet-level values:

~~~text
DATA_FRESH
DATA_PARTIAL
DATA_STALE
~~~

V1 behavior:

~~~text
current price stale/unavailable
→ DATA_STALE

any 5m/15m/1h candle source stale
→ DATA_STALE

optional evidence missing
→ DATA_PARTIAL

all requested evidence fresh
→ DATA_FRESH
~~~

This is evidence quality only. No trading action is generated.

## 16. Validation

Unit and integration-oriented tests:

~~~text
FPI-2 evidence adapter tests + FPI-1 registry
= 34/34 PASS

FPI-2 + FPI-1 + relevant chart/Sonar regression
= 45/45 PASS
= 2 known stale asset-version assertions deselected
~~~

Focused adapter test coverage includes:

~~~text
explicit provenance
missing MI → UNAVAILABLE
symbol absent discovery → packet survives
focused demand independent of discovery
atomic focused-demand artifact
exact-symbol joins
stale market price → DATA_STALE
no synthetic current-price reconstruction
explicit Sonar price fallback
USER SL / TP separation
compact fuel history
BF reference-only semantics
source priority
no duplicate derivatives network client
existing kline-cache reuse
all mutation flags false
~~~

## 17. Production-shaped live-source dry-run

A read-only dry-run was executed from the isolated FPI-2 worktree against
current runtime sources using CHIPUSDT WATCH_ONLY.

Observed:

~~~text
packet model       = SPOT_V4_FOCUSED_POSITION_EVIDENCE_V1
5m candles         = 180 FRESH
15m candles        = 180 FRESH
1h candles         = 180 FRESH
opportunity        = FRESH
market context     = FRESH
Sonar              = FRESH
external intel     = FRESH
MI                 = UNAVAILABLE / SOURCE_MISSING
BS positioning     = UNAVAILABLE / SYMBOL_NOT_PRESENT
BF reference       = available
recommendation     = null
all mutation flags = false
~~~

No market-stream object was injected into this standalone dry-run. The explicit
Sonar current-price fallback was older than the 30-second price threshold, so:

~~~text
market_price = STALE
data_quality = DATA_STALE
~~~

This is expected fail-safe behavior and verifies that the adapter does not
pretend an old price is current.

## 18. Authority boundary

~~~text
authority                         = USER_MANUAL_POSITION_ADVISORY
decision_authority                = NONE_CANONICAL
execution_effect                  = NONE
ready_mutation                    = false
paper_mutation                    = false
canonical_telegram_signal_mutation= false
be_mutation                       = false
live_order_change                 = false
~~~

## 19. Runtime boundary

FPI-2 is merged as reviewed source but is not yet wired into the production Web
process or scheduler.

~~~text
PRODUCTION_RUNTIME_CHANGE = NO
WEB_API_ROUTE_CHANGE       = NO
UI_CHANGE                  = NO
NEW_SERVICE                = NO
NEW_TIMER                  = NO
MI_SERVICE_CHANGE          = NO
READY_CHANGE               = NO
PAPER_CHANGE               = NO
BE_CHANGE                  = NO
LIVE_ORDER_CHANGE          = NO
~~~

Next phase: **FPI-3 Position Truth + MFE/MAE**.
