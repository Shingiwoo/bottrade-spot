# SPOT V4 — FINAL LIVE UI SIMPLIFICATION PLAN

Date: 2026-10-01
Status: **FUI-0..FUI-8 COMPLETE / FINAL LIVE UI V3 DEPLOYED / PRODUCTION PASS**
Runtime baseline release: a8bd30547b60aa578d748b1ee6e1d6a563f93504
Git planning base: e21cab4c1e161cb6682b4325a52f07e528937782

## 1. Objective

Final Live UI is an operator decision surface, not a visualization of the internal BS machine.

Canonical operator workflow:

~~~
TEMUKAN COIN
→ FILTER COIN
→ KLIK COIN
→ PAHAMI KONDISINYA
→ PUTUSKAN MANUAL TRADE
~~~

Hard design principle:

~~~
DATA SISTEM BOLEH KOMPLEKS
UI LIVE HARUS SEDERHANA
~~~

This plan changes presentation/read-model composition only. It must not change BS decision authority, canonical READY ownership, admission/promotion gates, PAPER lifecycle, Telegram semantics, BE execution, live-order behavior, Sonar detector thresholds/capacity, or Fresh Rotation producer authority.

## Revision 3 — one-screen comparison board

The operator has now frozen a stricter visual requirement:

```text
ONE DESKTOP SCREEN SHOULD LET THE OPERATOR COMPARE:

Top Gainers
Top Losers
Trade Decision Board
Rotation Candidates
```

The four former decision tables:

```text
FAST 15–60m
MEDIUM 2–8h
HOLD / FRESH 8–24h
ROTATION / REPLACEMENT REVIEW
```

must be consolidated into one **Trade Decision Board** with mode/actionability filters. They must not return as separate root tables.

Canonical detailed specification:

`docs/plans/SPOT_V4_LIVE_UI_ONE_SCREEN_COMPARISON_BOARD_V3_20261001.md`

Where this V3 document conflicts with the earlier root-layout wording in this plan, **V3 wins**.

## 2. Final root architecture

The root Live surface contains one compact context header plus exactly four operator areas:

~~~
HEADER
BTC · USDT.D · MARKET freshness · BS freshness · OPEN count
navigation

1. MARKET MOVERS
2. ROTATION CANDIDATES   ← primary decision table
3. OPEN PAPER POSITIONS
4. CANDIDATE DETAIL
~~~

Data removed from root is **not deleted**. Sonar, horizon projections, rotation-review evidence, internal gate detail, provenance and research data remain available as inputs to the main table, Candidate Detail, or dedicated pages.

Root Live must no longer render standalone Sonar Current Pulse, Recent Strong Detection, FAST/MEDIUM/HOLD horizon tables, Rotation / Replacement Review large table, duplicate observation/debug/research surfaces, or the large operational KPI grid.

Dedicated /sonar, /observation, /performance, and /research pages remain intact.

---

# FUI-0 — CURRENT UI AUDIT

## 3. Current production identity

Read-only VPS audit at FUI-0 start:

~~~
Git main:
e21cab4c1e161cb6682b4325a52f07e528937782

production presentation:
a8bd30547b60aa578d748b1ee6e1d6a563f93504

UI model:
SPOT_V4_CANONICAL_PRESENTATION_V1

UI status:
FRESH

decision_authority:
NONE

BE connected:
FALSE
~~~

No runtime mutation was made during FUI-0.

## 4. Current root inventory

Current deployed root contains the header/large KPI summary, BTC/USDT.D reference, Sonar Current Pulse Top 8, Recent Strong Sonar, three Decision Horizon tables, Rotation / Replacement Review, Market Movers, Rotation Candidates, Open PAPER Positions, and Candidate Detail.

This is functionally rich but violates the final operator workflow because the primary decision table appears after multiple diagnostic/projection surfaces. The operator screenshot supplied for the redesign shows the same issue: substantial vertical space is consumed before Market Movers / Rotation Candidates / PAPER / Candidate Detail.

## 5. Current root API/request baseline

Key initial root requests currently are:

~~~
/api/latest
/api/v2/sonar?...pulse_only=true
/api/v2/sonar/recent-strong...
/api/v2/market-movers/live?top_n=10
~~~

Deep per-symbol Candidate Detail remains lazy and is not fetched until requested.

Eight-sample loopback audit:

~~~
resource                         bytes        p50
/                                15,001       2.26 ms
/api/latest                      4,545,573    263.69 ms
current Sonar                    28,313       6.47 ms
Recent Strong Sonar               8,068       3.08 ms
live movers                      76,846       11.44 ms

static app.js                    ~100,550 bytes
static app.css                    ~47,540 bytes
~~~

Approximate key first-load bytes excluding HTTP headers/favicon and before browser cache/compression: **~4.82 MB**.

The dominant cost is /api/latest.

### /api/latest size composition

~~~
market_movers              ~2,980,503 bytes
signal_history             ~1,270,084 bytes
rotation_candidates           ~61,738 bytes
candidates                     ~61,738 bytes
active_signals                 ~54,677 bytes
observation_active_signals     ~54,677 bytes
observation_monitoring         ~54,677 bytes
~~~

market_movers + signal_history alone are approximately **93.5%** of /api/latest.

Final root does not need full signal_history or the full producer market-mover rank index. This is the main FUI-8 payload optimization opportunity.

## 6. Current responsive/mobile audit

Current root contains wide tables with minimum widths including:

~~~
Horizon tables       ~1180 px
Rotation Review      ~1320 px
other root tables    ~980–1800 px depending surface
~~~

Current CSS provides horizontal scrolling/responsive fallbacks, so it is technically usable on smaller screens, but the final target is not merely scrollable. The final target is a shorter operator workflow with Market Movers, Rotation Candidates, Open PAPER, Candidate Detail, and compact horizontal filter bars.

No browser-render timing or real-device interaction timing was measured in FUI-0. Do not infer those metrics from server latency.

## 7. Data-source audit for final four surfaces

### Header

Already available:

- BTC price / 1H move from market_reference.
- USDT.D / 1H move from market_reference.
- BS source freshness from ui.source_evaluated_at / ui.served_at_utc.
- OPEN count from open_positions.
- Market freshness from /api/v2/market-movers/live freshness.

Large Universe/Prefilter/D1-4H/Flow/Observation cards are not required on final root.

### Market Movers

Current UI-5 backend already provides 1H / 4H / 1d Binance Spot rolling windows, Top Gainers / Top Losers, live freshness / stale state, one backend Binance connection, and zero browser Binance connections.

Final mover table can drop Δ Rank and internal mover State from primary columns and replace them with a compact BS State. Market Mover row click already routes to Candidate Detail.

### Rotation Candidates

Current candidate payload already contains enough raw evidence for most compact columns: symbol, status, BS blocker/read-model data, change 1H/4H/24H, RS24/RS7 vs BTC, flow, freshness, room, volume acceleration, taker ratio, structure 4H/1H. Sonar can be joined from the current Sonar read model.

Existing presentation helpers can be reused:

~~~
horizonExpectedStart()
horizonProjectionScore()
horizonPotential()
horizonTriggerHint()
detailActionability()
detailNextConditions()
rootBlocker()
bsDevLabel()
~~~

Important contract gap:

> Current rotation_candidates is explicitly PRE-SIGNAL and excludes promoted/canonical READY/Signal Dev rows.

Therefore a final table with an ENTRY NOW filter **cannot** be built from rotation_candidates alone.

The final decision board must use a deterministic presentation union:

~~~
PRE-SIGNAL rotation_candidates
+
current ready_pending_positions with valid current plan geometry
-
OPEN positions
~~~

It must **not** use active_signals as an ENTRY source. Current active_signals is a backward-compatible observation cohort and can contain economically CLOSED rows.

Recommended internal presentation name: ROTATION_DECISION_BOARD. Operator heading remains Rotation Candidates. No canonical ownership changes are implied.

### Open PAPER Positions

open_positions is already the correct economic owner cohort: position_state=OPEN.

Final compact columns:

~~~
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
~~~

Click keeps using Candidate Detail for the same symbol.

### Candidate Detail

UI-3/UI-7 already provide the correct semantic order:

~~~
01 Current Condition
02 Sonar / Early Detection
03 Actionability
04 Next Condition
05 Signal / Trade Plan    only with real plan geometry
06 Risk / Target / Room   only with real plan geometry
~~~

The next simplification is mostly default compactness: 01–04 short evidence visible immediately, no empty Entry/SL/TP cards for PRE-READY, Sonar compact summary inline, and deep Detection Evidence / Full Structure / Extended Targets lazy by section.

---

# 8. Final Rotation Candidates read model

## 8.1 Horizon filter

~~~
ALL
FAST 15–60m
MEDIUM 2–8h
HOLD 8–24h
~~~

A candidate may have evidence for more than one horizon.

Implementation model:

~~~
horizons[]      = all relevant horizon classes
primary_horizon = highest current presentation relevance
selected filter = changes ranking/view, not BS authority
~~~

For ALL, canonical/presentation rotation order remains the default ordering context.

## 8.2 Actionability filter

~~~
ALL
ENTRY NOW
NEAR ENTRY
WAIT
AVOID
~~~

Human-facing row status may use:

~~~
ENTRY NOW
NEAR ENTRY
WATCH
WAIT
EXTENDED
INVALID
~~~

Internal BS state remains secondary detail.

ENTRY NOW requires real current plan/geometry from canonical presentation data. Score, Sonar or horizon projection alone can never create ENTRY NOW.

## 8.3 Final columns

~~~
# | Coin | Status | Horizon | Expected Start | Potential |
Evidence | Next | Freshness | Detail
~~~

Remove from primary root table: generation_id; raw 24H/7D/D1 EMA50 columns; full room classification; raw multi-TF structures; all Sonar events; all blocker codes; P3/P4/P5/P6/P7/P8 internals; full liquidity metrics; full provenance. Those move to Candidate Detail.

## 8.4 Expected Start

Allowed operator labels:

~~~
ACTIVE NOW
<15m
15–30m
30–60m
1–2h
2–4h
4–8h
8–24h
UNKNOWN / BUILDING
~~~

Do not create false clock precision. Existing horizonExpectedStart() is a starting presentation model, not prediction authority.

## 8.5 Potential

For PRE-READY without causal plan geometry:

~~~
BUILDING
LIMITED ROOM
MEDIUM ROOM
HIGH ROOM
~~~

For a current READY plan with real geometry, a numeric move/target band may be shown only when directly derived from current plan targets.

Never convert room_to_30d_high_pct into an active target path.

## 8.6 Compact Evidence

Primary cell summarizes only RS, FLOW, SONAR and STRUCT. Immediate Flow has greater NEXT_MOVER relevance than reservoir flow, consistent with SOP v2.1.

## 8.7 Next

The field answers one operator question: **what must happen before I can act?**

Examples: Break + retest; Fresh 5M reclaim; 15M hold; Flow confirm; Fresh pullback; Avoid chase.

It must be a human projection of current blocker/next-condition evidence, not a raw internal gate-code dump.

---

# 9. SOP v2.1 alignment

Final UI preserves:

~~~
NEXT_MOVER != POTENTIAL_MOVER
Expected Start != Expected Move != Capture Horizon
Immediate Flow > Reservoir Flow for NEXT_MOVER
Active ignition can outrank latent fuel
Anti-chase always remains active
Continuous discovery continues while positions are OPEN
Rotation is opportunity-cost review, never automatic execution
~~~

The final root removes separate Sonar/Horizon/Rotation Review tables because they are inputs, not independent operator workflows.

Sonar remains sensor/evidence. Horizon becomes filter + ranking context. Rotation review becomes Candidate Detail context for an OPEN position.

---

# 10. Binance contract re-check — 2026-10-01

Official Binance Spot WebSocket documentation was re-checked before this FUI plan.

Current documented All Market Rolling Window Statistics stream:

~~~
!ticker_{windowSize}@arr
windowSize = 1h / 4h / 1d
update speed = 1000ms
only changed tickers appear in each array
~~~

Reference:
https://developers.binance.com/docs/binance-spot-api-docs/web-socket-streams

This remains compatible with the deployed UI-5 stateful backend merge cache. Final UI simplification does not require changing that market-data contract.

---

# 11. Implementation stages

One repair session is capped at 20 minutes. Every session stops and reports DONE / NOT DONE / NO REGRESSION or REGRESSION.

## FUI-0 — Audit current UI

Status: **COMPLETE**

Deliverables: root/data-source inventory, latency/payload baseline, mobile/wide-table risk, central-board source gap, canonical final plan. No runtime mutation.

## FUI-1 — Simplify root

Status: **SOURCE COMPLETE / NOT DEPLOYED**

- compact header;
- remove root Current Sonar table;
- remove root Recent Strong table;
- remove root three Horizon tables;
- remove root Rotation Review table;
- move Market Movers to first main section;
- retain only Market Movers / Rotation Candidates / Open PAPER / Candidate Detail;
- data producers/endpoints remain intact;
- no decision-logic mutation.

Acceptance: four main root areas only; nav pages intact; no BS/PAPER/BE mutation; Candidate Detail still selectable.

## FUI-2 — Rotation main table

- create one unified decision-board presentation read model;
- union PRE-SIGNAL rotation + current READY/PENDING plan rows;
- exclude OPEN rows from main board;
- implement horizon filter;
- implement actionability filter;
- compact final columns;
- human status mapping;
- compact Evidence and Next.

Hard gate: ENTRY NOW only from real current plan geometry. active_signals is NOT entry authority.

## FUI-3 — Universal click

Market Movers / Rotation Candidates / Open PAPER all select Candidate Detail. Selection persists safely across refresh and never synthesizes plan geometry.

## FUI-4 — Candidate Detail compact 01–04

Default visible: 01 Current Condition, 02 Sonar / Early Detection, 03 Actionability, 04 Next Condition. PRE-READY stops after 04.

## FUI-5 — Conditional 05–06

Render only with valid current canonical plan: 05 Signal / Trade Plan and 06 Risk / Target / Room. No empty Entry/SL/TP placeholders.

## FUI-6 — Lazy deep detail

Replace monolithic deep UX with explicit section actions: Show Detection Evidence, Show Full Structure, Show Extended Targets. Reuse bounded backend projection and stale-request guards. No all-market deep fetch. Expand All is removed unless later evidence proves it useful.

## FUI-7 — Copy Detail + Clear

Keep Copy Detail and Clear. Copy remains human-readable and conditional on actual available sections.

## FUI-8 — Performance pass

Measure and optimize initial API request count, root decision payload bytes, /api/latest dependency, live mover freshness, Candidate Detail lazy request behavior, desktop overflow, and mobile workflow.

Current evidence strongly supports removing full /api/latest from the final root path or replacing it with a compact server projection, because ~93.5% of the payload is full market_movers + signal_history.

Performance acceptance target:

~~~
root must not transfer full signal_history
root must not transfer full market_movers rank index
compact decision payload target < 500 KB uncompressed
no browser Binance fan-out
deep detail remains per-symbol lazy
~~~

If this cannot be met without changing BS authority, stop and document rather than coupling presentation to BS mutation.

## FUI-9 — Exact-SHA deploy + docs

Use the established Git-first deployment pattern:

~~~
merged Git SHA
→ detached exact-SHA validation
→ immutable presentation release
→ presentation-only service restart
→ HTTP/feature/performance acceptance
→ rollback receipt
→ final Git documentation closeout
~~~

No mutable-worktree deployment.

---

# 12. Final acceptance

Live UI is complete only when the operator can:

~~~
OPEN LIVE
→ see Market Movers
→ see one primary candidate list
→ optionally filter FAST / MEDIUM / HOLD
→ optionally filter ENTRY / NEAR / WAIT / AVOID
→ click a coin
→ within ~5–10 seconds understand:
   current condition
   whether Sonar detected it
   whether it is actionable
   what must happen next
   current signal if one really exists
   risk/targets if geometry really exists
~~~

The operator must not need to understand P3/P4/P5/P6/P7/P8 or internal producer topology to use Live UI.

# 13. FUI-0 final status

~~~
FINAL_STATUS = PASS_FUI0_AUDIT_AND_PLAN
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
BS_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
NEXT_SESSION = FUI-1_SIMPLIFY_ROOT
~~~

---

# 14. FUI-1 implementation checkpoint — 2026-10-01

Implementation base:

~~~
BASE_SHA = 3f7fbab794ffb666c760addafa19172d13e4cfea
RUNTIME_CHANGE = NO
SERVICE_RESTART = NO
~~~

Source root has been simplified to:

~~~
compact context header
→ Market Movers
→ Rotation Candidates
→ Open PAPER Positions
→ Candidate Detail
~~~

Compact header now contains only BTC/USDT + 1H, USDT.D + 1H, Market freshness, BS freshness, and Open PAPER count.

Removed from root DOM: large operational KPI grid, Sonar Current Pulse Top 8, Sonar Recent Strong Detections, three Decision Horizon tables, and Rotation / Replacement Review.

The underlying JS read models and read-only endpoints remain present. Sonar current/recent data continues to be available as evidence for Candidate Detail and later FUI stages. Horizon and rotation-review functions remain source-available and were not promoted to trading authority.

`renderMeta()` is now DOM-optional for removed legacy metric IDs. Market stream freshness is mirrored into the compact header from the existing UI-5 mover read model; no new Binance connection/request was added.

Asset versions:

~~~
app.js  = 10a29
app.css = 10a28
~~~

Focused compatibility gate:

~~~
FUI-1 + UI-1..UI-7 + Sonar + BTC-resilience related tests = 68/68 PASS
node --check app.js = PASS
python compile = PASS
git diff --check = PASS
~~~

Isolated loopback source preview:

~~~
root HTML bytes = 8,854
prior deployed root HTML bytes = 15,001
primary panel count = 4
Market Movers = PRESENT
Rotation Candidates = PRESENT
Open PAPER Positions = PRESENT
Candidate Detail = PRESENT
standalone Current Sonar = ABSENT
standalone Recent Strong = ABSENT
standalone Decision Horizons = ABSENT
standalone Rotation Review = ABSENT
all primary navigation links = PRESENT
canonical UI model/status = SPOT_V4_CANONICAL_PRESENTATION_V1 / FRESH
decision_authority = NONE
browser Binance connections = 0
~~~

The isolated mover WebSocket was still in startup/recovery state at the instant of preview; FUI-1 does not modify the mover backend. Production remains on the previously verified UI-8 runtime.

Production remains unchanged:

~~~
presentation/current = a8bd30547b60aa578d748b1ee6e1d6a563f93504
~~~

Next session:

~~~
FUI-2A — ONE-SCREEN COMPARISON LAYOUT
~~~

Do not build another large standalone horizon dashboard.

FUI-2A must preserve the FUI-1 simplification and introduce:

~~~
Market Movers
  ├─ Top Gainers
  └─ Top Losers

Comparison Row
  ├─ Trade Decision Board
  └─ Rotation Candidates
~~~

The Trade Decision Board then continues in FUI-2B using the presentation-only union:

~~~
rotation_candidates
+ current ready_pending_positions
+ open_positions as ROTATION CONTEXT ONLY
- open_positions as fresh-entry candidates
~~~

Hard rules:

~~~
active_signals is never ENTRY authority
ENTRY NOW requires real current plan geometry
Sonar / horizon / mover rank never create READY
the old FAST/MEDIUM/HOLD/Rotation tables stay absent from root
~~~

Detailed V3 contract:
`docs/plans/SPOT_V4_LIVE_UI_ONE_SCREEN_COMPARISON_BOARD_V3_20261001.md`

---

## Production closeout — 2026-10-01

- Final Live UI V3 deployed at exact immutable SHA `39cef3323544bdf27e0e3023af4b9a620c19ebfc`.
- Previous production presentation: `4388badf404322f3072fd3e8878c0c29f17acc40`.
- Cutover receipt: PASS; stage/release parity 21/21 PASS; final regression 150/150 PASS.
- Root compact read-model remains below 500 KB and presentation-only.
- `fresh-rotation-web.service` restarted; Unified BS and Signal Dev did not restart; BE timers remain 0.
- Canonical release closeout: `docs/releases/SPOT_V4_FINAL_LIVE_UI_V3_FUI8_CLOSEOUT_20261001.md`.
- Later docs-only commits do not change the deployed source SHA and do not require redeployment.
