
# SPOT V4 — CANDIDATE WORKSPACE / MULTI-CHART / ALERT PLAN V1

Date: 2026-10-02
Status: OPERATOR-FROZEN PLAN / IMPLEMENTATION PENDING
Repository: Shingiwoo/bottrade-spot

Planning base:

~~~text
GIT_MAIN_BASE = 5e4ac4980524b36d547742fc6c932408d5ffdc6c
CHANGE_TYPE = PRESENTATION + READ-ONLY MARKET DATA + USER ALERTING
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
BS_AUTHORITY_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
CANONICAL_TELEGRAM_SIGNAL_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
SONAR_THRESHOLD_CHANGE = NO
ANTI_CHASE_CHANGE = NO
FORWARD_COHORT_CHANGE = NO
~~~

This document freezes the latest operator decisions after SEB-7 so future implementation does not accidentally follow an older Live V3 layout.

The supplied Osiris screenshots are product/UI references only. Do not copy Osiris trading logic, scoring, thresholds, multi-exchange execution semantics, proprietary calculations, branding, or visual assets.

---

## 1. Final operator workflow

The root Live page remains a simple discovery/prioritization surface.

Selected-coin analysis moves to a dedicated Candidate Workspace.

Final flow:

~~~text
LIVE ROOT
  ↓
find candidate
  ↓
click candidate
  ↓
CANDIDATE WORKSPACE
  ↓
3 charts for the same symbol
  ↓
open Candidate Detail dropdown only if needed
  ↓
optionally create alert
~~~

This is manual decision support only.

---

## 2. Final Live root layout

Final root target:

~~~text
COMPACT HEADER
BTC | USDT.D | MARKET freshness | BS freshness | OPEN count

MARKET MOVERS
Top Gainers | Top Losers

TRADE DECISION BOARD
full width / compact

ROTATION CANDIDATES
full width / detailed

OPEN PAPER POSITIONS
compact
~~~

Final root must not contain:

~~~text
Candidate Detail
Multi-chart workspace
Alert editor
~~~

Those belong to the Candidate Workspace page.

### Transitional fastest-path cut

To minimize risk during the first implementation cut, the current root Candidate Detail may temporarily remain only long enough to add:

~~~text
Candidate Detail — SYMBOL
[ Open Chart ] [ Copy Detail ] [ Clear ]
~~~

Open Chart navigates to the Candidate Workspace.

After Candidate Workspace acceptance passes, universal candidate row click must open the Candidate Workspace and Candidate Detail must be removed from Live root.

The transitional root detail is not the final design.

---

## 3. Mandatory root layout correction

The current 50/50 comparison row is superseded.

Current / old:

~~~text
Trade Decision Board | Rotation Candidates
       ~50%           |       ~50%
~~~

Final:

~~~text
Trade Decision Board
FULL WIDTH / COMPACT
        ↓
Rotation Candidates
FULL WIDTH / DETAILED
~~~

Do not keep Rotation Candidates as a compact half-width table.

---

## 4. Trade Decision Board

Trade Decision Board remains a presentation/read-model and keeps Early Evidence integration from SEB.

It becomes full width but stays compact.

Keep filters:

~~~text
Mode:
ALL | FAST | MEDIUM | HOLD | ROTATION

Action:
ALL | ENTRY | NEAR | WATCH | WAIT
~~~

External-only Early Evidence remains attention-only and must never create canonical READY or execution.

The board's purpose is prioritization, not forensic detail.

---

## 5. Rotation Candidates

Rotation Candidates returns to a full-width detailed operator table.

It remains PRE-SIGNAL/source-candidate data and preserves validated source identity and source order.

Use only fields already available in current presentation/runtime evidence.

Target detailed columns:

~~~text
#
Coin
Score
Status / Stage
BS Dev / Blocker
1H Move
4H Move
24H Move
RS24 vs BTC
RS7D vs BTC            when available
Flow
Volume Accel
Taker
4H Structure
1H Structure
Room
Freshness
~~~

Missing values remain explicit NOT AVAILABLE / dash. Never synthesize zero.

Preserve:

~~~text
presentation_rank != source_rotation_rank
UNIFIED != RESERVE
~~~

The table may use local horizontal scroll on desktop if necessary, but the panel itself must be full width.

---

## 6. Universal candidate navigation

Final candidate sources:

~~~text
Top Gainers
Top Losers
Trade Decision Board
Rotation Candidates
Open PAPER Positions
~~~

All eventually open the same Candidate Workspace.

Primary route:

~~~text
/candidate?symbol=MOVRUSDT
~~~

Optional presentation provenance:

~~~text
source=MOVER_GAINER
source=MOVER_LOSER
source=DECISION_BOARD
source=ROTATION
source=PAPER
source=SEARCH
~~~

The source field is presentation provenance only.

---

## 7. Candidate Workspace purpose

The Candidate Workspace is a focused single-symbol trading workspace.

It contains:

~~~text
one selected symbol
BTC + USDT.D market context
candidate search
Candidate Detail dropdown
3 charts
alert actions
~~~

It should feel closer to a focused trading terminal than a research dashboard.

---

## 8. Candidate Workspace header

BTC and USDT.D remain visible in the workspace header.

Minimum header context:

~~~text
BTC/USDT
current price
1H move

USDT.D
current value
1H move

MARKET
LIVE / WARNING / STALE + age

BS
FRESH / STALE + age

OPEN
count
~~~

Reuse existing presentation sources.

Do not create a browser-side Binance connection for BTC or USDT.D.

---

## 9. Candidate search

Candidate Workspace includes candidate/symbol search.

Accepted examples:

~~~text
MOVR
MOVRUSDT
HEMI
HEMIUSDT
~~~

Normalization:

~~~text
trim whitespace
uppercase
MOVR -> MOVRUSDT
~~~

Search is not restricted to Rotation Candidates.

If a valid Binance Spot USDT pair exists but current BS has no candidate:

~~~text
CURRENT BS CANDIDATE = NO
CURRENT PLAN = NONE
~~~

Charts may still display.

Do not synthesize a plan for a chart-only symbol.

Invalid, unsupported, or delisted symbols fail closed.

---

## 10. Candidate Detail moves into dropdown

Candidate Detail becomes a collapsible dropdown/panel inside Candidate Workspace.

Default visual state:

~~~text
COLLAPSED
~~~

Example header:

~~~text
▸ Candidate Detail / BS Plan — MOVRUSDT
~~~

Expanded semantic order preserves current behavior:

~~~text
01 CURRENT CONDITION
02 SONAR / EARLY DETECTION
03 CURRENT ACTIONABILITY
04 NEXT CONDITION
05 SIGNAL / TRADE PLAN      only when a current real plan exists
06 RISK / TARGET / ROOM     only when valid current geometry exists
~~~

Use existing data only.

SEB Early Evidence first/peak/persistence/current semantics remain available in section 02.

---

## 11. Canonical BS plan stays out of charts

The operator explicitly does not want canonical BS Entry/SL/TP overlays on chart.

Charts show only:

~~~text
candles
SnR
HH
HL
LH
LL
~~~

Charts do not draw:

~~~text
BS Entry
BS SL / invalidation
TP1..TP10
risk box
position sizing
READY price line
~~~

Canonical BS plan remains in Candidate Detail dropdown only.

---

## 12. Multi-chart layout

Exactly three charts are shown for the same selected symbol.

Desktop target:

~~~text
┌──────────────────────────┬──────────────────────────┐
│ Chart A                  │ Chart B                  │
│ SYMBOL                   │ SYMBOL                   │
│ timeframe selector       │ timeframe selector       │
│ candle + SnR + HHHL      │ candle + SnR + HHHL      │
└──────────────────────────┴──────────────────────────┘

┌─────────────────────────────────────────────────────┐
│ Chart C                                             │
│ SYMBOL                                              │
│ timeframe selector                                  │
│ candle + SnR + HHHL                                 │
└─────────────────────────────────────────────────────┘
~~~

The spatial reference is the supplied Osiris screenshot: two smaller charts plus one larger chart.

Do not reproduce the full Osiris dashboard.

Mobile/tablet may stack all three charts.

---

## 13. Default timeframes

Fastest V1 implementation uses fixed defaults:

~~~text
Chart A = 5M
Chart B = 15M
Chart C = 1H
~~~

V1 does not need dynamic Lane-based defaults.

Reasoning:

~~~text
5M  = micro/execution structure
15M = primary entry/continuation structure
1H  = higher-context structure
~~~

---

## 14. Per-chart timeframe selector

Each chart has an independent selector.

Supported V1 set:

~~~text
5M
15M
30M
1H
4H
1D
~~~

5M is the minimum supported V1 timeframe.

No 1M chart is required.

Changing one chart must not change the other two.

All charts always remain on the same selected symbol.

---

## 15. Chart market-data architecture

Preserve current safety/performance direction:

~~~text
browser direct Binance connections = 0
~~~

Preferred flow:

~~~text
Candidate Workspace browser
        ↓
BOTTRADE presentation/backend chart endpoint
        ↓
bounded Binance Spot market-data access/cache
~~~

Do not open three independent Binance streams in the browser.

Do not reuse Market Movers data as candle history unless its contract actually contains complete OHLCV.

Chart request inputs should be bounded to:

~~~text
symbol
interval
limit
~~~

Initial load may batch 5M/15M/1H or use bounded per-timeframe requests, whichever is simpler and lighter.

Changing one chart timeframe reloads only that chart.

Suggested first-load bar ranges for implementation benchmarking:

~~~text
5M   200–300
15M  200–300
30M  180–250
1H   180–250
4H   150–220
1D   120–180
~~~

Freeze exact limits from measurement during implementation; these are presentation limits, not trading rules.

---

## 16. Chart overlays

V1 overlays are intentionally minimal:

~~~text
SnR
HH / HL / LH / LL
~~~

Out of scope for V1:

~~~text
RSI
StochRSI
EMA stack
MACD
Fibonacci
volume profile
orderbook density
heatmap
funding panel
full indicator suite
~~~

Candlestick volume bars are optional only if they add negligible cost.

---

## 17. SnR and HHHL provenance

Preferred annotation source:

~~~text
EXISTING_BS_STRUCTURE
~~~

when exact timeframe structure is already available.

If chart-local derivation is necessary:

~~~text
CHART_DERIVED_PRESENTATION_ONLY
~~~

Chart-derived structure must remain:

~~~text
decision_authority = NONE
execution_effect = NONE
not written back into BS
not used to qualify READY
not used to alter Rotation rank
not used to alter Sonar
~~~

Never silently label chart-derived structure as canonical BS structure.

---

## 18. Chart interaction

Required V1:

~~~text
zoom
pan
crosshair price/time readout
timeframe switch
symbol switch
~~~

Optional later enhancement:

~~~text
crosshair time synchronization across all three charts
~~~

Crosshair sync must not block first V1 delivery.

---

## 19. Alert entry point

Candidate Workspace header includes:

~~~text
[ Create Alert ]
~~~

Alert modal/panel may use the supplied Osiris screenshot as UX inspiration, but BOTTRADE semantics and authority boundaries remain independent.

Required alert classes:

~~~text
1. PRICE / MOVE ALERT
2. BS ENTRY ALERT
3. CUSTOM ENTRY ALERT
~~~

---

## 20. Price / Move Alert

Supported V1 condition families:

~~~text
PRICE_ABOVE
PRICE_BELOW
PRICE_IN_ZONE
MOVE_UP_PCT
MOVE_DOWN_PCT
~~~

Supported monitoring windows should align with chart TFs where practical:

~~~text
5M
15M
30M
1H
4H
1D
~~~

Direction may be:

~~~text
UP
DOWN
ANY        only when supported by the condition
~~~

Lifecycle:

~~~text
ARMED
TRIGGERED
EXPIRED
CANCELLED
~~~

Optional repeating behavior:

~~~text
RE-ARM AFTER EACH TRIGGER
~~~

Default is one-shot.

---

## 21. BS Entry Alert

BS Entry Alert observes existing BS state only.

Possible operator-selected targets:

~~~text
NEAR ENTRY
ENTRY NOW
READY
specific current blocker cleared
~~~

Exact supported labels must be mapped from the current presentation contract during implementation.

Unsupported labels must not be invented.

This alert does not modify BS.

---

## 22. Custom Entry Alert

Purpose: allow a manual/custom alert plan when canonical BS has not emitted the desired signal.

Plan may come from manual analysis or a ChatGPT analysis.

V1 flow:

~~~text
ChatGPT/manual analysis
        ↓
structured JSON
        ↓
operator copies it
        ↓
Import Custom Plan
        ↓
strict validation
        ↓
preview
        ↓
operator explicitly ARM ALERT
~~~

There is no automatic ChatGPT-to-BOTTRADE write path in V1.

No imported payload may execute code.

No free-form expression evaluation is allowed.

---

## 23. Custom alert schema

Working schema:

~~~text
SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1
~~~

Conceptual example:

~~~json
{
  "schema": "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1",
  "symbol": "HEMIUSDT",
  "side": "LONG",
  "timeframe": "15M",
  "entry": {
    "type": "ZONE",
    "low": 0.00642,
    "high": 0.00650
  },
  "conditions": {
    "all": [
      {"type": "PRICE_IN_ZONE"},
      {"type": "HL_CONFIRMED", "timeframe": "15M"},
      {"type": "SNR_RECLAIM", "timeframe": "15M"}
    ]
  },
  "invalidation": 0.00628,
  "targets": [0.00675, 0.00705],
  "expires_in_hours": 8,
  "repeat": false,
  "note": ""
}
~~~

The schema may be refined during implementation while preserving authority and validation rules.

---

## 24. Custom condition whitelist

Only explicit machine-readable conditions backed by current runtime data may be enabled.

Candidate whitelist:

~~~text
PRICE_IN_ZONE
PRICE_ABOVE
PRICE_BELOW
CANDLE_CLOSE_ABOVE
CANDLE_CLOSE_BELOW
MOVE_UP_PCT
MOVE_DOWN_PCT

HH_CONFIRMED
HL_CONFIRMED
LH_CONFIRMED
LL_CONFIRMED

SNR_BREAK
SNR_RECLAIM
SNR_RETEST

BS_STATUS_IN
BLOCKER_CLEARED
~~~

Unknown condition types fail validation.

Do not silently ignore them.

---

## 25. Custom-plan authority boundary

Custom Entry Alert is a user-manual alert artifact.

Required semantics:

~~~text
authority = USER_MANUAL_ALERT
decision_authority = NONE
execution_effect = NONE

canonical_ready = false
automatic_promotion = false

ready_mutation = false
paper_mutation = false
canonical_telegram_signal_mutation = false
be_mutation = false
live_order_change = false
~~~

The UI must label the artifact:

~~~text
CUSTOM PLAN
~~~

not:

~~~text
CANONICAL READY
~~~

---

## 26. Forbidden custom path

Never allow:

~~~text
Custom JSON
→ canonical READY
→ PAPER
→ BE
→ LIVE
~~~

Also forbidden:

~~~text
Custom alert
→ change BS score
→ change Rotation rank
→ change Lane / Strategy / Profile
→ change anti-chase
→ change target engine
~~~

Any future promotion path requires a separate architecture/review.

---

## 27. Notifications

Minimum V1 destination:

~~~text
WEB / IN-SITE
~~~

Desired later destination:

~~~text
TELEGRAM
~~~

Telegram custom alerts may only be added through a verified non-canonical alert delivery path.

Custom alert rendering must remain visibly different from canonical BS Telegram signal formatting.

Example custom notification:

~~~text
CUSTOM ENTRY ALERT
HEMI/USDT
Condition met
Source: USER CUSTOM PLAN
Canonical BS READY: NO
~~~

Browser push is optional and not required for V1.

---

## 28. Alert storage and evaluation

Alert state must be separate from canonical BS state.

Minimum identity/state:

~~~text
alert_id
schema_version
symbol
alert_type
created_at
armed_at
expires_at
status
repeat
source
last_evaluated_at
last_triggered_at
trigger_count
~~~

Evaluation must be causal and deterministic.

No future candle data.

No post-trigger rewriting of the original armed condition.

---

## 29. Alert failure behavior

Malformed import:

~~~text
reject
do not arm
~~~

Stale market data:

~~~text
do not trigger
show STALE / WAITING FOR FRESH DATA
~~~

Unavailable BS state:

~~~text
do not synthesize state
show SOURCE UNAVAILABLE
~~~

Telegram delivery failure:

~~~text
record trigger
record delivery failure explicitly
canonical BS remains unaffected
~~~

---

## 30. ChatGPT custom-plan workflow

When the operator asks ChatGPT for a custom entry plan intended for BOTTRADE import, preferred output is:

~~~text
human-readable analysis
+
copyable SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1 JSON
~~~

The user still reviews and explicitly arms the alert in BOTTRADE.

Schema validity does not make ChatGPT output canonical or authoritative.

---

## 31. Responsibility boundaries

~~~text
LIVE ROOT
= find and prioritize symbols

CANDIDATE WORKSPACE
= inspect one symbol
= read BS detail on demand
= search another symbol
= create alerts

CANONICAL BS
= decide what is trade-worthy
= produce canonical trade plan

BE
= execute an authorized plan
~~~

Do not leak responsibilities between layers.

---

## 32. Performance constraints

Root:

~~~text
chart candle preload = 0
chart work for hidden workspace = 0
~~~

Workspace:

~~~text
load selected symbol only
load selected 3 initial intervals only
cache bounded chart data
one changed TF reloads one chart
abort stale requests after symbol switch
~~~

Target browser Binance connection count:

~~~text
0
~~~

---

## 33. Stale-selection safety

If user switches:

~~~text
MOVR → HEMI
~~~

a late MOVR response must never overwrite HEMI.

Use:

~~~text
symbol
request sequence/version
opportunity/generation identity where available
~~~

Chart-only symbols use symbol + request sequence.

---

## 34. Responsive behavior

Desktop:

~~~text
2 charts on top
1 wide chart below
Candidate Detail collapsed
~~~

Tablet:

~~~text
2 top if readable
otherwise stack
~~~

Mobile:

~~~text
header
search
Candidate Detail dropdown
Chart A
Chart B
Chart C
alerts
~~~

No page-level horizontal overflow.

Rotation Candidates may use local horizontal scroll.

---

## 35. Visual direction

Allowed inspiration from supplied Osiris screenshots:

~~~text
dark trading-terminal feel
clear symbol header
simple timeframe selectors
clean horizontal SnR
readable structure markers
compact alert modal
~~~

Do not clone:

~~~text
brand
exact styling
copyrighted assets
proprietary logic
all indicators
all exchange panels
~~~

BOTTRADE keeps its own identity.

---

## 36. Implementation sequence — maximum 20 minutes per session

Every session stops within 20 minutes and reports DONE / NOT DONE.

### CW-0 — read-only audit

Read:

~~~text
latest Git main
runtime exact SHA
current Live root
current Candidate Detail
Rotation candidate fields
existing SnR/structure sources
current Binance market-data path
current notification paths
SEB forward watermark
latest Binance Spot market-data documentation
~~~

No mutation.

### CW-1 — root layout correction

Implement only:

~~~text
Trade Decision Board = full width
Rotation Candidates = full width detailed
~~~

No charts yet.

### CW-2 — Candidate Workspace shell

Implement:

~~~text
/candidate?symbol=
workspace header
BTC + USDT.D
candidate search
collapsed Candidate Detail reuse
Open Chart button in transitional root Candidate Detail
~~~

### CW-3 — chart endpoint + one 5M chart

Prove:

~~~text
backend-only market data
bounded candles
symbol validation
stale request protection
no BS mutation
~~~

### CW-4 — full 3-chart workspace

Add:

~~~text
Chart A 5M
Chart B 15M
Chart C 1H

selectors:
5M / 15M / 30M / 1H / 4H / 1D
~~~

### CW-5 — SnR + HHHL

Add only:

~~~text
SnR
HH / HL / LH / LL
~~~

Provenance must be explicit.

### CW-6 — final root navigation cutover

After workspace acceptance:

~~~text
all candidate row clicks
→ Candidate Workspace

remove Candidate Detail from root
~~~

### ALERT-1 — Price/Move + BS Entry alert

Add:

~~~text
Create Alert
price/zone
percent move
BS state alert
ARM/CANCEL/EXPIRE
web notification
~~~

### ALERT-2 — Custom plan import

Add:

~~~text
Import Custom Plan
JSON validation
preview
explicit ARM
CUSTOM PLAN label
~~~

### ALERT-3 — repeat + Telegram custom delivery

Only after notification infrastructure audit:

~~~text
re-arm
separate custom Telegram rendering
delivery receipts
delivery failure state
~~~

### DEPLOY — exact-SHA

Only after scoped tests:

~~~text
merge exact SHA
detached validation
immutable release
minimal scoped service restart
hash parity
HTTP acceptance
rollback receipt
Git closeout
~~~

---

## 37. Root-layout tests

Required:

~~~text
Trade Decision Board full width
Rotation Candidates full width
Rotation detailed columns use current data only
source order preserved
UNIFIED / RESERVE preserved
no root candle preload
~~~

Final CW-6:

~~~text
Candidate Detail absent from root
row click opens Candidate Workspace
~~~

Transitional CW-2:

~~~text
Open Chart works from current Candidate Detail
~~~

---

## 38. Candidate Workspace tests

Required:

~~~text
BTC visible
USDT.D visible

MOVR search -> MOVRUSDT
MOVRUSDT -> MOVRUSDT
invalid symbol fails closed

valid Spot pair without BS candidate:
chart works
CURRENT BS CANDIDATE = NO
CURRENT PLAN = NONE

three charts use same symbol
default TF = 5M / 15M / 1H
each selector independent

5M minimum
1M absent

Candidate Detail collapsed by default
real BS plan only in dropdown
no BS plan price lines on chart
~~~

---

## 39. Chart safety tests

Required:

~~~text
browser Binance connections = 0
bounded candle response
invalid interval rejected
invalid symbol rejected
stale response cannot overwrite new symbol

SnR/HHHL provenance explicit
chart-derived structure never writes BS
chart-derived structure never creates READY
~~~

---

## 40. Alert tests

Price / Move:

~~~text
one-shot triggers once
repeat only when explicitly enabled
expired alert does not trigger
stale market data does not trigger
~~~

BS Entry:

~~~text
reads actual current BS state
does not mutate BS
unsupported state rejected
~~~

Custom import:

~~~text
valid schema -> preview
unknown condition rejected
invalid geometry rejected
malformed JSON rejected
no code/expression execution
explicit ARM required
~~~

Authority:

~~~text
custom alert cannot create READY
custom alert cannot create PAPER
custom alert cannot alter canonical Telegram signal
custom alert cannot reach BE
custom alert cannot create LIVE order
~~~

---

## 41. Regression requirements

Must cover current:

~~~text
Live root
Market Movers
Trade Decision Board
SEB Early Evidence
Rotation Candidates
Open PAPER
Candidate Detail semantics
SonarV2
Observation
Performance
relevant research pages
canonical governance
~~~

SEB forward-validation cohort remains untouched.

The production forward watermark must not be reset by chart/UI/alert work.

Do not mix threshold tuning into this implementation.

---

## 42. Exact non-goals

Not part of this plan:

~~~text
new BS strategy
new entry gate
new Sonar threshold
new anti-chase threshold
new Lane semantics
new target/exit logic
automatic custom-signal promotion
automatic order execution
multi-exchange charting
Osiris density replication
full indicator suite
1M chart
~~~

---

## 43. Final accepted operator experience

~~~text
open Live
↓
BTC + USDT.D context visible
↓
Market Movers
↓
full-width compact Trade Decision Board
↓
full-width detailed Rotation Candidates
↓
click candidate
↓
Candidate Workspace
↓
same-symbol charts:
5M / 15M / 1H
↓
change each chart independently:
5M / 15M / 30M / 1H / 4H / 1D
↓
chart overlays:
SnR + HH/HL/LH/LL only
↓
open Candidate Detail dropdown when needed
↓
read current BS / Sonar / actionability / plan
↓
optionally Create Alert
~~~

Canonical BS plan stays out of charts.

---

## 44. Custom ChatGPT-plan acceptance

Operator may ask ChatGPT for a manual/custom entry plan.

ChatGPT may return a copyable structured payload.

User pastes it into Import Custom Plan.

UI must:

~~~text
validate
preview
label CUSTOM PLAN
require explicit ARM
~~~

If conditions are met, a CUSTOM ENTRY ALERT may fire through configured alert channels.

It must remain distinguishable from canonical BS READY/signal at every layer.

---

## 45. Safety summary

~~~text
BS
= trade-worthiness authority
= canonical plan producer

Candidate Workspace
= read-only/manual decision support

Chart annotations
= read-only presentation

User custom plan
= manual alert only

BE
= unchanged
~~~

Required invariants:

~~~text
UI/chart decision_authority = NONE
UI/chart execution_effect = NONE

READY_MUTATION = NO
PAPER_MUTATION = NO
CANONICAL_TELEGRAM_SIGNAL_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
THRESHOLD_CHANGE = NO
ANTI_CHASE_CHANGE = NO
FORWARD_WATERMARK_RESET = NO
~~~

---

## 46. Next engineering-session startup

Start from latest merged main, not the planning base if main has advanced.

Mandatory:

~~~text
1. read this plan completely
2. read Active Strategy Workflow Handoff
3. read current Final Live UI V3 docs as baseline/history
4. read SEB-7 final closeout
5. verify latest Git main
6. verify production presentation exact SHA
7. verify SEB forward watermark unchanged
8. audit chart/structure data sources
9. re-check official Binance Spot market-data docs
10. execute CW-0 only
11. stop within 20 minutes
~~~

Do not combine CW-0 with threshold, strategy, READY, or execution work.

---

## 2026-10-10 — P4-S02: Discovery History → Candidate Workspace → Analisis Ulang

**Status: SOURCE_ONLY / DRAFT / NOT MERGED / NOT DEPLOYED.** This is completion of existing P4 Candidate Workspace ownership under the FINAL P0–P8 roadmap, not a second scanner, strategy, trading authority, data store, independent API service or periodic collector. Start evidence: P4-S01 `/mnt/spot/ext/tmp/spot-live-ui-p4-s01-20261010/p4_s01_source_contract_receipt.json`, source P3 `348b3a6e9650db2a1d7b38481e55ac6e54e8c8f2`; SOP-ANALISIS-CRYPTO-v2.1.md. The S8 #988 immutable root boundary and P8 strict frozen S7 remain separate hard gates.

### Exact existing Web implementation

- Reuse `spot_v4_web/app.py` and `/candidate` + existing JS/CSS; add one **GET-only child route** at `/api/v2/candidate-workspace/{symbol}/history?offset=0&limit=40&source=ALL` inside the same Web FastAPI app. This is an operator-triggered, per-symbol historical read-only **projection** of existing journals, **not** a producer/store/timer and is NOT added to `/api/v3/live-root` 30-second payload. Only six fixed source journal paths under the configured BS presentation research root can be read; user input controls **symbol and bounded pagination/source filter**, never filesystem paths. Each scan capped to **32 MiB per source**, each source retained event projection to **3,000** rows; server response page `1..60`, offset `0..2000`. Fingerprint (`st_size`, `st_mtime_ns`) bounds cache to 10 request-key combinations. No exchange polling, Telegram request, Generation re-arm, BS/PAPER/BE writes, signal selection authority, or status mutation.
- Source journal categories: FAST Strength (episode/open-close); Sonar Entry Decision (`decision_id`, `from→to`); Sonar Qualification (`from→to`); Unified Opportunity (exact opportunity ID); Generation (exact `(opportunity_id,generation_id)` where present); Canonical Plan (historical `event_type`, exact IDs/signal/hash where present). **No source event journal scanned here has a historical detection-price field**. All historical displayed rows therefore show `HISTORICAL PRICE UNAVAILABLE`; current/later price is NEVER substituted, and source-specific first observed event is NEVER called the lifetime first discovery.
- Sonar event decision rows do not carry `opportunity_id/generation_id`, so return **`UNLINKED`** rather than fabricating an exact relationship by symbol. An older canonical `READY_EMITTED` row has `authority=HISTORICAL_CANONICAL_EVENT_ONLY`, not current READY or `ENTRY NOW`; its old IDs do not bind to another current generation. Missing/unreadable/truncated journal data are marked `EVIDENCE_UNAVAILABLE` or `PARTIAL` with source coverage, never synthetic backfill.
- Existing `/candidate` Workspace symbol search renders `Histori Deteksi`, source filter, bounded pagination, UTC→WIB timestamps, source ID and current/historical context. **RLCUSDT is a required acceptance case:** on P4-S01 VPS snapshot it had FAST/Sonar/Opportunity history but did not appear in `candidate_reconciliation.rows`; search must still load its history, marked `HISTORICAL / NOT CURRENT BS`. MAGIC and KAIA remain positive source-history cases; PIXEL, C98 and ALT status is evaluated dynamically, not hardcoded. `Analisis Ulang · Manual` re-fetches CURRENT Workspace evidence and opens the existing read-only detail modal, instead of reusing historical shadow READY; absent BTC, USDT.D, 5M/15M/1H/4H and historical price must remain explicitly unavailable/recheck. No new external ChatGPT integration, trading recommendation, BUY order, or automatic plan.
- Existing P0–P3 trio, Movers 10+10/1h/4h/24h, Focused Positions, Macro, Lane, historical pages and old alerts remain unchanged. Candidate JS/CSS static cache-busts updated with *six version-only legacy UI test expectations*, retaining those tests rather than waiving them. Former S7 strict source-manifest fixture unmodified.

### Evidence/acceptance at source-only SHA

- Deterministic **10/10** new Python tests: RLC historical without current membership, past READY from old opportunity, Sonar shadow unlinked, two-episode separation, source-filtered pagination, bad symbol/filter/page rejection, absent/corrupt/missing source, byte-capped scan, file hash before/after no writes, MAGIC shadow never promoted.
- Focused P0–P3/Web/Workspace plus P4 regressions: **275/275 PASS** using isolated VPS QA dependencies. Read-only scan of actual existing VPS journals: **RLC 2,318** events in six allowlisted source journals and MAGIC 2,105 at test timestamp; about **1.0–1.3 seconds per per-symbol local call** on this snapshot; future sizes/load must be verified at cutover. Note: `RLC current=false` was observed on prior P4-S01 snapshot, not a permanent RLC classification. No test fixture imported into production.
- Headless Chromium on virtual origin, existing `GET /api/v2/candidate-workspace/..` JSON snapshot and GET-only generated history snapshots: **1440/1200/768/390 px PASS**, RLC historical search and MAGIC current, 40 source-labeled events and `HISTORICAL PRICE UNAVAILABLE`, `Analisis Ulang` opens existing detail, Escape closes; 0 page JS exceptions, 0 non-GET attempts and 0 document overflow. Screenshots/fixture receipts remain on private VPS QA temp, not shipped as production source.
- Known gate: Browser is a **recorded-snapshot GET-only test**, not current exact-SHA Web deployment. P4-S03 still must verify independent real-source acceptance, search/filters and disclosure for MAGIC/KAIA/BAT/ZK/RLC/PIXEL/C98/ALT, source freshness, JS and full regression, with Web-only release gate/rollback approved separately; P8 S7 fail remains hard-blocked. The user-supplied MAGIC 1 Oct `$0.05370` and 7 Oct `$0.07180` historical reference are **not** proven by these journal channels, and MUST NOT be claimed validated.

**Roll-back:** git revert the P4 branch commit, restore P3 `348b3a6e9650db2a1d7b38481e55ac6e54e8c8f2` code, no runtime rollback required because `DEPLOY=NO`. No root/BS/PAPER/BE/live mutation occurred. The only authority for canonical READY remains the frozen BS+exact PAPER/current execution gate.

### Wider regression transparency (2026-10-10 source-only)

Unfiltered existing repository suite at the pinned P4 commit ran **5,031 PASS / 5 FAIL**, plus **7 warnings and 41 subtests**. This is **NOT full PASS** and was not waived. Four failures were QA-environment dependencies rather than P4 source behavior: three subprocess sweep tests launched Python without the private `--target` pandas wheel on `sys.path`, and one historical provider requires optional `pyarrow` not installed in that test interpreter. The fifth is the previously documented **S7 strict frozen source-manifest replay mismatch** (`outcome_payload_equal=True`) which is an independent P8 hard blocker, not to be rebaselined or skipped. Full suite follow-up under a correctly provisioned isolated environment belongs to P4-S03/P8 release; P4 did not change frozen S7, FAST, Sonar, READY or PAPER producer. **275 targeted UI/Workspace tests PASS**, but this does not override any mandatory gate.

**Final isolated QA resolution (14:42 WIB):** four previous external-interpreter dependency failures were NOT product defects. Recreated a **private temporary QA venv** with pandas, pyarrow and its interpreter import paths, ran four affected test groups **34/34 PASS** and then the entire unfiltered repository suite: **5,035 PASS / 1 FAIL / 7 warnings / 41 subtests passed (77.20 seconds)**. The **only remaining FAIL is original strict S7 frozen source-manifest parity**, independently tracked under P8; it is **not waived/rebased**. No mutation of runtime/producer or original frozen fixtures, no GitHub Actions. New P4 source only has no new regression failure demonstrated relative to the previously known P3 1 S7 failure.

### 2026-10-10 — P4-S03 independent nine-symbol acceptance and source-truth correction

**Final P0–P8 implementation order is preserved.** This work remains in existing P4 Candidate Workspace Draft PR #1063; **LUMIAUSDT** is now an explicit required ninth fixture in addition to MAGIC, KAIA, BAT, ZK, RLC, PIXEL, C98 and ALT. P6/S8 root-owned runtime and P8 frozen S7 are independent, unwaived release blockers. This checkpoint is **read-only-source Git work, not production deployment, trading advice, BUY promotion, generation rearming, BE execution, LIVE or PAPER mutation**.

**Independent VPS field acceptance at 2026-10-10 14:47–14:53 WIB:** exactly nine Spot-USDT symbols, current reconciliation + standalone GET existing Workspace HTTP 200 and six pre-existing FAST/Sonar/UO/Generation/Plan event journals. Count per symbol is **historical events** (not unique detections/trades/entries): MAGIC 2,105 (current), KAIA 916 (current), BAT 1,413 (current), ZK 1,226 (current), **RLC 2,318 (NOT current)**, PIXEL 816 (current), C98 1,163 (current), **ALT 309 (NOT current)**, **LUMIA 523 (current)**. This is a point-in-time source snapshot, never a hardcoded classifier. RLC and ALT must remain searchable as history-only while outside the candidate list. LUMIA is preserved under its exact native symbol `LUMIAUSDT`. Nine-symbol source receipt: `/mnt/spot/ext/tmp/spot-live-ui-p4-s03-20261010/p4_s03_nine_symbol_live_source_evidence.json`.

**Two verified P4-S02 read-model inconsistencies corrected in the same existing component:**

1. Previously `payload.bs.current_candidate` came from narrow detection/early-evidence membership. Exact live reconciliation showed **PIXEL and ZK current while `bs.current_candidate=false`**. Newly additively exposed `bs.current_reconciliation_member` derives exclusively from the already-loaded `candidate_reconciliation.rows`; if the source is missing/malformed its value is null/**UNKNOWN**. Do not change old narrower `bs.current_candidate` or ANY READY/plan evaluation. UI status now explicitly says `CURRENT RECONCILIATION (SNAPSHOT)` vs `HISTORICAL / NOT CURRENT BS` vs `CURRENT MEMBERSHIP UNVERIFIED`, with the source evaluated-at timestamp in WIB when known. **Current reconciliation membership is NOT current executable entry**.
2. Per-source filtered history previously derived availability/coverage from **all** sources; now only the chosen source affects its status/coverage. A source with no symbol events produces `EVIDENCE_UNAVAILABLE` rather than falsely saying available. Original offset limit 2,000 incorrectly prevented access to the tail of a legal 18,000 event maximum projection (six sources × 3,000); bounded offset now supports **0..18,000**, max 60/page, while retaining the original 32 MiB/source tail and 3,000/source cap. Historical price and cross-source ID gaps are never silently backfilled.

**Third presentation correction:** Sonar `decision_id` (or a FAST `episode_id`) was displayed but did not explicitly mark the missing **cross-source join**. Each timeline event now presents `UNLINKED ACROSS SOURCES` where `exact_cross_source_link=false`, even if a valid source-specific decision ID is present. This prevents falsely treating a historical `DIRECT_ENTRY` shadow, a decision ID, or a historical READY hash as proof of current BS/BE/PAPER authority. No generation/opportunity IDs invented. `Analisis Ulang` always fetches the present Workspace; no past price or old READY carried forward. Asset cache version advanced to the P4-S03 source SHA via existing six test expectations (no tests skipped).

**QA evidence:** Four new deterministic tests appended to the existing P4 module: LUMIA observational `DIRECT_ENTRY` without authority, source-filter missing-event `EVIDENCE_UNAVAILABLE`, PIXEL/ZK/LUMIA reconciliation membership against false narrow candidate flag, and retrieval beyond offset 2,000. Core history unit suite **14/14 PASS**. A source-backed static Playwright virtual-origin QA captures current Web data + true journal events for **nine symbols at four viewport widths (36 combinations)**. The only calculated field in its Workspace fixture is exact reconciliation membership derived from an existing read-only `live-root` snapshot, not a trading decision; screenshot, snapshot SHA256 and no-GET-write evidence retained on VPS. No production Web assets replaced in this session.

**Final independent test receipts (source-only):** Nine source-backed cases validated 9/9, including LUMIA **523** events current and RLC **2,318** history-only as-of the independent reconciliation snapshot. Two originally hidden current memberships (PIXEL, ZK) now project correctly. Deterministic P4 new test module **14/14 PASS**. Full unfiltered repository suite using previously provisioned isolated QA interpreter: **5,039 PASS / 1 FAIL / 0 ERROR**, 7 warnings and 41 passed subtests; sole FAIL is unchanged strict frozen S7 causal replay exact source manifest (NO rebaseline/skip/xfail). No release waiver. Chromium GET-only source snapshots **36/36** 9 coin × 4 widths PASS (1440/1200/768/390); RLC/ALT not current, LUMIA/PIXEL/ZK current, source Sonar decision filter UNLINKED, pagination 40→80, `Analisis Ulang` refetch opens current details, viewport overflow 0, JS errors 0, broken GET 0, non-GET 0. Original S02 browser only checked RLC/MAGIC; this expands independent acceptance to all nine. Screenshots four Lumias per width and SHA256/source captures preserved only on VPS (`/mnt/spot/ext/tmp/spot-live-ui-p4-s03-20261010/p4_s03_acceptance_attestation.json`). **NOT exact-SHA deployed-Web acceptance.**

**P4-S03 state:** Independent source/UX acceptance only. All P8 Web deployment prerequisites, approved review, frozen S7 owner-approved independent holdout and exact-SHA runtime parity still remain required. Source-only PR #1063 must remain Draft. Historical original MAGIC `$0.05370` and `$0.07180` prices remain `HISTORICAL_PRICE_UNAVAILABLE` without matching time-anchored source; never synthesize them.

---

## 2026-10-10 — P8-WEB-R01 owner-approved limited release gate (not deployed)

The operator approved **splitting P8 Web-only Manual Discovery acceptance from S7 trading automation acceptance**, while retaining all frozen S7 tests and requirements for BS/PAPER and any S7-sensitive executable. This is an **approved scope classification, not a bypass of a failed test, and not permission to deploy this P4 Draft PR**. The controlling amendment is in `docs/canonical/CHANGE_CONTROL.md` on the same P4 branch. No new engine, scheduler, scanner, source of READY or database.

**Package A: Web-only GET/manual review.** Deployable scope, subject to positive file/transitive-dependency proof, is reviewed `spot_v4_web` Web presentation and GET-only candidate journal projection only; no BS, FAST/Sonar producer, S7-sensitive plan/READY, PAPER, Telegram, BE or LIVE order source/runtime modification. Historical sonar without exact Generation is UNLINKED; detection price without time-bounded evidence is UNAVAILABLE; historical READY is not actionable. Current reconciliation membership is not READY. Clicking Analisis Ulang fetches current Workspace context and detail; it does **not** invoke automatic SOP v2.1 full analysis or place an order.

**Package B: trading/automation.** Original frozen S7 replay must remain available, successor/holdout/plan-hash compatibility unresolved; immutable root trust and natural Sonar→Generation→READY→PAPER also remain pending under #988. The P3/P4 full repository pytest result `5,039 PASS / 1 frozen S7 FAIL` stays visible (NOT FULL GREEN); do not change/skip/xfail/deselect the historical test. Web-only may proceed only when its actual executable/dynamic imports exclude all S7-sensitive changes, separate Web QA passes, and the reviewed scoped policy is accepted.

**Next limited P8 work:** R01 source-change impact/permission/policy documentation; R02 exact reviewed merged-stack/source-only Web staging, all nine symbols MAGIC/KAIA/BAT/ZK/RLC/PIXEL/C98/ALT/LUMIA, browser 4 viewports, GET-only regression+negative controls and runtime memory/permission/sandbox risk review; R03 only after operator approval of exact SHA, allowlist, rollback plan, controlled Web-only cutover with postdeploy origin parity and nine-symbol /history HTTP 200. Do not touch production in R01/R02. Web currently /candidate HTTP 200 but /history HTTP 404. Draft #1057→#1058→#1060→#1063 ancestry requires exact SHA re-attestation.

**Owner authorization recorded:** release separation YES, exact production rollout approval NOT YET GIVEN. No billable GitHub Actions; if a mandatory check cannot be legitimately fulfilled, remain blocked and report it.

---

## 2026-10-10 — P8-WEB-R02 — exact Web source staging and deployment-blocking interpreter trust

**R02 decision: PASS_SOURCE_SCOPED_FUNCTIONAL_QA / BLOCKED_WEB_RUNTIME_TRUST / NOT_DEPLOYED.** Same existing PR #1063, no BS/Sonar/READY/PAPER/Telegram/BE/LIVE change or extra GitHub Actions. R01 source-only canonical scope amendment and P4 source/QA remain unchanged. Operator's approval separated Web-only scope from S7 trading acceptance but did **not** override runtime trust or authorize a specific cutover.

- Exact stacked checkout after R01 documentation: `8e553e033dcb0517f5e972d06f08b60e27e37ccf` (documentation-only delta from P4-S03 `f213c45eaeb8d114e408275403c9b6431a923a1d`). Staging `git diff` confirmed **zero differences in Web sources and P4 test** against P4-S03. Against current main `1b589bf4...`, exactly **8 modified Web files**, **0** BS/Sonar/READY/PAPER/BE scripts or screener engine files, plus docs/tests. The deployed root presentation tree has exactly 46 Web source files as staging, of which 38 are byte-identical and the same eight need update; no missing/extra Web source code files.
- Isolated private Python QA environment, no production service startup: **14/14 P4 history tests PASS**; actual retained VPS journal GET through in-process ASGI no app lifespan **9/9 HTTP 200** across MAGIC/KAIA/BAT/ZK/RLC/PIXEL/C98/ALT/LUMIA; negative source filter HTTP 400; Candidate Workspace HTTP 200; no non-GET request or producer mutation. Historical price and unlinked provenance stay fail-closed. Actual timeline remains dynamic, not nine static counts. P4-S03 already recorded 36/36 browser viewports; their underlying Web blobs are byte-identical, **but browser tests were NOT rerun during R02**.
- Bounded historical GET server-side cost in this 9-symbol staging: about 1.0–1.9 sec/symbol. This is a user-triggered history lookup and not root `live-root` polling; still require postrelease resource/traffic monitoring. Full repository on original P4-S03 remained 5,039 PASS / 1 frozen S7 FAIL; no skip/waiver, **not full green**, and trading release remains blocked.
- Separate root Web service is `fresh-rotation-web.service`, process root at loopback port 8877, current working directory under root-owned `/home/coin_screener_v4_0_0_rc1_1/presentation/current` pointing to release `b6d970054fa7012ebe23d7b2bb9a1a2232fb5277`. Service has `ProtectSystem=strict`, `ProtectHome=read-only`, `NoNewPrivileges=yes`, scoped write paths. **CRITICAL existing trust blocker:** Web Python virtualenv `/home/market-intelligence-research/fresh-rotation-ui-venv` contains `pyvenv.cfg` and `lib/python3.14/site-packages` owned by nonroot UID994 and writable (674 / 775); the Web process executes as root. The interpreter file is root-owned but does NOT make the mutable imported dependencies trusted. **NO-GO for root Web deployment** until an isolated root-protected and attested Web Python/dependency runtime is prepared and reviewed, or a verified least-privileged service execution path is approved. Do not chmod/chown the running shared venv in place and do not reuse the S8 blocked cutover.
- Staged immutable-from-Git Web tar **1,607,680 bytes**, sha256 `c768ef3f8caff60a8add3e04e63647da612b6ee9806d308573d9fe187be415bc`, pinned to pre-R02-doc commit `8e553e...` (same Web source bytes as P4-S03); only Web code, not producer. SHA per each of eight changed Web source files and old release hashes stored in **VPS-only** `/mnt/spot/ext/tmp/spot-p8-web-r02-20261010/r02_web_release_candidate_receipt.json` plus ASGI nine-symbol receipt, governance/doc-sync logs. After any documentation-only commit moves PR HEAD, create/check a manifest pinning the latest approved Git SHA before deployment; never infer from tar name alone.
- **No-Web-down deployment plan:** root-managed new immutable presentation release directory, trusted interpreter/dependencies, byte/hash verification, one-at-a-time service cutover with monitored HTTP/API/UI health and immediate atomic `current` symlink rollback to `b6d970054fa7012ebe23d7b2bb9a1a2232fb5277` if any mismatch, and no BS/PAPER/BE changes. R03 requires **separate explicit owner approval for exact SHA, the trust remediation approach and rollback command**. GitHub branch rules API currently replies 403 requesting a paid tier on this private repo; do not buy a tier, claim checks passed or silently bypass a required control. Local R01 governance/documentation-sync PASS, not hosted Actions PASS.

**R02 FINAL: FUNCTIONAL_WEB_SOURCE_PASS; WEB_ROOT_PYTHON_SITE_PACKAGES_TRUST_BLOCKED; R03_NOT_STARTED.**

