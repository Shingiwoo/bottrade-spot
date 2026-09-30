# Spot V4 Live UI Trading Decision Support Plan — 2026-09-30

Status: **PLANNED / DOCUMENTED / IMPLEMENTATION DEFERRED TO NEXT CHAT**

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

The root Live UI should converge toward:

```text
LIVE
│
├── MARKET STATUS
├── TOP GAINERS / TOP LOSERS
│
├── ENTRY NOW
├── NEAR ENTRY
├── SONAR · CURRENT PULSE
├── SONAR · RECENT STRONG DETECTIONS
├── WAIT / REQUALIFICATION
└── EXTENDED / INVALID
        │
        └── click any coin / row / relevant column
                ↓
          CANDIDATE DETAIL
```

The exact number of cards/tables can follow existing visual density. The semantic separation above is the important contract.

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

### UI-0 — read-only audit and exact contract map

- pull latest Git main;
- read this plan and current active handoff;
- inspect `spot_v4_web` current code/contracts/tests;
- inspect canonical presentation release on VPS through SentinelX;
- map existing Top Gainer/Loser, Rotation Candidates, Sonar and Candidate Detail data sources;
- record current payload size/latency baseline;
- no mutation unless the audit is complete.

### UI-1 — Candidate Detail compact read model

- implement selected-symbol compact summary;
- Current Condition;
- Sonar compact summary;
- Actionability;
- conditional Next Condition;
- no synthetic Signal/Risk data;
- universal click-to-detail from existing Live candidate surfaces.

### UI-2 — responsive Candidate Detail presentation

- desktop two-column order 01→06;
- mobile one-column same semantic order;
- no empty unavailable stage cards;
- Clear behavior;
- preserve existing Live filters/sort.

### UI-3 — Sonar presentation semantics

- Current Pulse;
- Recent Strong Detections;
- current vs peak state;
- explicit detected-but-no-longer-top semantics;
- do not modify Sonar detector thresholds/capacity.

### UI-4 — Top Gainer / Top Loser freshness path

- one backend official Binance market stream;
- lightweight cache;
- bootstrap/recovery strategy;
- crypto-only/USDT/trading-status filters;
- freshness age;
- Binance parity audit;
- no per-browser Binance fan-out.

### UI-5 — conditional Signal + Risk/Target integration

- current signal snapshot only when it exists;
- plan freshness/state;
- geometry only when valid;
- extended target detail on demand.

### UI-6 — lazy deep detail + Copy Detail

- Show Detection Evidence;
- Show Full Structure;
- Show Extended Targets;
- cache/version identity;
- abort/ignore superseded symbol requests;
- human-readable Copy Detail;
- bounded Expand All.

### UI-7 — regression, performance and exact-SHA cutover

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

The intended operator experience is:

```text
open Live UI
    ↓
see fresh Binance movers + BS status
    ↓
find ENTRY NOW / NEAR ENTRY / early Sonar opportunities
    ↓
click any coin
    ↓
01 understand current condition
02 confirm whether Sonar saw it early
03 know current actionability
04 know exactly what is missing if not actionable
05 see Signal only when a current plan actually exists
06 see Risk/Target only when valid geometry actually exists
    ↓
request deeper evidence only when needed
```

The Live UI should help the operator **filter and understand tradable candidates**, not make the operator decode internal telemetry while trading.
