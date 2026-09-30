# Spot V4 Live UI Trading Decision Support Plan — 2026-09-30

Status: **LIVE UI REVISION 2 DEPLOYED / UI-0..UI-8 COMPLETE / EXACT-SHA CUTOVER PASS**

Repository: `Shingiwoo/bottrade-spot`

Planning base:

```text
MAIN_BASE_SHA = 8959446bf0c88f6fe1a05c4212f3d4c4ec544920
DATE          = 2026-09-30
CHANGE_TYPE   = DOCUMENTATION / IMPLEMENTATION PLAN ONLY
RUNTIME_CHANGE= NO
BS_CHANGE     = NO
READY_CHANGE  = NO
PAPER_CHANGE  = NO
TELEGRAM_CHANGE = NO
BE_CHANGE     = NO
LIVE_ORDER_CHANGE = NO
```

This document is the implementation handoff for the next engineering chat. It records the agreed Live UI behavior in detail so implementation does not need to reconstruct intent from chat history.

**Revision 2 — 2026-09-30:** the operator clarified that the current hybrid production goal is not merely to display READY/WAIT states. The Live UI must help a human trader answer **which coin is most likely to start moving within a stated horizon**, while keeping `RADAR != READY`, keeping canonical BS gates unchanged, and treating expected start time, expected move, capture horizon, and capital velocity as separate concepts. Where Revision 2 conflicts with an earlier section, Revision 2 wins.

---

## 1. Product objective

The root **Live UI** is an operator decision-support surface for manual live trading.

Its primary job is not to expose every internal telemetry stream. Its job is to reduce the time needed to answer:

```text
What is the coin doing now?
Did Sonar detect it early?
Is it actionable now?
If not, what exactly is still missing?
If a valid signal/plan exists, what is the plan?
If valid geometry exists, what are the risk, room and targets?
```

The Live UI must therefore transform all available relevant BS evidence into a compact, current and explainable trading view.

Principle:

```text
ALL RELEVANT DATA
        ↓
server-side read model / ranking / filtering
        ↓
compact actionable summary
        ↓
deeper detail only when the operator asks for it
```

Do **not** turn the Live UI into a raw research-data dump.

---

## 2. BS / BE boundary remains unchanged

```text
BS
determines WHAT is worth trading
and produces the complete immutable trading plan

BE
determines HOW that immutable BS plan is executed on the exchange
```

This UI plan is a presentation/read-model project.

It must not create an alternate trading authority, alternate READY owner, alternate PAPER owner, alternate Signal owner, or any BE/LIVE-order path.

---

## 3. Verified current baseline before this plan

The following current repository/runtime work is the relevant baseline and must be read before implementation:

- PR #455 — Rotation Candidates explicitly PRE-SIGNAL.
- PR #470 — Top Gainers copy controls.
- PR #472 — UI health semantics separated from expected admission filtering.
- PR #473 / #476 — Sonar Forward Repair R1-R6 deployed and runtime-verified.
- PR #520 / #522 — Web Project Progress Status V1 production-active.
- PR #521 / #523 — SOP Analysis Data Packet V2.2 Sonar handoff production-active.
- `docs/plans/SPOT_V4_ACTIVE_STRATEGY_WORKFLOW_HANDOFF.md`.
- `docs/plans/SPOT_V4_MICRO_SONAR_FORWARD_REPAIR_HANDOFF_20260928.md`.
- `docs/releases/SPOT_V4_SONAR_FORWARD_REPAIR_R1_R6_RUNTIME_CLOSEOUT_20260928.md`.
- `docs/releases/SPOT_V4_WEB_PROJECT_PROGRESS_STATUS_V1.md`.

Canonical presentation runtime is deployed from immutable exact-SHA releases. Do not use the mutable `/home/bottrade-spot-sync` worktree as a runtime source.

The separate final analytical/research UI redesign remains an end-stage project. This plan advances the **operational Live trading surface now**, because the operator needs current entry filtering during trading.

---

## 4. Page responsibility contract

The application should keep page responsibilities separate.

| Surface | Primary responsibility |
| --- | --- |
| Live | Find/filter coins worth attention or entry now |
| Observation | Observe lifecycle/state transitions and false negatives |
| Performance | Outcome, TP/SL, MFE/MAE, expectancy/performance evidence |
| Research / Evidence | Research cohorts, calibration, provenance, project status/control plane |

Research evidence may influence a server-side Live read model when explicitly approved for presentation, but the Live root must not display research internals by default.

---

## 5. Live overview target structure

The root Live UI should converge toward a **horizon-aware manual trading decision console**:

```text
LIVE
│
├── MARKET STATUS / FRESHNESS
├── OPEN PAPER POSITIONS
│
├── FAST · NEXT 15–60 MIN
│     └─ which current active opportunity is most likely to ignite first?
│
├── MEDIUM · NEXT 2–8 HOURS
│     └─ which setup is building the stronger multi-hour move?
│
├── HOLD / FRESH TODAY · 8–24H
│     └─ which healthy thesis has meaningful same-day room?
│
├── ROTATION / REPLACEMENT REVIEW
│     └─ is a new opportunity more capital-efficient than a stalled position?
│
├── TOP GAINERS / TOP LOSERS
├── SONAR · CURRENT PULSE
├── SONAR · RECENT STRONG DETECTIONS
├── AVOID / NOT NOW
│
└── click any coin / row / relevant column
        ↓
   CANDIDATE DETAIL
```

The top decision surfaces are therefore:

```text
SCALP NOW
HOLD / FRESH TODAY
NEXT REPLACEMENT
```

The exact card/table count may follow existing visual density, but the semantic separation above is the contract.

### 5.1 Prediction horizon is not capture horizon

The UI must not overload `FAST / MEDIUM / SWING` as a single target-size label.

Use three separate concepts:

```text
EXPECTED START
= when the current move is likely to begin / reaccelerate

EXPECTED MOVE
= realistic movement potential from current causal structure

CAPTURE HORIZON
= how long the thesis may remain valid / capital may remain deployed
```

Initial operational decision windows:

```text
FAST decision horizon
= 15m / 30m / 60m

MEDIUM decision horizon
= 2h / 4h / 8h

HOLD / SAME-DAY decision horizon
= 8h / 24h

SWING context
= 1–3d+ context, while canonical lane capture semantics remain governed
  by docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md
```

A FAST candidate may be predicted to ignite within 15–60 minutes while the resulting trade remains valid for multiple hours. Do not turn a prediction window into an automatic exit timer.

### 5.2 Horizon switch

Where practical, expose a compact horizon control:

```text
[15M] [30M] [60M] [2H] [4H] [8H] [24H]
```

Changing horizon may change ranking emphasis, but must not mutate canonical BS gates. Horizon ranking is a decision-support projection.

### 5.3 Remove redundant Live-root Observation Monitoring card

The standalone **Observation Monitoring** card/CTA on the Live root should be removed if the global/top navigation already exposes Observation.

This is a presentation cleanup only:

```text
REMOVE FROM LIVE ROOT:
Observation Monitoring card
"Buka Observation" duplicate CTA

KEEP:
Observation page
Observation navigation/button already available above
Observation backend/data
```

Do not remove Observation functionality; remove only the redundant Live-root block shown in the operator screenshot.

Candidate Detail remains on Live and is not removed.

---

## 6. Top Gainers / Top Losers — freshness requirement

### 6.1 User requirement

Top Gainers / Top Losers should not lag materially behind the public Binance market-mover view.

The Live UI must remain lightweight while market-mover data stays fast.

### 6.2 Current official Binance Spot reference verified on 2026-09-30

Current official Binance Spot WebSocket documentation provides all-market rolling-window ticker streams:

```text
!ticker_<window-size>@arr
window sizes include: 1h, 4h, 1d
update speed: 1000 ms
```

The current official Spot REST endpoint:

```text
GET /api/v3/ticker/24hr
```

is a heavier all-symbol request when no symbol is supplied and should not be used as a high-frequency polling loop.

Implementation direction:

```text
official Binance Spot WebSocket
        ↓
single backend market producer
        ↓
lightweight in-memory/persisted market cache
        ↓
Live UI Top Gainers / Top Losers
        +
BS read-model enrichment
```

Use REST only for bootstrap, recovery, controlled parity checks, or when specifically justified.

Do not create one Binance connection/request loop per browser client.

### 6.3 Market mover row

The compact row should contain only high-value fields, for example:

```text
Symbol
Current Price
24H / selected-window change
Quote Volume / liquidity summary
Market rank
BS current status
Market freshness
```

Example status enrichment:

```text
GTC   +34.0%   WAIT_RETEST
MOVR  +71.7%   WAIT_PULLBACK
ARK   +12.7%   INVALID
XYZ   +28.0%   —
```

`—` means market mover but no current BS opportunity/signal qualification.

That distinction is useful for false-negative discovery and must not be represented as READY.

### 6.4 Freshness presentation

Market freshness and BS freshness are different clocks and should be shown separately when useful.

Example:

```text
BINANCE MARKET  LIVE · 0.8s
BS ANALYSIS     FRESH · 18s
```

Proposed acceptance target, subject to runtime measurement:

```text
market age <= ~2s  = LIVE/NORMAL
>3s                = WARNING
>5s                = STALE
```

Do not silently show stale market data as live.

### 6.5 Exact parity requirement

Do not assume that a rolling `1d` WebSocket stream is byte-for-byte identical to every Binance website leaderboard calculation.

Before final cutover, perform a controlled parity audit:

- same crypto-only / USDT universe;
- same symbol trading-status filters;
- same ranking metric/window;
- compare Top-N ordering to Binance public reference;
- record event age and UI render age;
- document any unavoidable calculation-window difference.

---

## 7. Universal click-to-detail behavior

A coin should be inspectable from any relevant Live surface.

Examples:

- Rotation Candidates;
- Top Gainers;
- Top Losers;
- ENTRY NOW;
- NEAR ENTRY;
- Sonar Current Pulse;
- Recent Strong Detections;
- WAIT / REQUALIFICATION;
- EXTENDED / INVALID;
- signal/status columns.

Clicking the symbol, row, status cell, risk cell, Sonar cell, or other non-action control should select the same candidate.

Conceptual identity:

```text
selected_symbol
+ current opportunity identity
+ current generation/episode identity where applicable
```

The UI must prevent a late response from an old generation being rendered as if it belongs to the current generation.

Buttons/links with their own action are exceptions to the row-click rule.

---

## 8. Candidate Detail — core reading order

The agreed reading order is:

```text
01 CURRENT CONDITION
        ↓
02 SONAR / EARLY DETECTION
        ↓
03 CURRENT ACTIONABILITY
        ↓
04 NEXT CONDITION          only when not actionable
        ↓
05 SIGNAL / TRADE PLAN     only when a real current plan exists
        ↓
06 RISK / TARGET / ROOM    only when valid/frozen geometry exists
```

This order reflects the actual operator reasoning path.

### Why Sonar is early in the sequence

Sonar is explicitly an early-detection mechanism.

Therefore the operator should be able to see:

```text
Did the system see this before the move?
When?
How strong was the peak?
What is the Sonar state now?
```

before interpreting current entry actionability.

---

## 9. Candidate Detail — short data should stay visible

Do not collapse a section merely because it has a section name.

If the section is short, render it directly.

Example PRE-READY coin:

```text
CANDIDATE DETAIL — MOVRUSDT

01 CURRENT CONDITION
Price            1.661
Movement         EXTENDED
1H Structure     BULLISH
15M Structure    PULLBACK
RS vs BTC        PASS
Flow             FAIL
Anti-Chase       FAIL

02 SONAR / EARLY DETECTION
Detected         08:19 WIB
Peak State       IGNITION
Peak Score       71
Current State    DECAY
Current Score    13

03 CURRENT ACTIONABILITY
Entry Now        NO
Status           WAIT_PULLBACK
Reason           Extended move; no fresh 5M acceptance

04 NEXT CONDITION
• fresh pullback
• 5M acceptance/reclaim
• immediate flow confirmation
```

Stop there if no fresh actionable plan exists.

Do not force empty Entry/SL/TP/Risk fields onto a PRE-READY/WAIT/INVALID coin.

---

## 10. Signal and Risk/Target are conditional

### 10.1 No synthetic plan

```text
SIGNAL EXISTS
≠
ENTRY NOW

NO CURRENT VALID PLAN
→ do not fabricate Entry/SL/TP fields
```

Signal and geometry must reflect actual current ownership/state.

### 10.2 READY example

Only when current plan/geometry is valid:

```text
05 SIGNAL / TRADE PLAN
Status           READY
Lane             FAST
Strategy         MOMENTUM
Entry            0.0838–0.0843
Invalidation     0.0811
TP1              0.0877
TP2              0.0912
Plan Freshness   FRESH

06 RISK / TARGET / ROOM
Structural Risk  3.7%
TP1 Edge         +4.1%
Room             +8.3%
Liquidity        PASS
```

If TP1–TP10 makes the section long, show the immediate targets and expose `Show Extended Targets` for the remainder.

---

## 11. Candidate Detail — no Live lifecycle/research sections

The following sections are **not required on Live Candidate Detail**:

```text
LIFECYCLE / HISTORY
RESEARCH / PROVENANCE
```

Those belong to Observation / Research / Evidence surfaces.

Internal IDs and provenance may still be used by the backend for correctness, cache identity, dedupe and audit, but they should not occupy the Live trading surface unless needed for a specific operator error/debug state.

---

## 12. Progressive disclosure / lazy loading

Collapse must be a **data-loading boundary**, not merely hidden preloaded HTML.

Target loading model:

```text
LEVEL 0 — LIVE BOARD
compact overview only

LEVEL 1 — COIN CLICKED
compact Candidate Detail summary

LEVEL 2 — DEEP DETAIL REQUESTED
load only that section

LEVEL 3 — EXPENSIVE DETAIL
load only after explicit operator action
```

Examples of deep detail:

- full Sonar evidence list;
- full W1/D1/4H/1H/15M/5M structure;
- full EMA/support/resistance detail;
- extended TP ladder.

### Required behavior

- Do not send all symbol details on every overview refresh.
- Do not send raw research JSONL/logs to the browser.
- Do not rerun BS analysis merely because Candidate Detail was opened.
- Cache loaded section results while the source version/freshness identity is unchanged.
- If the user selects another coin before an old request finishes, cancel or ignore the superseded response.
- `Expand All` may exist but must use bounded concurrency instead of launching every expensive request simultaneously.

Principle:

```text
ALL DATA AVAILABLE
≠
ALL DATA LOADED AT ONCE
```

---

## 13. Candidate Detail deeper controls

Only longer blocks need progressive expansion.

Examples:

```text
02 SONAR / EARLY DETECTION
Detected     08:19
Peak         IGNITION 71
Current      DECAY 13

[Show Detection Evidence]
```

and:

```text
01 CURRENT CONDITION
4H           HL + BOS
1H           HL + BOS
15M          PULLBACK
5M           WAIT RECLAIM

[Show Full Structure]
```

Expanded data should render inside the same logical card so the two-column desktop layout remains stable.

---

## 14. Sonar presentation repair

### 14.1 Current problem

Current Top-8 style Sonar ranking is ephemeral/current-pulse oriented.

That is useful for:

```text
WHAT IS ACTIVE NOW?
```

but it can mislead the operator into interpreting absence as:

```text
SONAR NEVER DETECTED THIS COIN
```

Those are not equivalent.

### 14.2 Required Live separation

Use two distinct concepts:

```text
SONAR · CURRENT PULSE
        +
SONAR · RECENT STRONG DETECTIONS
```

#### Current Pulse

Current/recent active Sonar ranking.

Recommended label:

```text
SONAR · CURRENT PULSE TOP 8
```

not the ambiguous generic `Sonar Watch Top 8`.

#### Recent Strong Detections

Retain a bounded recent detection memory sufficient to show coins that were meaningfully detected earlier but have since left the current Top 8.

Compact row example:

```text
MOVR  Peak IGNITION 71  Detected 08:19  Now WAIT_PULLBACK / DECAY
ARK   Peak ARMED 61     Detected 08:20  Now INVALID / EXTENDED
GTC   Peak BUILDING 44  Detected 12:20  Now WAIT_RETEST
```

The UI should distinguish at least:

```text
SONAR MISSED
SONAR DETECTED · NO LONGER CURRENT TOP
SONAR DETECTED · CURRENT ENTRY GATE BLOCKED
```

Do not equate Sonar detection with automatic BUY/READY.

### 14.3 Candidate Sonar block

Compact default:

```text
Current State
Current Score
Peak State
Peak Score
Peak Detected At
```

Optional deeper evidence:

- micro early armed;
- rank acceleration;
- relative-volume trigger;
- persistence;
- pulse-window evidence;
- transition state.

---

## 15. Current runtime evidence that motivated the Sonar UI change

Read-only runtime inspection on 2026-09-30 showed that MOVR/ARK/GTC were not Sonar misses.

Relevant strong detections included:

```text
MOVRUSDT
~08:19 WIB
Peak: IGNITION 71

ARKUSDT
~08:20 WIB
Peak: ARMED 61

GTCUSDT
relevant strong detection around ~12:20 WIB
Peak: BUILDING 44
```

Later current qualification snapshots showed:

```text
MOVR  WAIT_PULLBACK
GTC   WAIT_RETEST
ARK   INVALID
```

Therefore the UI must preserve the semantic distinction between:

- early detection;
- current pulse ranking;
- current qualification;
- current actionability.

---

## 16. Desktop vs mobile Candidate Detail layout

### Desktop / wide screen

Use two columns while preserving explicit reading order:

```text
┌─────────────────────────────┬─────────────────────────────┐
│ 01 CURRENT CONDITION        │ 02 SONAR / EARLY DETECTION  │
└─────────────────────────────┴─────────────────────────────┘

┌─────────────────────────────┬─────────────────────────────┐
│ 03 CURRENT ACTIONABILITY    │ 04 NEXT CONDITION           │
└─────────────────────────────┴─────────────────────────────┘

┌─────────────────────────────┬─────────────────────────────┐
│ 05 SIGNAL / TRADE PLAN      │ 06 RISK / TARGET / ROOM     │
│ only when available         │ only when valid             │
└─────────────────────────────┴─────────────────────────────┘
```

Reading order:

```text
1 → 2
↓
3 → 4
↓
5 → 6
```

Use visible small ordinal labels `01`–`06`.

### Mobile / narrow screen

Use one column in the exact same semantic order:

```text
01
02
03
04
05
06
```

Do not maintain separate desktop/mobile data order implementations. Keep one semantic DOM/data order and change layout responsively.

### Conditional layout

PRE-READY:

```text
01 Current Condition | 02 Sonar
03 Actionability     | 04 Next Condition
```

READY adds:

```text
05 Signal            | 06 Risk / Target
```

Do not render empty placeholder cards for unavailable stages.

---

## 17. Candidate Detail controls

Recommended header controls:

```text
Candidate Detail — SYMBOL

[Collapse All] [Expand All] [Copy Detail] [Clear]
```

`Clear`:

- clears selected candidate only;
- does not clear Live filters;
- does not clear sorting;
- does not reset lane/strategy/status selection.

`Collapse All` / `Expand All` apply only to genuinely expandable deep-detail blocks.

Short default data remains visible.

---

## 18. Copy Detail / Copy All contract

Copied output must be human-readable structured text, not JSON.

It is intended for:

- pasting into ChatGPT;
- Telegram/manual notes;
- comparing candidates;
- incident/debug handoff.

Example:

```text
BOTTRADE SPOT — CANDIDATE DETAIL
================================

Symbol: MOVR/USDT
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
... only if available ...

RISK / TARGET / ROOM
... only if available ...
```

Copy must not depend on every UI expansion being opened first.

Preferred implementation:

```text
Copy Detail
    ↓
server/read-model creates one coherent candidate snapshot
    ↓
human-readable formatter
    ↓
clipboard
```

Do not expose raw internal JSON as the default copy format.

---

## 19. Lightweight read-model architecture

The browser should receive purpose-built projections.

Conceptual cache layers:

```text
MARKET CACHE
price / change / volume / mover rank / event timestamp

CURRENT BS CACHE
actionability / qualification / signal state / freshness

CANDIDATE DETAIL CACHE
current condition / Sonar summary / plan / risk / structure summary

DEEP DETAIL CACHE
full structure / Sonar evidence / extended target ladder
```

The UI reads caches/read models. It must not parse multi-megabyte producer artifacts or research logs client-side.

Endpoint names are deliberately not frozen by this plan, but the implementation should provide the equivalent of:

```text
live overview
candidate compact summary
candidate Sonar detail
candidate structure detail
candidate signal detail
candidate risk/target detail
candidate human-readable copy snapshot
```

Prefer adapting existing `/api/latest` and current web contracts when clean rather than proliferating unnecessary endpoints.

---

## 20. Live overview payload discipline

The overview should remain compact.

Target fields per candidate/mover should be similar to:

```text
symbol
price
market_change
market_rank
quote_volume/liquidity summary
actionability
current_status
sonar_state
signal_state
freshness
```

Do not include by default:

- TP1–TP10 arrays;
- full structure trees;
- full Sonar evidence history;
- research cohorts;
- provenance chains;
- long lifecycle event lists.

Those are on-demand concerns.

---

## 21. Filters for manual trading

The Live UI should make it easy to reduce the candidate universe using current BS evidence.

Candidate filters may include, where data already exists and semantics are stable:

```text
ENTRY NOW
NEAR ENTRY
WAIT_RETEST
WAIT_PULLBACK
WAIT_RECLAIM
EXTENDED
INVALID

FAST
MEDIUM
SWING

BREAKOUT
PULLBACK
MOMENTUM
TREND_FOLLOWING
REVERSAL

minimum TP1 edge
maximum structural risk
RS state
flow state
anti-chase state
freshness
liquidity
```

Do not invent a single opaque "magic score" as a replacement for current BS semantics.

---

## 22. Ranking semantics

Sonar ranking and trade-actionability ranking are different products.

Sonar answers:

```text
WHAT IS STARTING / CONTINUING TO MOVE?
```

Trade actionability answers:

```text
WHAT CAN I REASONABLY TRADE NOW?
```

For Live entry prioritization, ranking should be driven first by current actionability and freshness, then by supporting evidence such as structure, RS, flow, anti-chase, risk, room, liquidity and Sonar strength.

Do not change canonical BS gates merely to improve UI ordering.

---

## 23. Performance / responsiveness acceptance

The implementation must preserve the current lightweight feel of the root UI.

Measure before and after.

At minimum record:

- `/api/latest` or successor overview payload size;
- server response latency;
- browser render latency;
- market event age;
- number of requests caused by initial page load;
- number of requests caused by opening one candidate;
- request behavior when switching symbols rapidly;
- CPU/memory impact on `fresh-rotation-web.service`;
- any added Binance request/connection count.

Required qualitative outcome:

```text
initial Live board stays lightweight
candidate click feels immediate
deep sections load only on demand
market movers stay fresh
no trading producer is slowed by UI inspection
```

---

## 24. Staged implementation plan — maximum 20 minutes per repair session

Do not implement the entire plan in one unbounded session.

Each engineering session must stop at <=20 minutes and record DONE / NOT DONE.

### UI-0 — read-only audit and baseline

- pull latest Git main;
- read this plan and current active handoff;
- inspect current `spot_v4_web` code/contracts/tests;
- inspect immutable presentation release on VPS through FrixOps if available, otherwise SentinelX;
- map existing Top Gainer/Loser, Rotation, Sonar, Open PAPER Positions, Candidate Detail, Observation navigation, and API payloads;
- record initial payload size, server latency, render latency, and market-data freshness;
- verify exactly where the redundant Live-root Observation Monitoring block is rendered.

### UI-1 — Live-root cleanup + Candidate Detail selection shell

- remove only the redundant Live-root Observation Monitoring card / duplicate `Buka Observation` CTA;
- preserve Observation page/navigation/data;
- keep Open PAPER Positions;
- keep Candidate Detail;
- implement universal click-to-detail from relevant Live rows;
- preserve filters/sort when Candidate Detail is cleared.

### UI-2 — Horizon-aware decision read model

Implement lightweight decision projections for:

```text
FAST · NEXT 15/30/60 MIN
MEDIUM · NEXT 2/4/8 HOURS
HOLD / FRESH TODAY · 8/24H
```

Each row should expose compactly, when evidence exists:

```text
rank
symbol
role
current stage/status
expected start class
expected move / potential
capture horizon
trigger proximity / next condition
RS
flow
Sonar state
capital velocity
freshness
```

This is read-only decision support. Do not create a new canonical READY authority.

### UI-3 — Candidate Detail Revision 2

Preserve the agreed reading order:

```text
01 CURRENT CONDITION
02 SONAR / EARLY DETECTION
03 CURRENT ACTIONABILITY
04 NEXT CONDITION
05 SIGNAL / TRADE PLAN    only when actually available
06 RISK / TARGET / ROOM   only when geometry is valid
```

Add compact decision fields where supported:

```text
Capital Role
Expected Start
Expected Move
Capture Horizon
Capital Velocity
```

Do not fabricate Signal/SL/TP/Risk for WAIT/PRE-READY/INVALID rows.

### UI-4 — Sonar presentation + recent detection memory

- Current Pulse remains a current/recent activity surface;
- Recent Strong Detections preserves peak detection memory;
- current state and peak state must remain distinct;
- do not change Sonar detector thresholds/capacity merely for UI ranking.

### UI-5 — Top Gainer / Top Loser freshness path

- one backend official Binance market stream;
- lightweight cache;
- bootstrap/recovery strategy;
- crypto-only/USDT/trading-status filters;
- freshness age;
- Binance parity audit;
- no per-browser Binance fan-out.

### UI-6 — Rotation / replacement review

Build decision-support comparison only:

```text
CURRENT POSITION
vs
NEW CANDIDATE
```

Possible output:

```text
TST -> SAGA
ROTATION_PRIORITY = HIGH
```

This is not an automatic sell/buy instruction. It should compare current strength, expected start, time-to-target deterioration, RS slope, flow, capital locked, and new-candidate strength when those fields are available.

### UI-7 — lazy deep detail + Copy Detail

- Show Detection Evidence;
- Show Full Structure;
- Show Extended Targets;
- cache/version identity;
- abort/ignore superseded symbol requests;
- human-readable Copy Detail;
- bounded Expand All.

### UI-8 — regression, performance and exact-SHA cutover

- focused web/API regression;
- JS syntax check;
- Python compile;
- Documentation Sync;
- Canonical Governance;
- stage parity;
- immutable presentation release;
- restart only the presentation service if required;
- HTTP acceptance;
- post-cutover latency/freshness comparison;
- rollback receipt;
- update Git docs with exact deployed SHA.

If any phase is not complete within the 20-minute session, stop and document the exact checkpoint. Do not rush across phase boundaries.

---

## 25. Mandatory safety invariants

```text
LIVE_TRADING authority        = unchanged
BS decision authority         = unchanged
Canonical READY owner         = unchanged
PAPER owner                   = unchanged
Telegram behavior             = unchanged unless separately scoped
BE behavior                   = unchanged
new trading gate              = NO
automatic promotion           = NO
Sonar detector thresholds     = unchanged by UI work
Sonar capacity                = unchanged by UI work
MEDIUM/SWING semantics        = unchanged by UI work
```

A presentation need must not be solved by weakening a trading gate.

---

## 26. Testing requirements

Add focused tests for at least:

- universal row click selects the correct symbol;
- stale response from prior symbol/generation cannot overwrite current selection;
- PRE-READY candidate does not render fake Signal/Risk fields;
- READY candidate renders current plan/geometry only;
- Sonar current state and peak state remain distinct;
- Recent Strong Detection remains visible after leaving Current Pulse Top 8;
- Top Gainer/Loser market age/stale states;
- market mover with no BS opportunity is represented as such;
- Clear does not reset Live filters;
- Copy Detail is plain text and not JSON;
- mobile/desktop semantic order is identical;
- lazy detail is not fetched on initial page load;
- Expand All uses bounded loading;
- existing health/project-progress/Observation/Performance behavior does not regress.

---

## 27. Non-goals

This plan does not authorize:

- final redesign of Research/Evidence pages;
- lifecycle/history dump inside Live Candidate Detail;
- research/provenance dump inside Live Candidate Detail;
- new strategy thresholds;
- new READY policy;
- new PAPER owner;
- BE execution changes;
- LIVE orders;
- outcome-driven selection;
- retrospective rewriting of signal history.

---

## 28. Next-chat startup checklist

The next implementation chat should begin with:

```text
1. Read this document completely.
2. Fetch latest main and confirm it is still the implementation base.
3. Read current active strategy workflow handoff.
4. Read current Sonar R1-R6 closeout.
5. Read Web Project Progress Status V1 closeout.
6. Read current SOP Analysis Data Packet V2.2 / SOP-ANALISIS-CRYPTO-v2.1 contract.
7. Check current Binance Spot API/stream documentation again.
8. Inspect the current immutable presentation release on VPS using FrixOps if available,
   otherwise SentinelX.
9. Measure current UI payload/latency before changing anything.
10. Execute only one staged <=20-minute repair session at a time.
```

If current main/runtime has changed since this plan, reconcile the plan against the newer canonical implementation before editing.

---

## 29. Final functional contract

The intended operator experience is now:

```text
open Live UI
    ↓
see market freshness + Open PAPER Positions
    ↓
FAST:
which coin is most likely to start moving in 15–60 minutes?
    ↓
MEDIUM:
which coin is building the better move over the next 2–8 hours?
    ↓
HOLD / FRESH:
which healthy setup has meaningful 8–24h room?
    ↓
ROTATION REVIEW:
is a new opportunity materially more productive than a stalled position?
    ↓
click a coin
    ↓
01 understand current condition
02 see whether Sonar detected it early
03 know current actionability
04 know the exact next condition
05 see Signal only when a real current plan exists
06 see Risk/Target only when valid geometry exists
    ↓
request deeper evidence only when needed
    ↓
operator makes the capital decision
```

The Live UI should function as a **human-in-the-loop trading decision console**, not merely a Signal Monitor and not an autonomous execution engine.

Core semantic separation:

```text
RADAR_NEXT_MOVER
!=
ENTRY_READY

ROTATION_REVIEW
!=
AUTO_SELL_BUY

EXPECTED_START
!=
EXPECTED_MOVE
!=
CAPTURE_HORIZON
```

The current hybrid operating model remains valid:

```text
VPS / BS = sensor + evidence + deterministic gates
Data Packet = analysis packet
reasoning/ranking layer = cross-coin comparison / horizon interpretation
operator = capital decision
```

Until a separately validated autonomous ranker is promoted, the Web UI should make this hybrid workflow faster, clearer, and lighter rather than pretending that all reasoning has already become canonical.


---

## 30. Horizon reasoning contract — Revision 2

The system should rank **relative likelihood / quality of movement**, not claim certainty that a coin "will rise".

### FAST

Primary question:

> Which current active opportunity is most likely to ignite or reaccelerate first over the next 15–60 minutes?

Decision evidence may emphasize:

```text
5M / 15M ignition
trigger proximity
Micro Sonar persistence
FAST Strength
current Attention Sonar
volume / rVol
RS + RS slope
immediate flow
anti-chase
room / nearby supply
liquidity
freshness
```

### MEDIUM

Primary question:

> Which setup is building the strongest multi-hour continuation/expansion over the next 2–8 hours?

Decision evidence may place more weight on:

```text
15M / 1H structure
1H RS / resilience
flow persistence
continuation quality
HTF room
market context
liquidity
expected movement path
```

### HOLD / FRESH TODAY

Primary question:

> Which healthy thesis can remain deployed for 8–24 hours with meaningful movement potential without requiring immediate ignition?

This surface is useful for the daily "one HOLD/FRESH + rotating SCALP" hybrid operating model.

### SWING

SWING remains larger-horizon context/campaign work and should not block the production-first Live UI. Do not require a fully autonomous SWING engine before the Live decision console is useful.

---

## 31. Capital role and capital velocity

Candidate/position role is presentation/economics context, not an entry gate.

Supported role vocabulary may include:

```text
FAST_CASHFLOW
FRESH_EXPANSION
CONTINUATION_CARRY
SWING_CORE
RESERVE
```

The UI should help distinguish:

```text
high potential + slow expected start
vs
smaller potential + near-term ignition
```

Possible compact fields:

```text
Capital Role
Expected Start
Expected Move
Capture Horizon
Capital Velocity
```

Do not force nominal profit targets into entry qualification.

Correct ordering:

```text
setup quality
→ movement potential
→ expected start / time-to-target
→ risk
→ planned capital
→ optional nominal economics
```

Monthly cashflow or Rp/trade objectives are business KPIs, not market-entry triggers.

---

## 32. Production-first UI policy

For the current stage, do not make the Live UI dependent on completion of:

```text
full autonomous NEXT_MOVER authority
full MEDIUM/SWING campaign engine
complex portfolio optimizer
advanced runner
automatic replacement execution
```

The UI should first operationalize the evidence already available:

```text
Pure BS / Fresh Rotation
+
Micro Sonar / Attention Sonar / FAST Strength
+
Data Packet V2.2
+
current qualification / entry evidence
+
human reasoning / ranking
```

Development should be driven by observed trading bottlenecks. New autonomous ranking logic should be historical/forward validated before receiving authority.

---

## 33. Current Live visual cleanup from operator screenshot

The current Live screen shows:

```text
Open PAPER Positions
Observation Monitoring  <- redundant
Candidate Detail
```

Target:

```text
Open PAPER Positions
Candidate Detail
```

The Observation page remains available through the existing navigation/button above the Live content.

Acceptance:

```text
Observation Monitoring Live-root card removed = YES
duplicate Buka Observation CTA removed = YES
Observation page still reachable = YES
Observation data unchanged = YES
Candidate Detail remains = YES
Open PAPER Positions remains = YES
```

---

## 34. Implementation checkpoint — UI-0 + UI-1 — 2026-09-30

Session dibatasi sesuai kontrak maksimum 20 menit.

```text
IMPLEMENTATION_BASE = d0dc164762048b5dfff7e911fe819490c0be3aba
ACTIVE_PRESENTATION_RELEASE = 5755d12cfb3351c2c3a5bd4047563f49a2bf5f19
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
BS / READY / PAPER / TELEGRAM / BE CHANGE = NO
```

UI-0 read-only audit selesai. Baseline aktif:

```text
/api/latest payload      = 4,250,859 bytes
/api/latest p50          = ~286.5 ms
/api/v2/sonar p50        = ~5.5 ms
root HTML p50            = ~4.4 ms
Observation HTML p50     = ~3.5 ms
market-mover source age  = ~378 s pada audit
BS source age            = ~28 s pada audit
web MemoryCurrent        = ~775 MB
```

Browser render latency belum diukur pada checkpoint ini karena VPS tidak memiliki
binary headless Chromium/Chrome yang didukung. Nilai tersebut tidak diarang dan
tetap menjadi acceptance item UI-8.

UI-1A source cleanup selesai: hanya card `Observation Monitoring` dan duplicate
`Buka Observation` pada root Live yang dihapus. Top-nav Observation, halaman
Observation, backend/data Observation, Open PAPER Positions, dan Candidate Detail
tetap ada.

UI-1 shared selection shell juga selesai pada sesi lanjutan yang sama: Rotation,
Top Gainers/Losers, Sonar Current Pulse, dan Open PAPER Positions memilih simbol ke
Candidate Detail yang sama. `Clear` hanya menghapus selection dan tidak mengubah
market-mover window. Jika simbol bukan current Rotation candidate, UI hanya
menampilkan source snapshot dan eksplisit tidak membuat Entry/SL/TP/READY sintetis.

Focused UI-1 gate = 9/9 PASS; `node --check` = PASS; `git diff --check` = PASS.
Satu monolithic Phase9D test tidak dijadikan gate karena masih membawa assertion
Observation legacy yang sudah tidak cocok dengan current Observation implementation
di `main`; file test legacy tidak dimodifikasi oleh UI-1.

Pada checkpoint UI-1 tersebut, UI-2 sampai UI-8 belum dikerjakan. Tidak ada cutover runtime pada checkpoint itu.

---

## 35. Implementation checkpoint — UI-2 horizon-aware decision read model — 2026-09-30

Session base dan scope:

```text
IMPLEMENTATION_BASE = f7631959599339a4e32cdd5b540bbdaac5863cad
MODEL = UI_DECISION_PROJECTION_V1
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
BINANCE_CONNECTION_CHANGE = NO
BS / READY / PAPER / TELEGRAM / BE CHANGE = NO
```

UI-2 source implementation selesai untuk tiga pertanyaan berbeda:

```text
FAST · NEXT 15–60 MIN
MEDIUM · NEXT 2–8 HOURS
HOLD / FRESH TODAY · 8–24H
```

Setiap surface memberi relative Top-5 dari current Rotation candidates dan menampilkan rank, symbol, capital role, current stage/BS state, expected start class, potential/current room, capture horizon, trigger proximity/next canonical condition, RS, flow + current Sonar evidence bila tersedia, capital velocity, dan freshness.

Semantics wajib:

```text
EXPECTED START != EXPECTED MOVE != CAPTURE HORIZON
UI PROJECTION != CANONICAL LANE OWNERSHIP
UI PROJECTION != READY
```

`Expected Start` adalah kelas waktu relatif berdasarkan evidence yang memang ada di current payload (1H/4H movement, volume acceleration, taker ratio, flow, freshness, dan current Sonar state bila tersedia). Ini bukan janji timing exact. Missing 1H/4H timing evidence tidak diperlakukan sebagai nilai nol: UI menampilkan `EVIDENCE GAP` dan memberi penalty ranking agar fail-closed.

`Potential` tidak membuat target baru. UI memakai current `room_to_30d_high_pct` sebagai evidence observasional dan hanya memberi band `HIGH ROOM / MEDIUM ROOM / LIMITED ROOM`.

`Trigger / Next` hanya menyatakan `ACTIVE · 1H BOS` atau `NEAR · 1H BOS` bila evidence eksplisit tersebut ada. Bila tidak ada, UI memakai current canonical root blocker/next condition; bila evidence tidak tersedia, tampil `—`.

Capture context presentation:

```text
FAST_CASHFLOW       -> 2–12h
CONTINUATION_CARRY  -> 1–2d
FRESH_EXPANSION     -> 8–24h review
```

Ini presentation/economics context saja dan tidak menulis Lane canonical ke BS. Ranking model bersifat read-only relative projection dari current discovery evidence. Ia tidak memanggil Binance langsung dari browser, tidak mengubah candidate object, dan tidak membuat Entry / SL / TP / READY.

Binance Spot documentation re-check pada sesi ini mengonfirmasi official All Market Rolling Window Statistics stream tetap menyediakan 1h / 4h / 1d dengan update speed 1000 ms. UI-2 tidak menambah stream baru; market freshness repair tetap scope UI-5.

Validation:

```text
focused UI-1 + UI-2 / related asset regression = 13/13 PASS
node --check                                   = PASS
python compile                                 = PASS
git diff --check                               = PASS
```

UI-3 sampai UI-8 belum dikerjakan. Runtime production tetap pada immutable presentation release `5755d12cfb3351c2c3a5bd4047563f49a2bf5f19`.

---

## 36. Implementation checkpoint — UI-3 Candidate Detail Revision 2 — 2026-09-30

Session base:

```text
IMPLEMENTATION_BASE = 5cb5213887c50d95637febee540b4e143ac11c26
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
BS / READY / PAPER / TELEGRAM / BE CHANGE = NO
```

Candidate Detail source sekarang mengikuti semantic order Revision 2:

```text
01 CURRENT CONDITION
02 SONAR / EARLY DETECTION
03 CURRENT ACTIONABILITY
04 NEXT CONDITION
05 SIGNAL / TRADE PLAN     conditional
06 RISK / TARGET / ROOM    conditional
```

Desktop memakai dua kolom dalam satu semantic DOM order; mobile menjadi satu kolom tanpa implementasi data terpisah.

`05 SIGNAL / TRADE PLAN` dan `06 RISK / TARGET / ROOM` hanya dirender bila symbol memiliki current economic OPEN plan dengan geometry nyata (`entry_reference`, `invalid_below`, dan target price). Rotation/PRE-READY/market-mover tanpa current plan berhenti di 01–04 dan tidak mendapat Entry/SL/TP sintetis.

Untuk real OPEN plan, UI menampilkan current canonical lane, strategy/profile id, entry reference, fill, invalidation, TP1/TP2 dan plan observed time. Structural risk dan TP1 edge dihitung hanya dari geometry plan nyata; Room dan Liquidity Score hanya ditampilkan bila current candidate evidence tersedia.

Sonar per-symbol sekarang dimuat dari existing read-only `/api/v2/sonar/{symbol}` saat Candidate Detail dibuka. Response lama tidak boleh menimpa symbol baru: request sequence + selected-symbol check diterapkan, dan `Clear` meng-invalidasi request yang masih berjalan.

Existing Sonar source menyediakan `first_seen_at`, current state/score/pulse, tetapi belum menyediakan bounded recent peak-memory fields. Karena itu UI-3 menampilkan Peak State / Peak Score / Peak Detected sebagai `—` bila source tidak memilikinya dan menjelaskan bahwa peak history tidak diinferensikan. Recent Strong Detection / peak-memory tetap scope UI-4.

Actionability fail-closed:

```text
OPEN plan     -> NO · POSITION ALREADY OPEN / no duplicate entry
PRE-READY     -> NO + current canonical blocker
mover-only    -> OBSERVATIONAL ONLY / no plan geometry
```

Validation:

```text
focused UI-1 + UI-2 + UI-3 / related regression = 19/19 PASS
node --check                                         = PASS
python compile                                       = PASS
git diff --check                                     = PASS
```

Binance Spot documentation was re-checked during this session. UI-3 does not add or change any Binance connection; it uses existing web read models only.

UI-4 sampai UI-8 belum dikerjakan. Runtime production tetap belum di-cutover.

---

## 37. Implementation checkpoint — UI-4 Sonar Current Pulse + Recent Strong Detections — 2026-09-30

Session base:

```text
IMPLEMENTATION_BASE = b875657b444883cbe2154bd29337eeb3953354ab
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
SONAR_DETECTOR_THRESHOLD_CHANGE = NO
SONAR_CAPACITY_CHANGE = NO
BS / READY / PAPER / TELEGRAM / BE CHANGE = NO
```

UI-4 memisahkan dua produk Sonar pada Live root:

```text
SONAR · CURRENT PULSE TOP 8
SONAR · RECENT STRONG DETECTIONS
```

Current Pulse tetap memakai current read model dan ranking pulse existing. Recent Strong memakai bounded 24H memory dari existing `spot_v4_unified_attention_sonar_v1/pulse_events.jsonl`; tidak mengubah producer/detector dan tidak membuat authority baru.

Recent Strong contract:

```text
window_hours        = 24
min_peak_score UI   = 44
root rows            = 12
exclude current top8 = YES
bounded / exhaustive = YES / NO
```

`min_peak_score=44` hanya presentation-memory threshold agar contoh BUILDING kuat tetap terlihat; ini bukan perubahan admission/state threshold Sonar canonical. Canonical detector state boundaries tetap berada di producer existing.

Peak per symbol dipilih dari pulse event 24H berdasarkan score tertinggi, lalu state rank, lalu timestamp. Row membawa peak state/score/time/anchor/pulse/evidence serta current Sonar state/score dan flag apakah symbol masih Current Top 8.

Endpoint baru read-only:

```text
GET /api/v2/sonar/recent-strong
model = SPOT_V4_WEB_SONAR_RECENT_STRONG_V1
decision_authority = NONE
execution_effect = NONE
market_fetch = FALSE
```

Recent Strong memakai lightweight latest-only cache, bukan membuka forward-validation blobs besar. Runtime-source benchmark dari worktree:

```text
recent helper cold     ~= 173 ms
recent helper warm     ~= 0.14 ms
ephemeral HTTP cold    ~= 221 ms
cache TTL              = 60 s
```

Candidate Detail sekarang menerima bounded peak-memory dari symbol endpoint. Semantic distinction yang tampil:

```text
SONAR MISSED · NO DETECTION IN CURRENT 24H MEMORY
SONAR DETECTED · CURRENT TOP
SONAR DETECTED · CURRENT ENTRY GATE BLOCKED
SONAR DETECTED · CURRENT POSITION
SONAR DETECTED · NO LONGER CURRENT TOP
```

Read-only production evidence saat acceptance menunjukkan historical peaks masih dapat direcover walau current state sudah berubah:

```text
MOVRUSDT  peak IGNITION 83  @ 2026-09-29T18:35:56Z
ARKUSDT   peak IGNITION 85  @ 2026-09-29T23:10:54Z
GTCUSDT   peak ARMED    53  @ 2026-09-30T09:10:55Z
```

Angka ini adalah current event-history evidence pada acceptance UI-4 dan tidak mengganti fixture historis sebelumnya.

Validation:

```text
focused UI-1 + UI-2 + UI-3 + UI-4 / related regression = 27/27 PASS
node --check                                              = PASS
python compile                                            = PASS
git diff --check                                          = PASS
ephemeral loopback HTTP acceptance                        = PASS
```

Ephemeral acceptance berjalan pada port loopback terpisah dan dihentikan setelah verifikasi; production `fresh-rotation-web.service` tidak disentuh.

Binance Spot documentation was re-checked during this session. UI-4 menambah zero Binance request/stream karena seluruh recent-memory berasal dari existing Sonar evidence. Market-mover stream work tetap scope UI-5.

UI-5 sampai UI-8 belum dikerjakan. Runtime production masih belum di-cutover.

---

## 38. Implementation checkpoint — UI-5 Binance-speed Top Gainer / Top Loser freshness path — 2026-09-30

Session base:

```text
IMPLEMENTATION_BASE = 07682b3566b362519deb1564f0fd5254b03332c9
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
BS / READY / PAPER / TELEGRAM / BE CHANGE = NO
```

Official Binance Spot documentation was re-checked before implementation. The All Market Rolling Window Statistics stream remains:

```text
!ticker_<window-size>@arr
window sizes = 1h / 4h / 1d
update speed = 1000 ms
only symbols changed in the interval are present in each array
```

Therefore UI-5 uses a stateful backend merge cache; incoming arrays never replace the full market snapshot.

### UI-5 architecture

```text
Fresh Rotation market_movers snapshot
        ↓ bootstrap / crypto-only eligible seed
single presentation backend process
        ↓
ONE Binance combined WebSocket
!ticker_1h@arr / !ticker_4h@arr / !ticker_1d@arr
        ↓
stateful in-memory market cache
        ↓
GET /api/v2/market-movers/live?top_n=10
        ↓
root browser polls backend every 3s while visible
```

There is no browser → Binance WebSocket fan-out.

`1d` rolling stream is mapped to the existing UI label `24h`; this preserves the current Live UI terminology while using Binance rolling-window semantics.

### Universe / filter contract

Bootstrap membership comes from the existing upstream `market_movers.rank_index`, which has already passed the project crypto-only / USDT / liquidity universe rules. The stream additionally performs asynchronous official `exchangeInfo` validation for:

```text
status = TRADING
quoteAsset = USDT
isSpotTradingAllowed = true
MARKET in orderTypes
LIMIT in orderTypes
```

`exchangeInfo` is intentionally asynchronous because the public response took ~15.2s during acceptance. Stream connection must not wait for it. Until validation finishes, updates remain restricted to the upstream crypto-only eligible seed; after validation, both filters are intersected.

### Bootstrap / recovery / stale behavior

```text
bootstrap source     = existing SPOT_V4_MARKET_MOVER_ROTATION_V2 snapshot
WS reconnect backoff = 1s → 2s → ... → max 30s
fresh threshold      = <= 5000 ms since last event per window
stale / bootstrap    = browser uses producer snapshot fallback
fresh + ready        = browser uses WebSocket cache
```

The producer mover board remains untouched and is the fail-safe fallback.

### Read-only endpoint

```text
GET /api/v2/market-movers/live
model = SPOT_V4_WEB_MARKET_MOVER_LIVE_V1
stream model = SPOT_V4_WEB_MARKET_MOVER_STREAM_V1
decision_authority = NONE
execution_effect = NONE
changes_admission = FALSE
changes_score = FALSE
browser_binance_streams = 0
backend_binance_streams = 1 per presentation process
```

Root Live requests only Top-10 because only Top-10 is rendered. This reduced the live endpoint payload from ~150.9 KB at Top-20 to ~76.5 KB.

### Binance parity acceptance

Ephemeral VPS acceptance against official REST rolling ticker used the same window semantics (`1h`, `4h`, `1d`) after the WebSocket cache was fresh.

```text
Top-10 rank overlap:
1H  = 10/10
4H  = 10/10
24H = 10/10

median absolute priceChangePercent drift:
1H  = 0.000 percentage point
4H  = 0.039 percentage point
24H = 0.113 percentage point

max observed drift:
1H  = 0.039 pp
4H  = 0.401 pp
24H = 0.485 pp
```

The remaining value drift is consistent with REST sampling occurring seconds after live stream events during a moving market; rank parity was exact in the measured Top-10 cohort.

### Freshness / performance acceptance

```text
single backend connection = PASS
browser Binance connection = 0
stream event age first acceptance = ~184–426 ms
stream event age final HTTP acceptance = ~36–287 ms
live Top-10 endpoint payload = 76,536 bytes
live Top-10 endpoint response = ~11.6 ms
/api/latest = 4,357,582 bytes / ~327 ms on same ephemeral run
stale threshold = 5,000 ms
```

`/api/latest` remains a separate legacy overview payload; UI-5 does not append stream history or full rank index to it.

Process-memory observation during ephemeral acceptance:

```text
production presentation before UI-5 cutover: VmRSS ~651,708 kB
isolated UI-5 ephemeral process after stream activation: VmRSS ~146,300 kB
```

These are different process lifetimes/workloads and are recorded only as an operational sanity check, not a direct apples-to-apples memory reduction claim.

Validation:

```text
focused UI-1..UI-5 / related regression = 34/34 PASS
node --check                              = PASS
python compile                            = PASS
git diff --check                          = PASS
WebSocket acceptance                      = PASS
exchangeInfo filter acceptance            = PASS
Binance Top-10 parity                     = PASS
ephemeral loopback HTTP acceptance        = PASS
```

Production `fresh-rotation-web.service` was not changed. UI-6 through UI-8 remain pending.

---

## 39. Implementation checkpoint — UI-6 Rotation / Replacement Review — 2026-09-30

Session base:

```text
IMPLEMENTATION_BASE = 391d2b309a7f21bf1090b3b1f958026110358bfb
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
BS / READY / PAPER / TELEGRAM / BE CHANGE = NO
AUTO_SELL_BUY = NO
```

UI-6 mengimplementasikan SOP v2.1 `CURRENT_POSITION vs NEW_CANDIDATE` sebagai presentation-only opportunity-cost review.

Root order sekarang:

```text
Decision Horizons
→ Rotation / Replacement Review
→ Market Movers
```

Review hanya muncul untuk `position_state=OPEN`. Jika tidak ada OPEN position, UI menampilkan eksplisit bahwa replacement review tidak diperlukan dan market-wide discovery tetap berjalan.

### Current-position health

Position state menggunakan structural invalidation + lane capture budget yang sudah canonical:

```text
FAST   = 12h upper capture budget
MEDIUM = 48h upper capture budget
SWING  = 168h upper capture budget
```

Presentation classification:

```text
current price <= invalid_below                         -> INVALID
no TP progress > full lane capture budget              -> HOLD_DEGRADED
no TP progress > 0.5 x lane capture budget             -> HOLD_STALLED
within budget OR already has TP progress                -> HOLD_HEALTHY
```

`HOLD_STALLED` dan `HOLD_DEGRADED` adalah review states, bukan SELL authority. A position with actual TP progress remains `HOLD_HEALTHY` for this time-budget test even if age is beyond the initial capture budget; deeper thesis deterioration remains a later/manual evidence question rather than being invented by UI-6. Unknown lane/time evidence is fail-closed: rotation escalation is suppressed rather than assuming a fallback capture budget.

### Candidate replacement strength

Replacement candidate must be a current Rotation candidate and cannot be the same symbol or another OPEN symbol. Relative strength uses only current evidence already present:

```text
flow STRONG / BUILDING
1H and 4H direction
room
RS24 vs BTC
freshness
FAST Expected Start / Capital Velocity
anti-chase: 1H > +5% OR room <4% blocks priority escalation
```

The candidate current BS blocker remains visible and authoritative. Review priority never promotes the candidate to READY.

Presentation output per pair:

```text
Current Position
Current Health
Progress / Time-to-target state
Capital Locked
New Candidate
Candidate Strength
Expected Start
Current Gate
Review Priority
Why
```

Current PAPER presentation does not expose exact allocated capital per position. Therefore UI-6 displays:

```text
1 OPEN SLOT
nominal unavailable in current presentation payload
```

No nominal USDT amount is synthesized.

### Review-priority semantics

```text
HIGH   = INVALID or materially DEGRADED current position + strong non-chase replacement evidence
MEDIUM = STALLED/DEGRADED + better BUILDING/STRONG non-chase candidate
LOW    = current thesis still healthy, replacement evidence mixed, or anti-chase/room risk prevents escalation
NONE   = no replacement candidate
```

This is `ROTATION_REVIEW`, not `AUTO_SELL_BUY`.

Synthetic deterministic function acceptance:

```text
FAST position age 4h, no TP progress + strong candidate      -> LOW
FAST position age 7h, no TP progress + building candidate   -> MEDIUM
FAST position age 13h, no TP progress + strong candidate    -> HIGH
FAST degraded + candidate already +6% 1H (chase)            -> LOW
```

Current production read-only snapshot during the session had:

```text
OPEN PAPER positions = 0
Rotation candidates  = 10
```

Therefore no natural current-vs-new live pair existed during this checkpoint. The empty-state path is intentional and tested; no artificial production pair was created.

Validation:

```text
focused UI-1..UI-6 / related regression = 42/42 PASS
node --check                              = PASS
python compile                            = PASS
git diff --check                          = PASS
pure-function rotation scenarios          = PASS
```

Binance Spot documentation was re-checked at session start. UI-6 itself creates no additional Binance requests/connections and uses the existing presentation snapshot/read models.

Production `fresh-rotation-web.service` was not changed. UI-7 and UI-8 remain pending.

---

## 40. Implementation checkpoint — UI-7 lazy deep detail + human-readable Copy Detail — 2026-10-01

Session base:

```text
IMPLEMENTATION_BASE = 3c2c282a77a86ec0a7556c24ad0d9e365c7b39f7
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
BS / READY / PAPER / TELEGRAM / BE CHANGE = NO
```

UI-7 menambahkan deep evidence **on demand only**. Initial Live load tidak memanggil endpoint deep-detail. Operator harus memilih symbol lalu menekan `Load Deep Detail` atau `Expand All`.

Read-only endpoint baru:

```text
GET /api/v2/candidate-detail/{symbol}
model = SPOT_V4_WEB_CANDIDATE_DEEP_DETAIL_V1
schema = 1.0.0
decision_authority = NONE
execution_effect = NONE
presentation_only = TRUE
lazy_loaded = TRUE
history_dump = FALSE
research_dump = FALSE
max_sections = 4
```

Deep-detail sections dibatasi menjadi:

```text
1. Detection Evidence
2. Full Structure
3. Extended Targets
4. Cache / Version Identity
```

Bounds projection:

```text
candidate reasons      <= 24
peak evidence flags    <= 12
blocker chain          <= 8
extended targets       <= TP10
Expand All sections    <= 4
```

Detection Evidence membawa current candidate reasons, early-expansion state bila tersedia, current Sonar, bounded 24H Sonar peak-memory, dan producer market-mover rank context. Ini tetap evidence-only; detection/ranking tidak menjadi BUY/READY authority.

Full Structure membawa current 4H/1H structure, score components, RS, flow/freshness, room, volume acceleration, taker ratio, structure reasons, root blocker, dan bounded blocker chain.

Extended Targets hanya berasal dari **current OPEN plan geometry** di `open_positions`. Jika current plan tidak ada, output eksplisit:

```text
available = FALSE
reason = NO_CURRENT_PLAN_GEOMETRY
```

Magnitude room tidak pernah dikonversi menjadi active target path. Historical `signal_history` dan `ready_pending_positions` tidak dipakai untuk membuat target deep-detail.

Synthetic in-memory acceptance dengan OPEN plan 12 target menghasilkan:

```text
returned targets = 10
truncated = TRUE
plan_hash identity preserved = YES
```

Cache/version identity mengikat:

```text
model
symbol
source_evaluated_at
opportunity_id
plan_hash
```

Browser cache hanya dianggap current bila `source_evaluated_at` sama dengan current `/api/latest` generation. Superseded request memakai `AbortController`, request sequence, selected-symbol guard, dan source-generation guard sehingga response lama tidak dapat menimpa symbol/generation baru.

`Expand All` menggunakan endpoint dan payload yang sama; ia tidak melakukan market-wide expansion. Maksimum empat deep sections dibuka.

`Copy Detail` sekarang menggunakan satu human-readable text projection untuk Rotation maupun external selection. Output mengikuti semantic order Candidate Detail 01–06, menambahkan deep evidence hanya bila sudah dimuat, dan tidak memakai JSON serialization.

Current real PRE-READY acceptance:

```text
symbol example              = ONGUSDT
response payload            = ~3,015 bytes
extended target path        = NOT ACTIVE / NO_CURRENT_PLAN_GEOMETRY
post-snapshot first fetch   = ~180 ms
same-generation warm fetch  = ~3.7–4.0 ms
```

Satu earlier measurement sekitar 1.1s terjadi saat producer/source generation bergerak pada cold acceptance; repeated isolated measurement setelah current snapshot tersedia menunjukkan ~180ms first deep fetch. Nilai ini dicatat apa adanya dan bukan browser-render timing.

Validation:

```text
focused UI-1..UI-7 / related regression = 50/50 PASS
node --check                              = PASS
python compile                            = PASS
git diff --check                          = PASS
ephemeral HTTP deep-detail acceptance     = PASS
synthetic OPEN-plan TP10 bound             = PASS
```

Official Binance Spot documentation was re-checked at session start. UI-7 adds zero Binance request/stream and uses existing presentation/sonar evidence only.

Production `fresh-rotation-web.service` was not changed. Only UI-8 regression/performance/exact-SHA cutover remains pending.


---

## 41. UI-8 pre-cutover checkpoint — 2026-10-01

Current implementation base before the UI-8 cutover-preparation commit:

```text
SOURCE_BASE = 9ba422000d8b56946a8838392685648ee89276e5
CURRENT_PRODUCTION_RELEASE = 5755d12cfb3351c2c3a5bd4047563f49a2bf5f19
RUNTIME_MUTATION = NO
ROOT_CUTOVER = PENDING_OPERATOR_COMMAND
```

Official Binance Spot WebSocket documentation was re-checked on 2026-10-01. The All Market Rolling Window Statistics stream still documents:

```text
stream       = !ticker_{windowSize}@arr
windowSize   = 1h / 4h / 1d
update speed = 1000ms
array         = changed tickers only
```

This remains compatible with the UI-5 stateful merge-cache design; UI-8 introduces no new Binance stream/request.

### Regression

Broad presentation regression was executed against the UI-7 merged source plus UI-8 test maintenance:

```text
presentation / Live UI / Evidence / Observation / Performance tests = 115/115 PASS
node --check app.js                                             = PASS
node --check research.js                                        = PASS
node --check performance.js                                     = PASS
node --check observation.js                                     = PASS
python compile spot_v4_web/*.py                                 = PASS
git diff --check                                                 = PASS
```

Four initial failures were stale assertions in `test_spot_v4_performance_refresh_state_v1.py` that still expected the old Performance cache key `10a4` and old refresh syntax. Current Performance implementation is `10b3`, already covered by newer Performance tests. The stale test was updated to assert the current equivalent behavior:

```text
selected detail preserved
scroll preserved
atomic table replace
refresh overlap guard = refreshInFlight OR document.hidden
period/status filters read from current controls
performance.js cache key = 10b3
```

No Performance runtime source was changed for this repair.

### Production baseline before cutover

Eight-sample production baseline on release `5755d12c...`:

```text
/                bytes 10,212     min 1.69 ms   p50 4.14 ms    max 17.88 ms
/api/latest      bytes 4,550,756  min 261.18 ms p50 334.93 ms  max 1,279.41 ms
/api/v2/sonar    bytes 27,323     min 4.23 ms   p50 5.08 ms    max 6.42 ms

UI_STATUS = FRESH
rotation candidates = 10
OPEN PAPER positions observed at baseline = 1
```

### Isolated UI-8 source acceptance

Ephemeral worktree service on loopback port 8878, without changing production:

```text
feature acceptance = PASS
rotation candidates = 10
OPEN PAPER positions = 1
live mover max event age = 135 ms
browser Binance streams = 0
backend Binance streams = 1

/                bytes 15,001     p50 2.72 ms
/api/latest      bytes 4,544,798  p50 275.77 ms
/api/v2/sonar    bytes 27,968     p50 4.56 ms
live movers      bytes 76,426     p50 7.99 ms
candidate detail bytes 2,978      p50 4.24 ms
```

One Sonar max sample was ~1,018 ms during cold bounded-history parsing; subsequent cache-backed calls returned to the low-ms path. This is recorded as a cold-path outlier, not hidden.

Ephemeral process observation:

```text
VmRSS  ~= 309,776 kB
VmSize ~= 751,584 kB
```

This is an isolated process observation, not a direct memory-delta claim versus the long-lived production process.

### Exact-SHA cutover script

A root-only script is now part of Git:

```text
deploy/live_ui_r2_ui8/cutover.sh
```

Contract:

- exact 40-character Git SHA required;
- self-verifies the script blob against that SHA;
- stages only `spot_v4_web` from Git archive;
- SHA256 parity checks every presentation file;
- read-only preflight before mutation;
- creates immutable `presentation/releases/<SHA>`;
- atomically switches `presentation/current`;
- restarts only `fresh-rotation-web.service`;
- verifies Unified BS and PAPER timers stay active;
- requires zero enabled `bottrade-execute*.timer`;
- verifies Recent Strong, Live Movers, Candidate Deep Detail, Observation, Performance, Research, Sonar;
- records pre/post latency;
- creates root rollback script and deployment receipt;
- automatically rolls back presentation symlink if post-cutover acceptance fails.

Root is required because `sentinelx` runs as UID 994 and cannot write production release/drop-in/service lifecycle state. No privilege escalation was attempted from SentinelX.

Final production closeout documentation must be appended only after the operator runs the exact merged-SHA root command and the receipt reports:

```text
FINAL_STATUS=PASS_LIVE_UI_R2_UI8_EXACT_SHA_CUTOVER
```


---

## 42. UI-8 first root attempt failed safely before cutover — 2026-10-01

First operator root attempt used exact merged SHA:

```text
ATTEMPT_SHA = ce4da6f514e66661445c92ee55fc4a7a3f884d06
CUTOVER_SCRIPT_EXACT_SHA = PASS
STAGE_PARITY = 17/17 PASS
READ_ONLY_PREFLIGHT = PASS
UI_R2_CONTRACT = PASS
```

Failure occurred in immutable-release permission hardening before `CUTOVER_STARTED=1`:

```text
chmod -R a+rH,go-w "$RELEASE"
             ^
chmod: invalid operator (expected +, -, or =, but found H)
```

`H` is not a valid chmod permission bit in this symbolic mode. The intended recursive read + directory traversal mode is:

```text
chmod -R a+rX,go-w "$RELEASE"
```

Runtime audit after the failure confirmed:

```text
presentation/current = 5755d12cfb3351c2c3a5bd4047563f49a2bf5f19
fresh-rotation-web.service = active/running
service MainPID unchanged = 3784681
service ActiveEnterTimestamp unchanged = 2026-09-30 10:17:22 CEST
BS / PAPER / BE runtime mutation = NONE
```

The failed SHA release directory exists as an orphaned, never-activated immutable directory:

```text
presentation/releases/ce4da6f514e66661445c92ee55fc4a7a3f884d06
```

It is not referenced by `presentation/current`. Do not reuse that SHA for production after the cutover-script fix; the corrected script must be merged and deployed under a new exact SHA.

The failure handler is also hardened:

```text
before atomic symlink switch:
  FINAL_STATUS=FAIL_UI8_PRECUTOVER_NO_RUNTIME_CHANGE

after atomic symlink switch with successful restore:
  FINAL_STATUS=FAIL_UI8_ROLLED_BACK
```

This removes ambiguity between a pre-cutover validation/build failure and an actual post-cutover rollback.


---

## 43. UI-8 production closeout — exact-SHA cutover PASS — 2026-10-01

Final deployed presentation SHA:

```text
DEPLOY_SHA = a8bd30547b60aa578d748b1ee6e1d6a563f93504
CURRENT_RELEASE = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/a8bd30547b60aa578d748b1ee6e1d6a563f93504
CUTOVER = PASS
RUNTIME_SOURCE_PARITY = PASS
```

Root cutover receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_LIVE_UI_R2_UI8-a8bd3054-20260930T220328Z/deploy.receipt.txt
```

Rollback script:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_LIVE_UI_R2_UI8-a8bd3054-20260930T220328Z/rollback.sh
```

Final cutover receipt:

```text
CUTOVER_SCRIPT_EXACT_SHA = PASS
STAGE_PARITY = 17/17 PASS
READ_ONLY_PREFLIGHT = PASS
UI_R2_CONTRACT = PASS
RELEASE_PARITY = 17/17 PASS
HTTP_UI8_ACCEPTANCE = PASS
UI_STATUS = FRESH
CANDIDATES = 10
OPEN_POSITIONS = 1
MOVER_MAX_EVENT_AGE_MS = 303
RUNTIME_SOURCE_PARITY = PASS
FRESH_ROTATION_WEB_RESTART = YES
UNIFIED_BS_RESTART = NO
SIGNAL_DEV_RESTART = NO
BE_TIMERS_ENABLED = 0
LIVE_ORDER_CHANGE = NO
FINAL_STATUS = PASS_LIVE_UI_R2_UI8_EXACT_SHA_CUTOVER
```

Only the presentation service restarted. Unified BS and PAPER timers stayed active; BE execution timers remained disabled.

### Production latency — cutover receipt

```text
PRE
/                p50 4.08 ms
/api/latest      p50 251.06 ms
/api/v2/sonar    p50 4.67 ms

POST
/                p50 3.94 ms
/api/latest      p50 249.40 ms
/api/v2/sonar    p50 11.08 ms
live movers      p50 9.07 ms
candidate detail p50 2.20 ms
```

The post-cutover Sonar p50 is higher than the immediate pre-cutover p50 but remains low-ms; the previous cold-path ~1s spike did not persist in the post-cutover acceptance set.

### Independent post-cutover audit

A separate read-only VPS audit after the operator command confirmed:

```text
presentation/current = a8bd30547b60aa578d748b1ee6e1d6a563f93504
fresh-rotation-web.service = active/running
UI model = SPOT_V4_CANONICAL_PRESENTATION_V1
UI status = FRESH
decision_authority = NONE
BE connected = FALSE
legacy fallback = FALSE
rotation candidates = 10
OPEN PAPER positions = 1
Recent Strong model = SPOT_V4_WEB_SONAR_RECENT_STRONG_V1
Recent Strong rows = 12
live mover ready = TRUE
live mover stale = FALSE
live mover connected = TRUE
live mover event age = 173 ms
backend Binance stream connections = 1
browser Binance stream connections = 0
Candidate Deep Detail = PASS
Observation / Performance / Research / Sonar routes = PASS
```

Independent five-sample latency after cutover:

```text
/                p50 2.92 ms
/api/latest      p50 253.29 ms
/api/v2/sonar    p50 3.21 ms
live movers      p50 8.41 ms
```

Operator screenshot visual sanity also confirms the Revision 2 root sections render together: Current Pulse, Recent Strong, FAST/MEDIUM/HOLD horizons, Rotation Review, live Market Movers, Rotation Candidates, Open PAPER Positions, and Candidate Detail controls.

### First failed SHA retained for forensic trace

The never-activated failed-attempt release still exists:

```text
presentation/releases/ce4da6f514e66661445c92ee55fc4a7a3f884d06
```

Post-cutover reference audit found:

```text
ORPHAN_IS_CURRENT = NO
ORPHAN_SYMLINK_REFS = 0
owner = root:root
```

It is safe from an active-runtime reference perspective but is intentionally retained for forensic trace. No cleanup is required for Live UI R2 closeout.

### Final architecture status

```text
UI-0 baseline audit                 = COMPLETE
UI-1 selection shell                = DEPLOYED
UI-2 horizon decision model         = DEPLOYED
UI-3 Candidate Detail R2            = DEPLOYED
UI-4 Recent Strong Sonar memory     = DEPLOYED
UI-5 Binance-speed market movers    = DEPLOYED
UI-6 Rotation / Replacement Review  = DEPLOYED
UI-7 lazy deep detail / Copy Detail = DEPLOYED
UI-8 exact-SHA cutover              = PASS
```

Live UI Revision 2 is therefore closed as deployed. Any further changes must start as a new scoped plan/phase rather than extending UI-8.
