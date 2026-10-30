> **2026-10-30 P5-B in-freeze promotion:** Target/Exit and PAPER semantics were explicitly validated/promoted inside existing M20/M21/M22 components: 60% TP1, 20% TP2, 20% runner for new plans. This does not add a component, service, timer, database, lifecycle owner, or READY authority. Historical immutable plans remain unchanged.

# BOTTRADE-SPOT — FINAL UNIFIED SYSTEM ARCHITECTURE FREEZE V1

## Pembatasan tambahan dari owner — 24 Oktober 2026

**Absolute existing-only rule:** Tidak ada sistem baru, fitur baru, modul fungsional baru, service/timer/feeder/gateway/pipeline baru, meskipun dengan persetujuan atau dibungkus sebagai perbaikan. Semua permintaan di luar sistem dan modul yang telah ada harus DITOLAK. Prioritaskan perbaikan existing, informasi akurat, dan READY valid sesuai kontrol trading yang sudah ada. Klausul lebih longgar di bawah tentang amendment dan "internal module/file additions" tidak memberi pengecualian terhadap larangan keras ini. Rincian wajib: \`AGENTS.md\` dan \`docs/canonical/CHANGE_CONTROL.md\`.


**Status:** FINAL_ARCHITECTURE_FROZEN / CANONICAL_DESIGN (documentation only)  
**Date:** 2026-10-09  
**Scope:** Shingiwoo/bottrade-spot (BS); boundary with Shingiwoo/Bottrade-execute (BE)  
**Change ID:** BS_FINAL_ARCHITECTURE_FREEZE_V1_20261009  
**Decision:** NO_NEW_LOGICAL_COMPONENTS / COMPLETE_AND_OPTIMIZE_EXISTING_COMPONENTS_ONLY

> This document freezes **what the system is allowed to consist of**, not a claim that every target capability is deployed. Active runtime authority is still governed by docs/canonical/SECTOR_REGISTRY.md, exact deployed Git SHA, receipts and causal activation gates. No research stream is promoted by this document.

## 1. Final product objective

BS is **one integrated Spot trading decision system**, not parallel screeners or independent signal engines.

BS must discover useful opportunities early enough, choose the tradable market/window and coin, select an entry action, estimate causal expected remaining move and realistic capture, produce a complete versioned/immutable trade plan, and measure economic outcome and missed opportunities.

BE executes an already-authorized immutable BS plan. BE does not perform independent coin/strategy selection or redesign BS entry, invalidation, targets or exit. The separately operator-authorized Custom Signal route in BE remains a distinct established source; it does not grant any BS research signal canonical READY authority.

**Success is not signal count or research dataset size.** Evidence must improve early detection, timely/valid READY conversion, false-negative rate, capture after fees/slippage, expectancy and capital efficiency without violating risk or causal boundaries.

## 2. Frozen end-to-end topology

~~~text
EXISTING MARKET / INTELLIGENCE / HISTORICAL EVIDENCE
Binance Spot, BTC, USDT.D, macro, closed OHLCV/trades, liquidity,
relative strength, taker flow, sector/capital rotation, external intel,
historical observations and account-performance read models
                             |
                             v
UNIFIED DISCOVERY / EARLY DETECTION
Pure BS + Fresh Rotation + FAST Strength + existing Major Mover,
Sonar, external and rotation evidence (evidence sources; not READY owners)
                             |
                             v
PERSISTENT UNIFIED OPPORTUNITY
one opportunity/episode lineage; provenance, dedup, priority,
first-seen evidence, lifecycle and generation history
                             |
                             v
MARKET CONTEXT / WINDOW DECISION
BTC and regime, relative strength, liquidity/flow,
existing USDT.D and rotation evidence under current authority rules
                             |
                             v
LANE -> STRATEGY FAMILY -> MOVEMENT PROFILE
FAST / MEDIUM / SWING; existing 14 Strategy Matrix cells;
existing Rise/Movement Profiles
                             |
                             v
CAUSAL STRUCTURE / SETUP / GENERATION
CHoCH/BOS, HH/HL, EMA, S/R, FVG/reclaim/retest,
exact-identity requalification, persistent thesis and fresh generation
                             |
                             v
ENTRY PLANNER / EXPECTED REMAINING MOVE / REALISTIC CAPTURE
DIRECT_ENTRY / BREAKOUT_CONFIRMATION / LIMIT_RETEST /
PULLBACK_ZONE / RECLAIM_RETEST / WAIT / SKIP as applicable
                             |
                             v
FINAL QUALIFICATION -> TARGET / EXIT PLAN
structural invalidation, risk, liquidity, anti-chase, exchange feasibility,
causal TP ladder, allowed exit profile, capital priority
                             |
                             v
ONE CANONICAL READY AUTHORITY / IMMUTABLE BS PLAN
                             |
                  +----------+-----------+
                  |                      |
                  v                      v
       SIGNAL DEV PAPER             BE HANDOFF
       + TELEGRAM / UI              (separate authorized cutover)
                  |                      |
                  v                      v
       PAPER lifecycle            BE order/fill/exit/reconciliation
                  +----------+-----------+
                             |
                             v
EXISTING OBSERVATION / RESEARCH / PERFORMANCE FEEDBACK
A1/A2/A3/A4 historical/forward evidence, false negatives,
TP1-first/STOP-first, MFE/MAE, timing, realistic and realized capture
                             |
                             v
REVIEW EXISTING RULE -> KEEP / REPAIR / PROMOTE / RETIRE
(with frozen cohorts, holdout, forward evidence and change control)
                             |
                             +----> SAME EXISTING SECTOR OWNERS
~~~

**Exactly one decision owner per canonical sector.** Every sensor/research/UI component is subordinate to an existing stage, never an additional independent trading authority. Observation/Research are a feedback loop, NOT another production plan producer.

## 3. Frozen component inventory (logical components, not file count)

The following is the **complete permitted functional architecture**. An implementation may have many functions/files internally; these do not become new architectural components.

| # | Frozen component / sector group | Included existing capabilities | Decision boundary |
|---|---|---|---|
| 1 | Market Data & Intelligence | Binance public Spot, shared historical data, BTC/USDT.D, macro, closed candles, trades/depth, taker flow, RS, external intelligence, sector/capital rotation, read-only account facts | Evidence only |
| 2 | Unified Discovery & Early Detection | Pure BS, Fresh Rotation, FAST Strength ingress, Major Mover precursors, existing Sonar/early evidence | Propose source-identified candidates; no separate READY |
| 3 | Persistent Unified Opportunity | Exact opportunity/episode ID, source provenance, timestamps, lifecycle, identity continuity, dedup, ranking/priority, history | One opportunity registry |
| 4 | Market Context & Window Decision | Regime, BTC context, RS, liquidity/flow, required-vs-telemetry freshness, rotation hints | One market-context authority |
| 5 | Lane, Strategy & Movement Profile | FAST/MEDIUM/SWING, existing 14 Strategy Matrix cells, existing Rise/Movement Profiles | Per-sector explicit promotion; null when unpromoted |
| 6 | Causal Structure, Setup & Generation | CHoCH/BOS, HH/HL, EMA, S/R/FVG, trigger/retest, parent thesis, generation persistence, rearm | One generation/lifecycle authority |
| 7 | Entry Planner, Remaining Move & Capture | Entry NOW/LIMIT/WAIT/SKIP, 15M/5M timing where causal, A2/A3 expected move evidence, current executable location, remaining move | Valid entry decision, not future-data inference |
| 8 | Final Qualification, Target & Exit | Structural SL, risk/RR, liquidity, anti-chase, Binance filters, dynamic targets and existing profile-exit research | Only promoted policy may affect canonical plan |
| 9 | Canonical READY & Immutable BS Plan | Exact opportunity+generation plan, unique READY owner, versioned immutable fields, locked source/plan hash, canonical feed | Sole BS READY authority |
| 10 | Signal Dev PAPER & Presentation | Paper admission/fills/economic close, Telegram, Signal Performance, UI pages | PAPER/presentation only; no BS thesis mutation |
| 11 | BE Handoff & Exchange Execution | Existing BS→BE transport/contract and separate Bottrade-execute account routing, order/fill/exit/reconciliation | Execution only; authorized cutover required |
| 12 | Observation, Research & Outcome Intelligence | Existing /observation and /research, A1/A2/A3/A4, Strategy/Entry/Profile replay, false negatives, timed conversion, realized PnL/capital analysis, governance review | Evidence/review only; no automatic promotion |

These twelve **groups aggregate the sectors already defined** by SYSTEM_CONTRACT and SECTOR_REGISTRY. They do not establish twelve new owner processes, daemons, schemas, APIs or schedulers. Sector Registry is authoritative about which existing owner currently holds each decision.

Sonar, Capital Rotation, Market Movers, FAST Strength and External Intelligence may provide context to existing sectors **only through causal, explicitly contracted evidence**. None may spawn a parallel READY, independent execution authority or replacement trade-plan producer.

## 4. Frozen trading taxonomy

- Lane: **FAST, MEDIUM, SWING** — no fourth lane.
- Existing 14 strategy cells:
  - FAST: BREAKOUT, PULLBACK, MOMENTUM, REVERSAL_EXHAUSTION.
  - MEDIUM: BREAKOUT, PULLBACK, MOMENTUM, TREND_FOLLOWING, REVERSAL_EXHAUSTION.
  - SWING: BREAKOUT, PULLBACK, MOMENTUM, TREND_FOLLOWING, REVERSAL_RECLAIM.
- Profile families are the **already researched** movement-character profiles (FAST_EXPLOSIVE, PULLBACK_EXPANSION, CONTINUATION_TREND, SWING_EXPANSION, MAJOR_MOVER_CANDIDATE, REVERSAL_IGNITION, DELAYED_IGNITION). Existing evidence determines whether individual profile policies may be used; labels are not unconditional BUY gates.
- Strategy != Lane != Setup != Entry Method != Exit Profile.
- Lane capture objectives for **future design/calibration** are defined by LANE_CAPTURE_OBJECTIVES_V2: FAST ~2–12h / +4–10%; MEDIUM ~1–2d / +20–40%; SWING up to ~7d / +50–100%+. These are objectives, not guarantees or automatic target prices. The historical A1 bands remain frozen, not retrospectively rewritten.
- Existing default canonical runtime rules (including nullable Strategy/Profile, current TP1/2R, FULL_TP1_V1 and lane-specific milestone caps) remain unchanged until specifically validated and promoted **within the frozen components**.

## 5. Causal identity and lifecycle invariants

1. **Opportunity ID** identifies a discovery/thesis episode; **Generation ID** identifies an entry attempt; **Plan hash/signal ID** identifies its immutable decision and PAPER representation. No symbol-only joins across different generations.
2. WAIT/RETEST must remain observable and persistent; no artificial global setup timeout. Generation reset/rearm needs new causal evidence and fresh geometry. Previous STOP_FIRST stays a loss, not rewritten as a later win.
3. The Sonar→Generation request is **internal integration of components #2/#6**, not a new independent decision engine. It must bind actionable Sonar decision + current FAST Strength episode + exact existing Opportunity; stale/missing evidence and chase stay fail-closed. Sonar does not manufacture READY.
4. Timely entry must be assessed using closed point-in-time evidence; initial/setup/continuation/reentry use their existing validated timing contract. Do not make 15M universal for SWING.
5. A minimum +4% TP1 objective is **not** automatically a static distance-to-resistance hard rejection. TP geometry, structural barriers, executable ask/VWAP, risk, RR and anti-chase remain separately verified.
6. Immutable READY does not authorize PAPER or LIVE orders by itself. Paper admission, BE Demo, Live, and operator-approved custom execution remain distinct authorization domains.
7. Evaluate detection outcomes separately from trade-plan TP1-first/STOP-first and realized economic outcome; use frozen cohort, temporal holdout, fee/slippage, capital constraints, independent observation units and proper denominators. No outcome leakage into a causal decision.

## 6. STRICT FREEZE — future change policy

**Forbidden without an explicit new owner decision to amend this freeze:**

- A thirteenth logical component/sector group, fourth Lane, fifteenth Strategy Matrix cell or unrelated new strategy family.
- Another independent screener, signal engine, READY owner, strategy planner, separate PAPER owner, overlapping BE execution engine or autonomous research-to-trading path.
- Additional permanent research collector/observer, shadow pipeline, autonomous scheduler/timer, data silo or separate dashboard that duplicates an existing component.
- Rebranding a new subsystem as an 'overlay', 'adapter', 'version 2', 'bridge', 'pilot', or 'shadow' to circumvent this prohibition.
- Turning PASS tests, observed +4/+10/+20% MFE, or a ready-for-review indicator into automatic promotion.
- Disabling protective validations or forcing trades/READY simply to improve signal density.

**Allowed inside existing components:**

- Bug fixes, missing field/source integration, data freshness and provenance repair; consolidate duplicate storage/schedulers and retire superseded components.
- Improving coverage, timing, CPU/memory efficiency, persistence, admission, ranking, entry and risk logic; adding tests or **internal code/files necessary to implement the same existing component**.
- Consuming existing historical research and Observation/Research findings to improve an existing sector; controlled challenger evaluation **within existing research infrastructure**, with declared stop/review gates and no duplicate long-lived collector.
- Promoting existing Strategy/Profile/Expected Move/Target/Exit capability only via independent evidence, regression, risk checks, canonical change control and exact deployed runtime parity.

A suggestion requiring any prohibited item is **out of scope and should be rejected**, not silently implemented. An architectural amendment requires a new **explicit user authorization**, documented rationale, supersession and its own Git review; no automated agent or routine optimization may amend this freeze.

## 7. Current implementation truth at freeze (NOT completion claims)

Read-only checks on 2026-10-09:

- Git main at freeze preparation: 28aebc7fbdf0af798b224848a665763a5bd6e857.
- Unified BS systemd timer and Canonical Signal Dev PAPER timer active on Spot VPS; currently owned by separate systemd services.
- Pure BS/Fresh Rotation→Unified Opportunity→Market Context→Generation→Entry→Qualification→Target/Exit→Canonical READY operates, but Strategy and Profile are **not** promoted canonical authorities.
- Sonar/FAST Strength, Observation/Research and forward evidence already operate; PR #942 Sonar→Canonical Generation integration and #1054 read-only acceptance source are merged in Git but Sonar Generation Request is **not deployed in inspected active application**. Blocked S8 root cutover procedure must not be reused.
- Canonical READY registry and PAPER historical ledger exist, but a Canonical READY record does not imply contemporaneous PAPER admission or actual BE execution. BE Unified READY handoff is **not** authorized/connected.
- S8, Strategy/Profile promotion, profile exit/runner and other incomplete capabilities are **backlog within these same frozen components**, not reasons to invent new ones.
- Existing research dispositions (including PR-I SGT3/R1 retire; R2/R3/R4 merge into Unified BS; R4.1/R5 retire) remain in force. Do not resurrect retired schedulers as new components.
- Git main is not proof of deployed code. Exact runtime SHA, deployment receipts and blob parity win for operational assertions.

## 8. Fixed improvement workflow and acceptance

For **every future change**:

1. Identify one of components #1–#12 and existing sector owner. State the user/business problem, exact historical evidence, affected causal IDs and frozen baseline.
2. Reuse existing modules, data/research, policies, scheduler and UI. No independent new component. No rerun of settled research without a concrete contradictory datum.
3. Make one bounded behavior change and assess expected impact on both positive and negative controls. Protect existing READY, ledger, stop and source provenance; preserve other users/services.
4. Validate regression, causal replay / independent cohort as required, then Git documentation, reviewed PR, exact-SHA deploy and runtime parity. No source merge is operational acceptance.
5. Compare **early detection → timely READY → feasible fill → economic capture** with unchanged denominators and risk gates. Close each item as COMPLETE, REPAIR, KEEP_UNTIL_DECLARED_GATE or RETIRE.
6. **Repair sessions remain limited to 20 minutes each**; stop and report DONE/PENDING if time runs out. Historical exploration/search is NOT subject to this repair-session limit.

**Documentation-only freeze acceptance:** no strategy/entry/target/exit/READY/PAPER/BE mutation, no database, systemd, VPS source deploy, service restart, API schema, Binance order or live-mode change.

## 9. Normative references / precedence

- This file: **final permitted architecture and no-new-component policy**.
- docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md: business objective and success criteria.
- docs/canonical/SYSTEM_CONTRACT.md: detailed pipeline/sector semantics.
- docs/canonical/SECTOR_REGISTRY.md: **current** individual authorities, including unpromoted sectors.
- docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md: new-design capture objectives.
- docs/canonical/CHANGE_CONTROL.md: validation, promotion, exact SHA and rollback.
- docs/canonical/sectors/BE_HANDOFF.md: BS/BE division.
- docs/releases/SPOT_V4_PR_I_LEGACY_RESEARCH_SCHEDULER_CLEANUP_20261003.md: retired research ownership.
- docs/plans/SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_S8_CUTOVER_20261008.md: Sonar bridge is **not yet runtime accepted**.

If a historic roadmap proposes another standalone long-lived collector, sector or subsystem, **this final architecture freeze takes precedence over that proposal**. It does **not** override safety gates, historical outcomes or existing unpromoted status.
