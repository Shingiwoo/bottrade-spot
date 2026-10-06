# BS Focused Position — WATCH_ONLY WOF-2 Evidence / Live-Price Path

Date: 2026-10-06
Status: SOURCE VALIDATED / NO RUNTIME CUTOVER
Base main: `56c62fd7642fedc37e05112bc7e3e8614b222002`
Runtime baseline: FPI-8 presentation `44369fef12d52da51b5fa26046e91b3d6cf751cb`

## Canonical change manifest

```text
CHANGE_ID: SPOT_V4_FOCUSED_WATCH_ONLY_WOF2_EVIDENCE_V1
PLAN: BS_FOCUSED_POSITION_INTELLIGENCE_V1 / WOF-2
SECTOR_OWNER: NONE_CANONICAL / USER_MANUAL_WATCH_ADVISORY
CHANGE_TYPE: EVIDENCE_PATH
CANONICAL_BEHAVIOR_CHANGE: NO
DIRECTLY_AFFECTED: WATCH_ONLY evidence packet, compact observer projection, focused detail evidence path
INDIRECTLY_AFFECTED: future WOF-3 watch intelligence and WOF-5 UI semantics
EXPLICITLY_UNCHANGED: Unified BS, READY, PAPER, canonical Telegram, BE, LIVE order, holder state engine
INPUT_CONTRACT_CHANGE: WATCH_ONLY may consume existing backend price + candle/context providers
OUTPUT_CONTRACT_CHANGE: WATCH_ONLY exposes bounded current-price, 5M/15M/1H, BS context, Sonar evidence
SCHEMA_VERSION_BEFORE: focused evidence 1.0.0 / compact observer 1.0.0 / detail 1.0.0
SCHEMA_VERSION_AFTER: focused evidence 1.1.0 / compact observer 1.1.0 / detail 1.1.0
RESEARCH_EVIDENCE: WOF-1 contract + existing FPI adapter/runtime + Binance public market-data contract
HOLDOUT: NOT_APPLICABLE_EVIDENCE_PATH
FORWARD_VALIDATION: WOF-6 production cutover / runtime acceptance
REPLACED_RULE: WATCH_ONLY observer skips current-price provider and hides existing evidence
RETIRED_COMPONENTS: NONE
ROLLBACK_TARGET: source revert before WOF-2
DOCUMENTATION_UPDATED: YES
```

## Scope

WOF-2 implements evidence acquisition only.

```text
WATCH_ONLY
→ existing backend current-price provider
→ existing Binance Spot kline cache 5M / 15M / 1H
→ existing Unified BS opportunity / market-context / qualification
→ existing Unified Attention Sonar
→ bounded WATCH evidence projection
```

This phase does **not** implement the WOF-3 watch intelligence state machine.

## Current-price path

Before WOF-2, the compact observer requested current price only when:

```text
position_type = ACTIVE_MANUAL_POSITION
```

WATCH_ONLY therefore relied on weak/fallback evidence and the compact surface
could remain without current price.

WOF-2 changes the observer so both position types may read the existing backend
price provider:

```text
SPOT_ALERT_PRICE_CACHE
→ _focused_market_price_provider()
→ focused observer
→ WATCH_ONLY market_price evidence
```

No new exchange connection, WebSocket, REST collector, browser Binance
connection, scheduler, or timer is introduced.

## Timeframe evidence

Existing `SPOT_KLINE_CACHE` is reused for exactly:

```text
5m
15m
1h
```

WATCH_ONLY compact evidence contains only bounded metadata:

```text
status
source_id
observed_at
age_seconds
candle_count
```

The evidence packet still retains the existing bounded candle payload for later
server-side reasoning. Raw candles are not promoted to canonical BS authority.

## BS / Sonar context

WATCH_ONLY now explicitly carries source status for:

```text
Unified Opportunity
Unified Market Context
Unified Final Qualification
Unified Attention Sonar
```

Sonar watch evidence is limited to existing fields such as state, attention
score and pulse count when available.

Absence from the current discovery ranking remains non-fatal. Focused demand
continues to be independent of discovery ranking.

## No holder semantics

WOF-1 remains binding.

WATCH_ONLY still has no:

```text
actual entry
entry time
quantity
manual holder mode
return %
MFE
MAE
profit giveback
unrealized P&L
holder age
HOLD / PROTECT / EXIT semantics
```

The existing holder position-truth engine remains `NOT_APPLICABLE_WATCH_ONLY`.

WOF-2 adds:

```text
watch_evidence
state_engine_applied = false
watch_intelligence_applied = false
```

The second flag is intentional: WOF-3 is the phase that will implement
`WATCHING / SETUP_BUILDING / IGNITION_READY / IGNITION_ACTIVE /
SETUP_DEGRADED / DATA_STALE`.

## Presentation/API boundary

Compact observer rows may now carry:

```text
current_price
price_status
price_source
price_observed_at
watch_evidence_status
watch_timeframes
watch_bs_context
watch_sonar
```

The compact API consumes the observer snapshot instead of performing a second
WATCH_ONLY price fetch.

The lazy detail path may fetch the same existing backend price provider and
returns a bounded `watch_evidence` section. Holder P/L fields remain null.

UI wording/event semantics are not changed in this phase; those belong to WOF-5.

## Binance documentation verification

Official Binance Developer documentation was rechecked on 2026-10-06.

The current public market-data contract still exposes public Spot endpoints
including `GET /api/v3/klines` and `GET /api/v3/ticker/price`. WOF-2 does
not add direct calls to those endpoints; it continues to reuse the project's
existing backend caches/providers.

## Validation

```text
TARGETED_WOF2_TESTS            = 46/46 PASS
FOCUSED_POSITION_REGRESSION    = 124/124 PASS
PY_COMPILE                     = PASS
NEW_MARKET_COLLECTOR           = NO
NEW_SCHEDULER                  = NO
BROWSER_BINANCE_CONNECTION     = NO
WATCH_ONLY_CURRENT_PRICE       = YES
WATCH_ONLY_5M_15M_1H           = YES
WATCH_ONLY_BS_CONTEXT          = YES
WATCH_ONLY_SONAR_CONTEXT       = YES
WATCH_ONLY_RETURN_PCT          = NONE
WATCH_ONLY_MFE_MAE             = NONE
WATCH_ONLY_PNL                 = NONE
READY_MUTATION                 = NO
PAPER_MUTATION                 = NO
CANONICAL_TELEGRAM_MUTATION    = NO
BE_MUTATION                    = NO
LIVE_ORDER_CHANGE              = NO
RUNTIME_CUTOVER                = NO
```

Next scope: **WOF-3 — WATCH_ONLY intelligence engine**.
