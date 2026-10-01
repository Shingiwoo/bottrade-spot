# SPOT V4 — LIVE UI ONE-SCREEN COMPARISON BOARD V3

Date: 2026-10-01
Status: **FUI-2A..FUI-8 COMPLETE / PRODUCTION CUTOVER PASS / FINAL LIVE UI V3 ACTIVE**
Repository: `Shingiwoo/bottrade-spot`

Source baseline:

```text
GIT_MAIN_BASE = 5a8907318a2727ef17b099c8f922559d763fded4
CURRENT_RUNTIME_PRESENTATION = a8bd30547b60aa578d748b1ee6e1d6a563f93504
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
BS_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
```

This document is the operator-approved simplification contract after reviewing the deployed/recent source UI and the previous FUI plan.

The key correction is:

> The Live root must allow the operator to compare **Top Gainers, Top Losers, Rotation Candidates, and one unified Trade Decision Board in one desktop screen**.

The previous design exposed too many independent decision/research tables. V3 keeps the intelligence but collapses the operator-facing surface.

---

# 1. Core design principle

```text
DATA SYSTEM MAY REMAIN COMPLEX
LIVE UI MUST REMAIN SIMPLE
```

The Live page is not a research dashboard.

It is a manual trading decision surface:

```text
LOOK AT MARKET
→ COMPARE OPPORTUNITIES
→ SELECT COIN
→ UNDERSTAND CURRENT CONDITION
→ DECIDE MANUAL ACTION
```

The operator should not need to understand the internal BS producer topology, P3/P4/P5/P6/P7/P8, research lifecycle, Sonar event ledger, or analytical pipeline ownership in order to trade manually.

---

# 2. Final Live root — desktop target

The desktop root is divided into:

```text
COMPACT HEADER

MARKET MOVERS
├─ Top Gainers
└─ Top Losers

COMPARISON ROW
├─ Trade Decision Board
└─ Rotation Candidates

BELOW THE COMPARISON VIEW
├─ Open PAPER Positions
└─ Candidate Detail
```

Primary requirement:

> On a normal desktop viewport, the operator must be able to compare Market Movers + Trade Decision Board + Rotation Candidates without scrolling through research/diagnostic tables first.

Recommended visual composition:

```text
┌────────────────────────────────────────────────────────────────────┐
│ HEADER                                                             │
│ BTC | USDT.D | Market Freshness | BS Freshness | Open PAPER Count  │
└────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────┐
│ MARKET MOVERS                                                      │
│                                                                    │
│ ┌─────────────────────────────┐ ┌────────────────────────────────┐ │
│ │ TOP GAINERS                 │ │ TOP LOSERS                     │ │
│ │ compact 8–10 rows           │ │ compact 8–10 rows              │ │
│ └─────────────────────────────┘ └────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────┬─────────────────────────────────┐
│ TRADE DECISION BOARD             │ ROTATION CANDIDATES             │
│                                  │                                 │
│ [ALL FAST MEDIUM HOLD ROTATION]  │ current BS/Fresh Rotation pool  │
│ [ALL ENTRY NEAR WATCH WAIT]      │ compact top 8–10                │
│                                  │                                 │
│ top 8 operator priorities        │ source candidate universe       │
└──────────────────────────────────┴─────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────┐
│ OPEN PAPER POSITIONS                                               │
└────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────┐
│ CANDIDATE DETAIL                                                   │
└────────────────────────────────────────────────────────────────────┘
```

---

# 3. One-screen density contract

The one-screen comparison requirement is more important than maximizing the number of visible columns.

For desktop:

```text
Header                      = compact
Market Movers               = fixed compact height
Trade Decision Board        = fixed compact height
Rotation Candidates         = fixed compact height
panel overflow              = internal scroll if needed
page vertical expansion     = avoided for comparison panels
```

Recommended default visible rows:

```text
Top Gainers          8–10
Top Losers           8–10
Trade Decision Board 8
Rotation Candidates  8–10
```

The comparison panels may use internal vertical scroll for additional rows.

Do not grow the root page to show every candidate simultaneously.

---

# 4. Compact header

The old large KPI grid is not part of the final operator surface.

Default header:

```text
BTC        current + 1H
USDT.D     current + 1H
MARKET     LIVE / WARNING / STALE + age
BS         FRESH / STALE + age
OPEN       count
```

Navigation remains unchanged.

No large cards for Universe, Prefilter, D1/4H Qualified, Flow Pool, Observation count, or research metrics on the Live root.

Those metrics remain available elsewhere if required.

---

# 5. Market Movers

Market Movers remains the first comparison layer.

Its purpose is:

```text
WHAT IS MOVING IN THE EXCHANGE RIGHT NOW?
```

It is not an entry signal.

## 5.1 Layout

Keep Top Gainers and Top Losers side-by-side on desktop.

## 5.2 Final primary columns

```text
Coin | 1H | 4H | 24H | BS State
```

Optional compact liquidity/freshness indicator may be shown only if it does not materially widen the table.

Remove from the primary mover table:

```text
raw Δ rank
internal mover state
diagnostic-only fields
large evidence blocks
```

## 5.3 BS State

Examples:

```text
ENTRY NOW
NEAR ENTRY
WATCH
WAIT_RETEST
WAIT_PULLBACK
EXTENDED
INVALID
NOT CURRENT CANDIDATE
```

A Binance mover that is not present in current BS opportunity data must remain visible as:

```text
NOT CURRENT CANDIDATE
```

Do not convert market movement into READY authority.

## 5.4 Click behavior

Any mover row selects the same Candidate Detail surface.

If no current BS candidate exists, Candidate Detail must show market condition plus:

```text
CURRENT BS CANDIDATE = NO
CURRENT SIGNAL = NONE
```

and must not synthesize a plan.

---

# 6. Trade Decision Board — new unified menu

This is the new operator-facing table replacing four separate root tables:

```text
FAST · NEXT 15–60 MIN
MEDIUM · NEXT 2–8 HOURS
HOLD / FRESH TODAY · 8–24H
ROTATION / REPLACEMENT REVIEW
```

The old four tables must not remain visible independently on the Live root after this board is implemented.

The board answers:

> Which current opportunities deserve operator attention first, for what operating mode, and what must happen next?

---

# 7. Trade Decision Board source contract

The board is a **presentation/read-model**, not a new trading authority.

Allowed source classes:

```text
rotation_candidates               PRE-SIGNAL
+
current ready_pending_positions   current valid plan rows
+
current OPEN positions            CONTEXT ONLY for rotation comparison
+
existing read-only Sonar / market / horizon evidence
```

ENTRY authority is constrained:

```text
ENTRY NOW
= only current real plan geometry / canonical presentation evidence

Sonar score
horizon score
rotation score
market mover rank
= NEVER sufficient to create ENTRY NOW
```

Forbidden ENTRY source:

```text
active_signals
```

because the backward-compatible observation cohort may include economically closed rows.

OPEN positions are not duplicated as fresh entry candidates. They are used only as rotation/opportunity-cost context.

---

# 8. Trade Decision Board operator filters

## 8.1 Mode filter

One compact tab row:

```text
[ ALL ] [ FAST ] [ MEDIUM ] [ HOLD ] [ ROTATION ]
```

Definitions:

```text
FAST
= current opportunity relevant to near-term ignition/reacceleration
  approximately 15–60m decision view

MEDIUM
= current opportunity building over approximately 2–8h

HOLD
= healthy same-day / 8–24h opportunity

ROTATION
= new candidate evaluated against current OPEN capital slot
```

These are decision-support views.

They do not replace canonical Lane semantics.

## 8.2 Actionability filter

Second compact filter row:

```text
[ ALL ] [ ENTRY ] [ NEAR ] [ WATCH ] [ WAIT ]
```

AVOID/INVALID may remain visible under ALL using warning styling instead of occupying a separate default filter, unless user evidence later shows a dedicated AVOID filter is useful.

---

# 9. Trade Decision Board final columns

For the half-width desktop panel, use compact two-line cells.

Recommended final schema:

```text
# |
Coin / Mode |
Status / Expected Start |
Potential |
Why |
Next
```

Example:

```text
1
SAGA / FAST
NEAR ENTRY / 15–30m
+4–8%
RS↑ FLOW✓ SONAR↑
break + retest

2
TOWNS / MEDIUM
WATCH / 2–4h
HIGH ROOM
RS↑ STRUCT✓
fresh retest

3
ENA / FAST
WAIT / 30–60m
MEDIUM ROOM
SONAR↑ FLOW△
flow confirm
```

This compact form is preferred over ten separate narrow columns.

---

# 10. Trade Decision Board semantics

## 10.1 Mode

Human-facing mode:

```text
FAST
MEDIUM
HOLD
ROTATION
```

A candidate may satisfy more than one view. The board stores all relevant view tags, but renders one primary mode under the selected filter.

## 10.2 Status

Allowed compact status vocabulary:

```text
ENTRY NOW
NEAR ENTRY
WATCH
WAIT
EXTENDED
INVALID
```

Secondary internal state may appear as tooltip/detail, for example:

```text
WAIT
WAIT_RETEST
```

but the root table should not become a raw gate-code dump.

## 10.3 Expected Start

Allowed labels:

```text
ACTIVE NOW
<15m
15–30m
30–60m
1–2h
2–4h
4–8h
8–24h
BUILDING
UNKNOWN
```

Do not fabricate clock precision.

Expected Start is a presentation estimate from current causal evidence, not a guarantee.

## 10.4 Potential

For PRE-READY rows without current valid target geometry:

```text
LIMITED ROOM
MEDIUM ROOM
HIGH ROOM
BUILDING
```

For a row with current valid plan geometry, numeric current-plan potential may be shown.

Never derive a fake target directly from:

```text
room_to_30d_high_pct
historical MFE
future outcome
```

## 10.5 Why

This is a compact evidence explanation.

Allowed examples:

```text
RS↑ FLOW✓ SONAR↑
RS↑ STRUCT✓
FLOW✓ RECLAIM✓
SONAR↑ ROOM✓
```

Do not expose every raw feature.

## 10.6 Next

This answers:

> What must happen before I can act?

Examples:

```text
break + retest
fresh 5M reclaim
15M hold
flow confirm
fresh pullback
avoid chase
wait current plan
```

---

# 11. Ranking contract — no opaque magic score

The board must not introduce an unexplained global score that silently becomes a new decision authority.

Use deterministic ordered priority buckets.

Default ALL ordering:

```text
1. current real-plan actionable rows
2. near-entry rows
3. watch/building rows
4. wait rows
5. extended/invalid rows
```

Within the same bucket:

```text
freshness
→ expected-start proximity
→ anti-chase validity
→ immediate flow
→ relative strength
→ current structure quality
→ Sonar current/peak support
→ room/potential
→ liquidity/executability
→ existing presentation/source rank
→ symbol tie-break
```

This ordering is presentation-only.

It must not mutate canonical BS gate outcomes.

Under FAST/MEDIUM/HOLD filters, horizon relevance moves ahead of expected-start proximity while keeping the same safety ordering.

Under ROTATION filter:

```text
new candidate strength
vs
current OPEN position health / expected continuation
```

is presented as opportunity-cost review only.

No auto SELL/BUY.

---

# 12. Rotation Candidates — preserve source candidate view

Rotation Candidates remains a separate panel because its job differs from Trade Decision Board.

```text
Rotation Candidates
= broader current BS/Fresh Rotation candidate universe

Trade Decision Board
= smaller interpreted/prioritized operator subset
```

Do not merge the two data identities.

---

# 13. Rotation Candidates compact desktop schema

For the half-width comparison panel, simplify the current wide table.

Recommended root columns:

```text
# |
Coin |
Score |
Stage / Status |
Flow |
Freshness |
Move / Room
```

Optional:

```text
Detail
```

may be represented by row-click instead of a dedicated button.

Data moved out of the root table:

```text
24H / 7D / D1 EMA50
full RSI metrics
full volume acceleration details
all structure columns
all blocker stages
generation IDs
raw gate codes
research tags
```

Those are still available in Candidate Detail.

---

# 14. Relationship among the three comparison layers

The root comparison model is:

```text
MARKET MOVERS
= what is moving now?

ROTATION CANDIDATES
= what BS/Fresh Rotation is currently tracking?

TRADE DECISION BOARD
= from current evidence, what deserves operator attention first?
```

This distinction must remain visible in headings/subtitles.

No panel should pretend to be another.

---

# 15. Open PAPER Positions

Open PAPER remains below the main comparison area.

It is not removed.

Default compact columns:

```text
Coin
Lane
Status
Entry
Now
Duration
TP Hit
Next TP
MFE
MAE
```

If there are no open positions, use a one-line empty state.

Do not allow an empty PAPER panel to consume large vertical space.

Clicking a position selects Candidate Detail.

---

# 16. Candidate Detail

Candidate Detail stays below the comparison board.

Default semantic order:

```text
01 CURRENT CONDITION
02 SONAR / EARLY DETECTION
03 CURRENT ACTIONABILITY
04 NEXT CONDITION
05 SIGNAL / TRADE PLAN      only when current real plan exists
06 RISK / TARGET / ROOM      only when current geometry exists
```

PRE-READY / WAIT / INVALID candidates stop after section 04 unless additional real data is available.

No empty fake Entry/SL/TP cards.

---

# 17. Candidate Detail desktop layout

```text
┌──────────────────────────────┬──────────────────────────────┐
│ 01 CURRENT CONDITION         │ 02 SONAR / EARLY DETECTION   │
└──────────────────────────────┴──────────────────────────────┘

┌──────────────────────────────┬──────────────────────────────┐
│ 03 ACTIONABILITY             │ 04 NEXT CONDITION            │
└──────────────────────────────┴──────────────────────────────┘

only if current plan exists:

┌──────────────────────────────┬──────────────────────────────┐
│ 05 SIGNAL / TRADE PLAN       │ 06 RISK / TARGET / ROOM      │
└──────────────────────────────┴──────────────────────────────┘
```

Short data stays visible.

Only genuinely long detail uses expansion actions:

```text
Show Detection Evidence
Show Full Structure
Show Extended Targets
```

---

# 18. Universal row click

All of these must select the same Candidate Detail:

```text
Top Gainers
Top Losers
Trade Decision Board
Rotation Candidates
Open PAPER Positions
```

Non-action cells should select the row.

Dedicated controls remain exceptions.

Selection identity must protect against stale asynchronous responses:

```text
symbol
+ current opportunity identity
+ current generation identity where available
+ request sequence/version
```

A late response from a previously selected coin must never overwrite the current selection.

---

# 19. Copy Detail

Candidate Detail header:

```text
Candidate Detail — SYMBOL

[Copy Detail] [Clear]
```

Copy output is human-readable structured text, never raw JSON.

It should include only data that actually exists.

Example:

```text
BOTTRADE SPOT — CANDIDATE DETAIL

Symbol: SAGAUSDT
Observed At: ...
Market Freshness: ...
BS Freshness: ...

CURRENT CONDITION
...

SONAR / EARLY DETECTION
...

CURRENT ACTIONABILITY
...

NEXT CONDITION
...

SIGNAL / TRADE PLAN
... only if current plan exists ...

RISK / TARGET / ROOM
... only if valid geometry exists ...
```

Clear removes selected coin only.

It must not reset:
- mover window;
- Trade Decision Board mode;
- actionability filter;
- Rotation sort/filter.

---

# 20. Lazy-loading contract

Initial Live load must contain only compact board data.

```text
INITIAL ROOT
Market Movers compact
Trade Decision Board compact
Rotation Candidates compact
Open PAPER compact
Candidate Detail empty
```

Click coin:

```text
load compact candidate detail
```

Only explicit deep actions load:

```text
Sonar evidence
full multi-TF structure
extended targets
```

Do not:
- download raw research JSONL;
- ship all candidate detail for all symbols;
- rerun BS analysis on Candidate Detail open;
- create browser-side Binance connections.

---

# 21. Market freshness

The deployed UI-5 architecture already provides a backend Binance rolling-window stream and cache.

V3 does not change this ownership.

The Market Movers panel must continue to expose current freshness.

Suggested states:

```text
LIVE
WARNING
STALE
```

Stale market data must never silently appear live.

---

# 22. SOP V2.1 alignment

The one-screen board preserves the SOP principles relevant to manual trading:

```text
NEXT_MOVER != POTENTIAL_MOVER
Immediate Flow has higher near-term relevance than reservoir flow
active ignition can outrank latent fuel
anti-chase always applies
continuous discovery continues while positions are open
rotation is opportunity-cost review, never automatic execution
development is production-first and should answer observed trading bottlenecks
```

Therefore:

```text
Sonar
Horizon projections
Rotation review
Market context
RS
Flow
Structure
Room
```

remain intelligence inputs, but they do not each receive a separate root dashboard.

---

# 23. Responsive behavior

## Desktop >= 1200px

```text
Market Movers:
Gainers | Losers

Comparison row:
Trade Decision Board | Rotation Candidates
```

Both comparison panels use compact fixed-height tables with internal scroll.

## Tablet

Market Movers may remain two columns if readable.

Trade Decision Board and Rotation Candidates may stack.

## Mobile

Semantic order:

```text
Header
Top Gainers
Top Losers
Trade Decision Board
Rotation Candidates
Open PAPER
Candidate Detail
```

Filters become horizontal scroll chips.

Do not maintain different data semantics between desktop and mobile.

---

# 24. FUI implementation revision

The existing FUI-1 source simplification remains useful.

Do not revert its removal of standalone root Sonar/Horizon/Rotation Review tables.

The next stages are revised as follows.

## FUI-2A — One-screen comparison layout

- keep compact header;
- keep Market Movers first;
- make Market Movers fixed compact height;
- create desktop comparison row:
  - Trade Decision Board left;
  - Rotation Candidates right;
- internal panel scroll;
- Open PAPER + Candidate Detail remain below.

## FUI-2B — Trade Decision Board read model

- merge the four old operator views into one board;
- mode tags: ALL/FAST/MEDIUM/HOLD/ROTATION;
- actionability tabs: ALL/ENTRY/NEAR/WATCH/WAIT;
- source contract from section 7;
- hard gate ENTRY NOW from real current plan only;
- deterministic priority buckets;
- no opaque magic score.

## FUI-2C — Compact Rotation Candidates

- preserve PRE-SIGNAL source identity;
- reduce root columns;
- keep raw details in Candidate Detail;
- preserve current candidate sort/provenance internally.

## FUI-3 — Universal click

- Gainers;
- Losers;
- Trade Decision Board;
- Rotation Candidates;
- Open PAPER;
- all route to one Candidate Detail;
- stale-selection protection.

## FUI-4 — Candidate Detail compact

- sections 01–04 default;
- conditional 05–06;
- no empty plan geometry.

## FUI-5 — Deep lazy detail

- Show Detection Evidence;
- Show Full Structure;
- Show Extended Targets;
- per-symbol lazy fetch only.

## FUI-6 — Copy Detail + Clear

- human-readable copy;
- preserve root filters;
- no JSON default.

## FUI-7 — Performance/mobile acceptance

Measure:
- initial root bytes;
- request count;
- render/interaction latency;
- mover age;
- board refresh age;
- per-symbol detail latency;
- rapid switching behavior;
- desktop overflow;
- mobile usability.

## FUI-8 — Exact-SHA cutover + docs

Git-first only:

```text
merged exact SHA
→ detached validation
→ immutable presentation release
→ presentation-only restart
→ HTTP/feature/performance acceptance
→ rollback receipt
→ Git closeout docs
```

---

# 25. Performance acceptance

Final root must not regress into a data dump.

Target:

```text
full signal_history on root        = NO
full market mover rank index       = NO
raw research event history         = NO
browser Binance connection         = 0
deep detail initial fetch          = NO
compact decision root payload      < 500 KB uncompressed target
```

If a feature cannot fit the lightweight root contract, move it behind Candidate Detail or a dedicated page.

---

# 26. Functional acceptance

The UI is accepted only if this workflow is possible:

```text
OPEN LIVE
↓
see Top Gainers + Top Losers
↓
simultaneously compare:
Trade Decision Board
vs
Rotation Candidates
↓
identify 1–3 coins worth inspection
↓
click a coin
↓
within seconds understand:
- what the coin is doing now
- whether Sonar saw it early
- whether it is actionable
- what is missing
- current signal if one exists
- risk/target if real geometry exists
↓
manual trader decides
```

No research dashboard should block this path.

---

# 27. Visual acceptance

On desktop, before Open PAPER / Candidate Detail, the operator should see only:

```text
compact header
Market Movers
Trade Decision Board
Rotation Candidates
```

Standalone root tables that must remain absent:

```text
Sonar Current Pulse
Sonar Recent Strong
FAST horizon table
MEDIUM horizon table
HOLD horizon table
Rotation Review large table
Observation duplicate card
large research/debug KPI grid
```

Their data remains available as evidence, dedicated-page content, or Candidate Detail input.

---

# 28. Safety invariants

```text
decision_authority     = unchanged
Canonical READY owner  = unchanged
PAPER owner            = unchanged
Sonar thresholds       = unchanged
Sonar capacity         = unchanged
Fresh Rotation owner   = unchanged
Telegram behavior      = unchanged
BE behavior            = unchanged
LIVE order authority   = unchanged
```

No presentation requirement may be solved by weakening a trading gate.

---

# 29. Next engineering session

Start from the latest merged main, not from the runtime release or a stale mutable checkout.

Required startup:

```text
1. read this V3 document;
2. read SPOT_V4_FINAL_LIVE_UI_SIMPLIFICATION_PLAN_20261001.md;
3. read active strategy workflow handoff;
4. confirm latest main SHA;
5. inspect production presentation/current;
6. verify FUI-1 source state;
7. measure current source preview dimensions/payload;
8. implement FUI-2A only within one <=20 minute session;
9. stop and report DONE / NOT DONE / regression status.
```

Do not combine all V3 phases into one session.

---

# FUI-2A implementation checkpoint — 2026-10-01

Implementation base:

```text
BASE_SHA = fdfb034c35430bc7b1deabb2ed996219bfb8e45d
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
```

Desktop root source now follows the V3 comparison composition:

```text
Market Movers
↓
Comparison Row
├─ Trade Decision Board
└─ Rotation Candidates
↓
Open PAPER Positions
↓
Candidate Detail
```

Trade Decision Board is deliberately a **fail-closed shell** in FUI-2A. Its mode/action controls are visible but disabled and its body says FUI-2B is not active. No synthetic ENTRY/NEAR/WATCH/WAIT row is generated before the FUI-2B read-model contract is implemented.

Rotation Candidates remains a separate source identity and is compacted to:

```text
# | Coin | Score | Stage / Status | Flow | Freshness | Move / Room
```

Only the first 10 source candidates are rendered by default; additional density is handled by the fixed-height comparison panel/internal scroll contract. Row-click Candidate Detail remains intact.

One-screen density source rules:

```text
Market Mover table viewport max-height = 220px
Trade Decision / Rotation comparison = 2 equal desktop columns
Comparison panel height = 348px
Comparison table body = internal overflow
<1100px = stacked comparison panels
```

Isolated loopback acceptance:

```text
root HTML = 10,525 bytes
Market Movers = PRESENT
Trade Decision Board = PRESENT
Rotation Candidates = PRESENT
Open PAPER Positions = PRESENT
Candidate Detail = PRESENT
comparison row = PRESENT
Trade Decision Board synthetic rows = ABSENT / fail-closed
canonical UI model = SPOT_V4_CANONICAL_PRESENTATION_V1
UI status = FRESH
decision_authority = NONE
rotation candidates observed = 10
ready_pending_positions observed = 0
open_positions observed = 0
```

Validation:

```text
focused FUI-1/FUI-2A + UI-1..UI-7 + Sonar/BTC-resilience = 74/74 PASS
node --check app.js = PASS
python compile = PASS
git diff --check = PASS
isolated HTTP acceptance = PASS
```

Official Binance Spot WebSocket documentation was re-checked in this session: all-market rolling windows remain `!ticker_{windowSize}@arr` with 1h/4h/1d and 1000ms updates; only changed tickers appear. FUI-2A adds no Binance connection/request.

Production remains unchanged on immutable release:

```text
a8bd30547b60aa578d748b1ee6e1d6a563f93504
```

Next session:

```text
FUI-2B — Trade Decision Board read-model
```

Hard gates remain: `ENTRY NOW` requires current real plan geometry; `active_signals` is forbidden as ENTRY authority; OPEN positions are rotation context only; Sonar/horizon/mover ranking never creates READY.

---

# FUI-2B implementation checkpoint — 2026-10-01

Implementation base:

```text
BASE_SHA = 667699b508f7d5d20036ed32b4fb882fa62bbbfb
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
```

Trade Decision Board read-model is now active in source with filters:

```text
Mode   = ALL | FAST | MEDIUM | HOLD | ROTATION
Action = ALL | ENTRY | NEAR | WATCH | WAIT
```

`EXTENDED` and `INVALID` remain visible under ALL with warning styling and do not receive a default AVOID tab, matching the V3 contract.

Source contract:

```text
rotation_candidates               = PRE-SIGNAL opportunity source
ready_pending_positions           = current READY rows only
open_positions                    = ROTATION context only
active_signals                    = NEVER ENTRY authority
```

`ready_pending_positions` is accepted only when:

```text
position_state = READY
valid entry_reference
valid invalid_below
>=1 finite current target
symbol is not already economic OPEN
```

Only such a row can map to:

```text
ENTRY NOW
```

and Candidate Detail explicitly reports `YES · CURRENT PLAN`, manual decision only, no UI auto-execution.

PRE-SIGNAL mapping is presentation-only:

```text
WAIT_RETEST / WAIT_REQUALIFICATION + supportive current evidence = NEAR ENTRY
supportive immediate-flow / RS / structure / Sonar evidence      = WATCH
insufficient current evidence                                    = WAIT
anti-chase / narrow room                                         = EXTENDED
invalid blocker                                                  = INVALID
```

Expected Start uses only bounded labels from current causal evidence:

```text
ACTIVE NOW | 15–30m | 30–60m | 2–4h | 4–8h | 8–24h | BUILDING | UNKNOWN
```

PRE-SIGNAL Potential remains a room class only:

```text
LIMITED ROOM | MEDIUM ROOM | HIGH ROOM | BUILDING
```

Numeric potential for READY rows is derived only from the current canonical target ladder. `room_to_30d_high_pct` is never converted into an active target path.

`Why` is compact and uses current evidence:

```text
FLOW✓ / FLOW△ / FLOW×
RS↑ / RS↓
SONAR↑ or STRUCT✓/△
```

Immediate-flow proxy uses current 1H taker ratio + 1H volume acceleration; this preserves SOP v2.1 priority that Immediate Flow has greater NEXT_MOVER relevance than Reservoir Flow.

Ranking does not use a new global score. It is an explicit lexicographic presentation order:

```text
1. actionability bucket
2. horizon relevance under FAST/MEDIUM/HOLD filters
3. freshness
4. expected-start proximity
5. anti-chase validity
6. immediate flow
7. RS
8. structure
9. Sonar
10. room
11. liquidity/executability
12. existing source rank
13. symbol tie-break
```

No `horizonProjectionScore` or `rotationCandidateRankScore` is used by the Trade Decision Board ordering.

ROTATION mode adds OPEN positions as context rows only. Current OPEN health is shown first, while new candidates remain non-executing comparison rows. The weakest current OPEN context is attached to candidate `Next` text as `compare vs SYMBOL · HEALTH_STATE`; no automatic sell/buy exists.

Current live snapshot during acceptance:

```text
rotation_candidates = 10
ready_pending_positions = 0
open_positions = 0
active_signals observation cohort = 23
decision_authority = NONE
```

Because natural READY/OPEN rows were absent, deterministic synthetic acceptance verified:

```text
valid READY + valid geometry       -> ENTRY NOW
READY without valid geometry       -> excluded
READY symbol already OPEN          -> excluded from fresh-entry set
PRE-SIGNAL retest + evidence       -> NEAR ENTRY
weak PRE-SIGNAL                    -> WAIT
anti-chase PRE-SIGNAL              -> EXTENDED
OPEN position                      -> absent from ALL
OPEN position under ROTATION       -> OPEN_CONTEXT
ENTRY filter                       -> only valid READY row
```

READY selection also fails closed on refresh: if the row disappears from current `ready_pending_positions`, the selected READY plan is cleared instead of keeping a stale ENTRY NOW snapshot.

Current Sonar refresh rerenders the Trade Decision Board so Sonar evidence cannot stay frozen at initial page-load timing.

Validation:

```text
focused FUI-1/FUI-2A/FUI-2B + UI-1..UI-7 + Sonar/BTC-resilience = 84/84 PASS
node --check app.js = PASS
python compile = PASS
git diff --check = PASS
isolated HTTP/source acceptance = PASS
```

Official Binance Spot docs were re-checked in this session. All Market Rolling Window Statistics remains `!ticker_{windowSize}@arr`, windows 1h/4h/1d, update speed 1000ms, changed tickers only. FUI-2B adds no Binance connection/request.

Production remains unchanged:

```text
presentation/current = a8bd30547b60aa578d748b1ee6e1d6a563f93504
```

Next session:

```text
FUI-2C — Compact Rotation Candidates contract / source-view hardening
```

---

# FUI-2C implementation checkpoint — 2026-10-01

Implementation base:

```text
BASE_SHA = 4b21fa80499500c20cea3227c0bd64b9b3b51fa4
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
```

Rotation Candidates is now source-contract hardened as a PRE-SIGNAL source panel distinct from Trade Decision Board.

Accepted source scopes:

```text
UNIFIED_OPPORTUNITY
  canonical_identity_available = true
  reserve_discovery = false
  opportunity_id = present

FRESH_ROTATION_RESERVE
  canonical_identity_available = false
  reserve_discovery = true
  opportunity_id = absent
```

Any row violating those paired invariants is excluded from the root Rotation Candidates panel. If all received rows violate the contract, the panel fails closed with `Rotation source contract tidak valid; panel fail-closed.`

The panel now consumes only:

```text
payload.rotation_candidates
```

and no longer falls back to generic `payload.candidates` for source-view rendering or symbol lookup. This prevents another presentation alias from silently changing the panel identity.

Ordering contract:

```text
presentation_rank     = visible root order
source_rotation_rank  = original Fresh Rotation source rank / provenance
```

FUI-2C never re-sorts Rotation Candidates. It renders the incoming valid canonical presentation order and checks monotonic `presentation_rank`. Source-rank gaps are valid because READY/signaled opportunities may have been excluded before the presentation rank was compacted.

Each rendered row now retains provenance in DOM metadata and tooltip:

```text
presentation rank
source rotation rank
presentation scope
opportunity_id
canonical identity availability
UNIFIED vs RESERVE scope
```

Stage / Status remains compact but adds a short visual provenance line:

```text
UNIFIED · SRC#n
RESERVE · SRC#n
```

Raw blocker chains, generation IDs, structure detail, full provenance and research fields remain outside the root table and stay available through Candidate Detail / source data.

Selection source is now explicit:

```text
ROTATION_SOURCE = Rotation Candidates · Source Pool
```

and current-candidate lookup plus selected-candidate refresh both use the same validated `rotationSourceRows()` contract. If a selected candidate disappears or becomes source-invalid on refresh, the selection is cleared rather than preserved from a stale/generic alias.

Panel status now reports:

```text
visible / valid source count
UNIFIED count
RESERVE count
source order preserved / warning
PRE-SIGNAL scope
invalid-source exclusion count when present
```

The source cohort is intentionally dynamic. An earlier audit observed 6 UNIFIED + 4 RESERVE. Later isolated source acceptance observed 10 UNIFIED + 0 RESERVE after normal upstream refresh. FUI-2C does not hard-code either mix; it validates each current row independently.

Isolated source acceptance:

```text
root HTML bytes = 10,803
rotation rows = 10
valid source-contract rows = 10
observed scope at acceptance = 10 UNIFIED_OPPORTUNITY
presentation ranks = 1..10
source ranks = 1..10
decision_authority = NONE
```

Focused validation:

```text
FUI-1/FUI-2A/FUI-2B/FUI-2C + UI-1..UI-7 + Sonar/BTC-resilience = 94/94 PASS
node --check app.js = PASS
python compile = PASS
git diff --check = PASS
synthetic Unified/Reserve/invalid source-contract fixture = PASS
isolated HTTP/source acceptance = PASS
```

SOP v2.1 alignment is preserved: continuous discovery remains active; Rotation Candidates remains a broader tracked source universe; opportunity-cost/rotation reasoning does not make this panel READY or execution authority.

Official Binance Spot WebSocket documentation was re-checked in this session. All Market Rolling Window Statistics remains `!ticker_{windowSize}@arr`, windows 1h/4h/1d, 1000ms update speed, changed tickers only. FUI-2C adds no Binance connection/request and does not change UI-5 ownership.

Production remains unchanged:

```text
presentation/current = a8bd30547b60aa578d748b1ee6e1d6a563f93504
```

Next session:

```text
FUI-3 — Universal click / stale-selection protection
```

---

# FUI-3 implementation checkpoint — 2026-10-01

Implementation base:

```text
BASE_SHA = f88b8f690c75a0b642b603a3befb05b09e739b22
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
```

Universal click is now hardened across the five operator surfaces:

```text
Top Gainers
Top Losers
Trade Decision Board
Rotation Candidates
Open PAPER Positions
→ one Candidate Detail
```

Dedicated action controls remain exceptions and stop row propagation: mover copy, PAPER pin, PAPER copy.

Selection identity is no longer symbol-only. Each selection records:

```text
source
symbol
opportunity_id when available
generation_id when available
signal_id when available
plan_hash when available
Market Mover window context when applicable
selectionVersion
```

Refresh reconciliation is centralized in `reconcileSelectedCurrentRow()`. Current external rows and current Rotation source rows must still match the stored identity. If the symbol remains the same but opportunity/generation/signal/plan identity changes, the old selection is invalidated rather than silently rebound.

External Candidate Detail no longer falls back to the old snapshot row when the current source row disappears. Missing/mismatched current source means selection is cleared fail-closed.

Async Sonar protection now requires all three:

```text
request sequence match
selectionVersion match
selected symbol match
```

and external rows must still match current selection identity before a late Sonar response may rerender Candidate Detail.

Deep Detail is protected by the same selectionVersion plus current identity. Cached deep detail is reused only when:

```text
symbol matches current selection
source_evaluated_at matches current canonical source
current opportunity/generation/signal/plan identity matches where available
```

A late response from a previous selection, or from an older same-symbol opportunity/generation, cannot overwrite the current detail surface.

Market Mover selections also carry selected window context. Changing 1H/4H/24H invalidates an external mover selection instead of presenting a stale row from the prior window.

Deterministic identity acceptance verified:

```text
same symbol + same opportunity/generation = MATCH
same symbol + new opportunity             = REJECT
same symbol + new generation              = REJECT
same mover symbol + changed window        = REJECT
```

Isolated source acceptance:

```text
root HTML bytes = 10,803
app asset = 10a33
canonical UI model = SPOT_V4_CANONICAL_PRESENTATION_V1
UI status = FRESH
decision_authority = NONE
rotation candidates = 10
ready_pending_positions = 0
open_positions = 3
Top Gainers/Losers + Decision Board + Rotation + Open PAPER + Candidate Detail = PRESENT
```

Focused validation:

```text
FUI-1/FUI-2A/FUI-2B/FUI-2C/FUI-3 + UI-1..UI-7 + Sonar/BTC-resilience = 104/104 PASS
node --check app.js = PASS
python compile = PASS
git diff --check = PASS
synthetic same-symbol stale identity fixture = PASS
isolated HTTP/source acceptance = PASS
```

Production remains unchanged:

```text
presentation/current = a8bd30547b60aa578d748b1ee6e1d6a563f93504
```

Next session:

```text
FUI-4 — Candidate Detail compact 01–04 + conditional 05–06
```

---

# FUI-4 implementation checkpoint — 2026-10-01

Implementation base:

```text
BASE_SHA = 1758e54c526c7b4dfe91dcb90528abd5686924e5
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
```

Candidate Detail is now compact by default.

Default visible semantic layout:

```text
01 CURRENT CONDITION
02 SONAR / EARLY DETECTION
03 CURRENT ACTIONABILITY
04 NEXT CONDITION
```

Section 01 is reduced to operator fields only:

```text
Price
Selected From
Stage
Structure
RS vs BTC
Flow
Anti-Chase
Horizon
Expected Start
Expected Move
```

`Expected Move` for PRE-SIGNAL candidates is observational room class from existing `horizonPotential`; it is not converted into an active target path.

Section 02 is reduced to bounded Sonar context:

```text
Detection
First Detected
Peak
Peak Detected
Current
Pulse
```

Section 03 is reduced to:

```text
Entry Now
Status
Main Reason
```

Section 04 remains the short human-readable list of conditions that must happen next.

Plan visibility now has two distinct contracts:

```text
05 SIGNAL / TRADE PLAN
  requires current real plan identity
  position_state must be READY or OPEN
  at least one current identity field: signal_id / plan_hash / generation_id / opportunity_id

06 RISK / TARGET / ROOM
  requires the same current real plan
  AND valid entry_reference
  AND valid invalid_below
  AND at least one finite target price
```

Section 05 renders only fields that actually exist. Missing READY fill, strategy, profile, TP2, etc. are omitted rather than rendered as fake `—` rows.

Section 06 remains geometry-derived only. Structural risk and TP1 edge are calculated only from real current plan geometry. Observational room/liquidity appear only when current candidate evidence actually provides them.

Current plan lookup for Candidate Detail now checks:

```text
economic OPEN first
then current valid ready_pending_positions
```

so clicking another Live surface for a symbol that currently has a real READY plan can still expose sections 05–06 without inventing a new plan.

PRE-READY / WAIT / INVALID remains fail-closed. A deterministic fixture containing WAIT plus entry/invalidation/target-like fields produced:

```text
05 SIGNAL / TRADE PLAN = ABSENT
06 RISK / TARGET / ROOM = ABSENT
```

Natural lifecycle observation changed during the session:

```text
early audit: INITUSDT = READY
final isolated acceptance: INITUSDT = OPEN
final OPEN cohort: NOMUSDT / KSMUSDT / INITUSDT
```

This was normal upstream state progression; no status was hard-coded by FUI-4.

Final natural acceptance:

```text
root HTML bytes = 10,874
asset versions = app.js 10a34 / app.css 10a32
UI status = FRESH
decision_authority = NONE
READY rows at final acceptance = 0
OPEN rows at final acceptance = 3
all three OPEN rows = current real plan PASS
all three OPEN rows = valid geometry PASS
```

Focused validation:

```text
FUI-1..FUI-4 + UI-1..UI-7 + Sonar/BTC-resilience + upstream Live Monitor V2/External Intelligence compatibility = 117/117 PASS
node --check app.js = PASS
python compile = PASS
git diff --check = PASS
synthetic WAIT fake-geometry fail-closed fixture = PASS
isolated HTTP/source acceptance = PASS
```

SOP v2.1 alignment preserved: historical room/magnitude is not activation confirmation or an active target path; anti-chase remains explicit; real target geometry comes only from the current plan.

Latest official Binance Spot WebSocket docs were re-checked. All Market Rolling Window Statistics remains `!ticker_{windowSize}@arr`, windows 1h/4h/1d, 1000ms update speed, changed tickers only. FUI-4 adds no Binance connection/request.

Production remains unchanged:

```text
presentation/current = a8bd30547b60aa578d748b1ee6e1d6a563f93504
```

Next session:

```text
FUI-5 — Deep lazy detail V3 alignment
```

---

# FUI-5 implementation checkpoint — 2026-10-01

Implementation base:

```text
BASE_SHA = a791e9acac43c41a2afc64c865d113879ec891f2
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
```

Deep detail now follows the V3 explicit-action contract:

```text
Show Detection Evidence
Show Full Structure
Show Extended Targets
```

The previous generic `Load Deep Detail` and `Expand All` controls are removed from the active root UI. Cache/version identity remains internal response metadata for stale-response protection; it is no longer rendered as a fourth operator-facing deep section.

Lazy-fetch contract:

```text
initial root                 = zero candidate-detail request
candidate row selection      = zero candidate-detail request
first explicit deep action   = one bounded /api/v2/candidate-detail/{symbol} request
other deep actions same coin = reuse current identity-bound cache
```

Only one requested deep section is rendered at a time. A cached payload remembers the last explicit section for the current valid selection.

Deep backend hardening:

```text
candidate evidence source = rotation_candidates only
current plan priority     = OPEN first, then current READY
real plan states          = OPEN | READY
real plan identity        = signal_id / plan_hash / generation_id / opportunity_id
extended target geometry  = valid entry + valid invalidation + >=1 finite target
TP cap                    = 10
```

Opportunity/generation identity now falls back to the current real plan when the symbol is no longer present in Rotation Candidates. This allows OPEN/READY Candidate Detail to pass FUI-3 identity protection without weakening stale-selection guards.

Extended Targets behavior:

```text
OPEN + real identity + valid geometry   -> ACTIVE TARGET PATH available
READY + real identity + valid geometry  -> ACTIVE TARGET PATH available
PRE-SIGNAL / WAIT / invalid geometry    -> NO_CURRENT_PLAN_GEOMETRY
```

When targets are unavailable, entry/invalidation/targets are returned as null/empty and the UI states:

```text
MAGNITUDE ROOM bukan ACTIVE TARGET PATH
```

so observational room cannot be promoted into a target ladder.

Deterministic fixture validation:

```text
READY with 12 valid targets -> available=true, TP1..TP10 returned, truncated=true
WAIT with entry/SL/TP-like fields -> available=false, no entry/invalidation/targets exposed
OPEN without Rotation candidate -> available=true and plan opportunity/generation identity preserved
```

Natural isolated acceptance:

```text
root HTML = 11,007 bytes
asset = app.js 10a35
UI status = FRESH
decision_authority = NONE
rotation_candidates = 10
ready_pending_positions = 0
open_positions = 2

NOMUSDT OPEN deep:
payload = 2,693 bytes
first request = 187.04 ms
extended_targets = available
plan_state = OPEN
targets = 5
plan opportunity/generation/hash = PRESENT

RADUSDT PRE-SIGNAL deep:
payload = 3,074 bytes
warm request = 2.68 ms
extended_targets = unavailable
reason = NO_CURRENT_PLAN_GEOMETRY
entry / invalidation / targets = null / null / []
```

Validation:

```text
FUI-1..FUI-5 + UI-1..UI-7 + Sonar/BTC-resilience + Live Monitor V2/External Intelligence compatibility = 127/127 PASS
node --check app.js = PASS
python compile = PASS
git diff --check = PASS
isolated HTTP/source acceptance = PASS
```

SOP v2.1 alignment remains explicit: MAGNITUDE_ROOM is observational capacity; ACTIVE_TARGET_PATH exists only when a current READY/OPEN plan with valid geometry exists.

Official Binance Spot WebSocket documentation was re-checked in this session. All Market Rolling Window Statistics remains `!ticker_{windowSize}@arr`, windows 1h/4h/1d, 1000ms update speed, changed tickers only. FUI-5 adds no Binance connection/request and does not change UI-5 stream ownership.

Production remains unchanged:

```text
presentation/current = a8bd30547b60aa578d748b1ee6e1d6a563f93504
```

Next session:

```text
FUI-6 — Copy Detail + Clear V3 alignment
```

---

# FUI-6 implementation checkpoint — 2026-10-01

Implementation base:

```text
BASE_SHA = 1d24e1f386923484086bb7d0e8f2d9f6e1795a4d
RUNTIME_CHANGE_BY_FUI6 = NO
SERVICE_RESTART_BY_FUI6 = NO
```

Copy Detail now follows the V3 human-readable contract.

Header:

```text
BOTTRADE SPOT — CANDIDATE DETAIL
```

Copy output is built from current validated selection only. External selections must still exist in their current source and still match FUI-3 selection identity; stored stale row snapshots are never used as a copy fallback.

Missing-value contract:

```text
null / undefined / empty / — / -
→ omitted
```

No JSON is copied and no `Loaded: NO` / cache identity diagnostic is emitted.

Default copy sections:

```text
01 CURRENT CONDITION
02 SONAR / EARLY DETECTION
03 CURRENT ACTIONABILITY
04 NEXT CONDITION
```

Section 05 and 06 remain independently gated:

```text
05 SIGNAL / TRADE PLAN
  requires current real READY/OPEN plan
  missing Fill/Strategy/Profile/etc. are omitted

06 RISK / TARGET / ROOM
  additionally requires valid positive entry/invalidation/target geometry
  MFE/MAE appears only when both values are actually present and numeric
```

Target-price validation is also hardened client-side: a target price must be finite and `> 0`; null/zero target placeholders cannot satisfy plan geometry.

If a deep section has been explicitly loaded, Copy Detail includes only that currently selected deep section:

```text
DEEP DETAIL — DETECTION EVIDENCE
or
DEEP DETAIL — FULL STRUCTURE
or
DEEP DETAIL — EXTENDED TARGETS
```

It does not dump the entire cached deep payload and does not expose Cache / Version Identity.

Clear contract is now minimal:

```text
invalidate selected coin / async selection version
rerender visible selection-dependent root rows
render Candidate Detail empty
```

`Clear` does not write or reset:

```text
moverWindow
decisionMode
decisionAction
```

and no longer triggers hidden Horizon / Rotation Review rerenders. Deterministic test started from:

```text
moverWindow   = 4h
decisionMode  = ROTATION
decisionAction= NEAR
```

After Clear all three values remained unchanged while `selected = null`.

Stale-copy protection:

```text
candidateHumanReadableDetailText(stale selection) = empty
Copy button refuses the empty result and rerenders current selection state
```

Isolated HTTP/source acceptance:

```text
root HTTP = 200
root HTML = 11,007 bytes
asset = app.js 10a36
/live-v2 HTTP = 200
Copy Detail control = present
Clear control = present
three FUI-5 deep actions = present
decision_authority = NONE
```

Focused validation:

```text
FUI-1..FUI-6 + UI-1..UI-7 + Sonar/BTC-resilience + current External Intelligence compatibility = 136/136 PASS
node --check app.js = PASS
python compile = PASS
git diff --check = PASS
synthetic stale-copy context rejection = PASS
synthetic missing-value filter = PASS
synthetic Clear state-preservation = PASS
isolated HTTP/source acceptance = PASS
```

Production provenance changed independently during this source-only session. FUI-6 did not cause this cutover:

```text
production/current = 4388badf404322f3072fd3e8878c0c29f17acc40
deployment model = SPOT_V4_LIVE_MONITOR_V2
deployment receipt = PASS_LIVE_MONITOR_V2_EXACT_SHA_CUTOVER
collector runtime SHA = a791e9acac43c41a2afc64c865d113879ec891f2
fresh-rotation-web restart = YES
Unified BS restart = NO
Signal Dev restart = NO
BE timers enabled = 0
```

Current production root assets remain `app.js 10a29 / app.css 10a28`; FUI-2B through FUI-6 remain source-only and are not yet part of production presentation.

SOP v2.1 alignment is preserved: unavailable data is omitted rather than inferred; magnitude room remains distinct from active target path; current READY/OPEN plan geometry remains the only source of real trade-plan targets.

Official Binance Spot WebSocket documentation was re-checked. All Market Rolling Window Statistics remains `!ticker_{windowSize}@arr`, windows 1h/4h/1d, update speed 1000ms, changed tickers only. FUI-6 adds no Binance connection/request.

Next session:

```text
FUI-7 — Performance / mobile acceptance
```

---

# FUI-7 performance / mobile acceptance checkpoint — 2026-10-01

Implementation base:

```text
BASE_SHA = d8b0a4d9e4f2af91a04077e74089f4b38f18ab9d
RUNTIME_CHANGE_BY_FUI7 = NO
SERVICE_RESTART_BY_FUI7 = NO
```

## Compact root bootstrap

The Live root no longer fetches the full `/api/latest` snapshot. A presentation-only endpoint was added:

```text
GET /api/v3/live-root
model = SPOT_V4_LIVE_ROOT_COMPACT_V1
decision_authority = NONE
execution_effect = NONE
target = <500,000 uncompressed bytes
```

`/api/latest` remains unchanged for dedicated/research consumers.

Compact root includes only:

```text
metadata
ui
market_reference
market_pressure
unified_counts
canonical_ready_count
rotation_candidates top 10
ready_pending_positions
open_positions
compact market_movers
```

It explicitly excludes:

```text
signal_history
active_signals
observation_monitoring
market_movers.rank_index
full mover leader/resilience memory
```

Market Movers bootstrap rows are capped to Top-10 gainers/losers per 1H/4H/24H window and retain only root-render fields. The backend live stream remains the steady-state mover source after bootstrap.

Measured isolated loopback:

```text
full /api/latest bytes             ≈ 4,508,279
full /api/latest p50               ≈ 1,213.56 ms (pre-fix sample)

/api/v3/live-root bytes            = 153,004
/api/v3/live-root p50              = 11.89 ms
root HTML                           = 11,030 bytes

initial API request count           = 4
initial API bytes                   = 265,020
initial static uncompressed bytes   = 200,090
observed first-load uncompressed    = 465,110
initial candidate deep requests     = 0
```

Initial API requests are:

```text
1 compact root
1 Sonar current
1 Sonar recent strong
1 backend Market Movers live read
```

No browser-side Binance WebSocket is introduced.

## Freshness / detail latency

Observed board source age during final isolated sample:

```text
22.75 seconds
```

Per-symbol Candidate Detail p50 for five current symbols:

```text
1.37–2.06 ms
payload size ≈ 2.6–3.1 KB
```

Market Mover steady-state:

```text
production warm stream:
  connected = true
  stale = false
  max_event_age_ms = 113
  backend_connections = 1
  browser_binance_connections = 0

isolated source process:
  bootstrap at T+2s = not connected / stale
  T+4s = connected / non-stale / event age 530ms
```

The initial isolated startup is therefore treated as a normal bootstrap state, not silently as LIVE.

## Rapid switching

Existing FUI-3 stale-selection guards remain enforced:

```text
deep request AbortController
deep request sequence
selectionVersion
selected symbol
opportunity/generation/signal/plan identity
Sonar request sequence + selectionVersion
```

Late responses from a prior selection cannot overwrite the current Candidate Detail.

## Desktop / mobile layout contract

Desktop source contract:

```text
comparison columns use minmax(0,1fr)
comparison panels use min-width:0
Trade Decision / Rotation wide tables scroll inside comparison-table-wrap
<1100px comparison panels stack vertically
```

Mobile source contract:

```text
viewport meta present
<900px Market Movers stack to one column
<620px comparison panels become bounded vertical panels
<620px decision filters use horizontal scroll
<760px Candidate Detail becomes one column
<620px Candidate Detail header becomes vertical
<620px Candidate Detail actions become horizontal-scroll strip
Open PAPER and other wide tables remain inside overflow:auto wrappers
```

No Chromium/Chrome/Firefox binary is installed on the VPS. Per existing project constraint, no browser package was installed. Therefore this checkpoint is **responsive source-contract acceptance**, not a pixel/screenshot claim.

## Visual density

Root continues to exclude standalone legacy tables:

```text
Sonar Current Pulse
Sonar Recent Strong
FAST / MEDIUM / HOLD horizon tables
Rotation Review large table
Observation duplicate table
```

Required root surfaces remain:

```text
Market Movers
Trade Decision Board
Rotation Candidates
Open PAPER Positions
Candidate Detail
```

## Regression

```text
FUI-1..FUI-7 + UI-1..UI-7 + Sonar/BTC-resilience + Live Monitor V2/External Intelligence compatibility = 144/144 PASS
node --check app.js = PASS
python compile = PASS
git diff --check = PASS
compact-root synthetic heavy-payload test = PASS
rapid-switching guard test = PASS
desktop internal-overflow contract = PASS
mobile responsive source contract = PASS
isolated HTTP/performance acceptance = PASS
steady-state mover freshness = PASS
```

Production remains the independently deployed Live Monitor V2 release:

```text
presentation/current = 4388badf404322f3072fd3e8878c0c29f17acc40
production root asset = app.js 10a29
```

FUI-2B through FUI-7 remain source-only and are not yet in production presentation.

Official Binance Spot WebSocket documentation was re-checked: All Market Rolling Window Statistics remains `!ticker_{windowSize}@arr`, windows `1h / 4h / 1d`, 1000ms update speed, and changed tickers only. FUI-7 changes only the presentation bootstrap read-model; Binance stream ownership is unchanged.

Next session:

```text
FUI-8 — exact-SHA cutover + final documentation closeout
```

---

# FUI-8 pre-cutover checkpoint — 2026-10-01

Base main:

```text
BASE_SHA = e07102f00678686fdfc295f4b7dcb41d4b1b85dc
PRODUCTION_BEFORE = 4388badf404322f3072fd3e8878c0c29f17acc40
RUNTIME_CHANGE_THIS_CHECKPOINT = NO
SERVICE_RESTART_THIS_CHECKPOINT = NO
```

Prepared root-only exact-SHA cutover script:

```text
deploy/final_live_ui_v3_fui8/cutover.sh
```

Cutover contract:

```text
root privilege required
exact 40-char Git SHA required
script blob must match target Git SHA
stage only from git archive <SHA> spot_v4_web
SHA256 parity every presentation file
immutable presentation/releases/<SHA>
atomic presentation/current symlink cutover
restart only fresh-rotation-web.service
automatic rollback to previous presentation on post-cutover failure
receipt + root rollback script
```

Safety boundaries verified before source preparation:

```text
spot-v4-unified-bs-v1.timer = active
spot-v4-canonical-signal-dev-paper-v1.timer = active
fresh-rotation-web.service = active
BE timers enabled = 0
```

Final V3 acceptance encoded in the cutover script:

```text
root assets = app.js 10a37 / app.css 10a33
Market Movers + Trade Decision Board + Rotation Candidates
Open PAPER + Candidate Detail
three explicit deep actions
/api/v3/live-root < 500 KB
no signal_history / active_signals / observation_monitoring on compact root
no market_movers.rank_index on compact root
Candidate Detail max_sections = 3
deep_actions = detection / structure / targets
Live Monitor V2 and External Intelligence remain available
backend Binance connections = 1
browser Binance connections = 0
steady-state mover age < 5000ms
decision_authority = NONE
execution_effect = NONE
```

Old UI-R2 assertions are deliberately not reused. The new script does not look for `Load Deep Detail`, `Expand All`, or `max_sections=4`.

The release permission step uses explicit directory/file modes:

```text
directories = 0755
files       = 0644
```

to avoid the prior recursive chmod parsing failure seen in the earlier UI-8 deployment attempt.

Source/pre-cutover validation:

```text
FUI-1..FUI-8 focused compatibility regression = 150/150 PASS
bash -n cutover.sh = PASS
node --check app.js = PASS
python compile = PASS
git diff --check = PASS
non-root cutover guard = rc 77 PASS
isolated HTTP/source acceptance = PASS
```

Latest isolated source observation:

```text
root HTML = 11,030 bytes
compact root = 170,368 bytes
compact root p50 = 13.76ms
Market Movers live p50 = 8.73ms
Candidate Detail REZUSDT p50 = 2.51ms
mover event age = 560ms
rotation candidates = 10
READY pending = 0
OPEN positions = 2
```

Official Binance Spot WebSocket documentation re-check: All Market Rolling Window Statistics remains `!ticker_{windowSize}@arr`; supported windows are 1h/4h/1d; update speed is 1000ms; only changed tickers are present. No browser-side Binance connection is introduced by FUI-8.

Production is still unchanged at this checkpoint. Final deployment SHA will be the merged exact commit containing this cutover script. After merge, detached exact-SHA validation is mandatory before presenting the root command.

---

# FUI-8 production closeout — 2026-10-01

- Final deployment SHA: `39cef3323544bdf27e0e3023af4b9a620c19ebfc`.
- Previous release: `4388badf404322f3072fd3e8878c0c29f17acc40`.
- Receipt status: `PASS_FINAL_LIVE_UI_V3_FUI8_EXACT_SHA_CUTOVER`.
- Stage and release parity: 21/21 PASS.
- Final root assets: app.js 10a37 / app.css 10a33.
- Compact root: ~173.3 KB; decision authority NONE; execution effect NONE.
- Candidate Detail deep contract: max_sections=3; detection / structure / targets.
- Warm mover age 93 ms; backend Binance connections 1; browser Binance connections 0.
- BS/READY/PAPER/Telegram/BE/LIVE-order/scheduler/gate ownership unchanged.
- Production remains pinned to deployed SHA even after docs-only closeout commits.
