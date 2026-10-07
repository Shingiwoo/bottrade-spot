# Spot V4 — Confluence Thesis Layer Implementation Plan V1

Status: PLAN ONLY / NO CODE OR RUNTIME MUTATION  
Date: 2026-10-06

## 1. Objective

Build one BS-facing evidence reconciliation / thesis layer that reuses the existing Spot V4 pipeline and SOP Analysis Data Packet instead of creating a parallel analysis engine.

For every candidate, the layer must answer:

1. What is the current directional thesis?
2. What phase is price in now?
3. Which evidence confirms the thesis?
4. Which evidence contradicts it?
5. On which timeframe does each confirmation/contradiction occur?
6. Which contradictions are blockers versus acceptable context?
7. Is the move more likely continuation, healthy pullback, bounce, correction, trend failure, reversal, or no-edge?
8. What minimum trigger is still missing before entry becomes valid?

The design must follow SOP-ANALISIS-CRYPTO-v2.1.md, preserve minimum-sufficient-confirmation semantics, and avoid requiring every indicator on every timeframe to be bullish at the same time.

## 2. Core principle

Indicators are not independent voting signals.

Intended model:

    MARKET REGIME / BTC / USDT.D
            ↓
    HTF STRUCTURE
            ↓
    TRENDLINE / CHANNEL + HORIZONTAL S/R
            ↓
    1H / 15M STRUCTURE
    CHoCH / BOS / reclaim / retest
            ↓
    MOMENTUM
    EMA / RSI / MACD
            ↓
    PARTICIPATION / FLOW
    Volume / RVOL / taker / OI / funding / spot-vs-futures / order book
            ↓
    5M EXECUTION PRECISION
            ↓
    EVIDENCE RECONCILIATION
            ↓
    THESIS + CONFLICTS + NEXT VALID TRIGGER

The layer must never reduce this to:

    N indicators bullish = BUY

Every evidence item is interpreted in its role, timeframe, market phase, and causal timestamp.

## 3. Existing components that MUST be reused first

Before any new implementation, each session must prove whether an existing producer/consumer already provides the required field.

Known existing areas to inspect/reuse:

- Unified Opportunity / Generation identity
- exact generation_instance_id
- entry_policy_id / entry_plan_id
- canonical READY plan provenance
- SOP Analysis Data Packet
- causal OHLCV
- EMA13 / EMA21 / EMA50
- RSI
- ATR
- HH / HL / LH / LL
- CHoCH / BOS structure inputs
- structural support / resistance
- room and anti-chase rules
- volume / RVOL
- taker flow
- open interest
- funding
- spot-vs-futures evidence
- order-book evidence
- relative-strength / market-regime context where already available
- Trendline20 / MTF Trendline Stack from prior V3/V4 research
- Sonar S4 generation → entryable timing evidence

Do not duplicate any of these producers.

New code is allowed only when Session 1 proves a required SOP field is missing.

## 4. Evidence contract

Every evidence item must expose at minimum:

    evidence_name
    source
    timeframe
    observed_at
    value
    state
    role
    supports_thesis
    contradicts_thesis
    confidence / quality if source already exposes it
    reason

Allowed evidence states:

    CONFIRM
    CONTRADICT
    NEUTRAL
    DEVELOPING
    UNAVAILABLE

Allowed roles:

    HARD_REQUIREMENT
    CONFIRMATION
    CONTEXT_RISK_MODIFIER

This distinction is mandatory.

A CONTRADICT on a context/risk modifier is not automatically a hard block. A failed hard requirement remains a block.

## 5. Working timeframe ownership

The exact final mapping is frozen only after Session 1 audits current code, but the working SOP-aligned hierarchy is:

| Layer | Primary TF | Secondary TF | Purpose |
| --- | --- | --- | --- |
| Macro / market regime | D1 / 12H / 4H | 1H | broad risk and directional environment |
| Major coin structure | 4H / 1H | D1 | trend / range / reversal structure |
| Setup authority | 1H | 4H | setup validity and structural context |
| Primary entry structure | 15M | 1H | pullback completion, reclaim, CHoCH/BOS, retest |
| Execution precision | 5M | 15M | micro structure, reacceleration, execution timing |
| Trendline / channel | 4H / 1H / 15M | 5M | trend integrity, dynamic S/R, pullback/bounce location |
| Horizontal S/R | 4H / 1H / 15M | 5M | static location, room, invalidation |
| Momentum | 4H / 1H / 15M / 5M | D1 | expansion, cooling, reset, reacceleration |
| Volume / flow | 1H / 15M / 5M | 4H | participation and confirmation |
| Entry quality | 15M / 5M | 1H | anti-chase, room, causal trigger |

The implementation must preserve the rule that 1H is not automatically a universal timing hard blocker.

## 6. Thesis states

Initial descriptive thesis vocabulary:

    TREND_CONTINUATION
    PULLBACK_HEALTHY
    BOUNCE_DEVELOPING
    BOUNCE_CONFIRMING
    REACCELERATION_CONFIRMED
    CORRECTION_RISK
    TRENDLINE_BREAK
    FAILED_RECLAIM
    STRUCTURE_REVERSAL
    RANGE_NO_EDGE

No state may become canonical READY authority until historical and forward evidence passes promotion criteria.

## 7. Required thesis output

    directional_thesis
    phase
    market_regime

    evidence_by_timeframe:
      4H
      1H
      15M
      5M

    confirmations[]
    contradictions[]
    blocking_conflicts[]
    non_blocking_risks[]

    trendline_state
    support_resistance_state
    structure_state
    momentum_state
    volume_flow_state
    relative_strength_state

    next_valid_trigger
    invalidation
    entry_mode
    decision_state

    exact_identity:
      opportunity_id
      generation_instance_id
      entry_plan_id

The first implementation is shadow/research only.

# Session plan

Every implementation session is capped at 20 minutes maximum.

At timebox end, stop even if incomplete. Commit either a completed session artifact or a clearly labelled checkpoint with completed / incomplete items. No session may silently spill into the next one.

## Session 1 — Existing-code inventory and authoritative gap matrix

### Goal

Prove exactly what already exists before writing implementation code.

### Work

Audit latest main, runtime artifacts, canonical docs, and SOP v2.1.

Map each required evidence family:

- structure / HH-HL-LH-LL
- CHoCH / BOS
- horizontal S/R
- trendline / channel
- EMA13/21/50
- RSI
- MACD
- ATR
- volume
- RVOL
- taker
- OI
- funding
- spot-vs-futures
- order-book
- BTC / ETH / BTC.D / USDT.D context
- relative strength
- anti-chase
- room
- exact generation / entry-plan identity

For every field record:

    REQUIRED_BY_SOP
    EXISTING_PRODUCER
    CURRENT_CONSUMER
    CURRENT_SCHEMA_FIELD
    TIMEFRAME
    CURRENT_AUTHORITY
    FRESHNESS
    STATUS:
      REUSE
      WIRE_ONLY
      MISSING
      CONFLICTING_CONTRACT

Special audit:

1. Locate and verify prior Trendline20 / MTF Trendline V3/V4 implementation.
2. Prove whether it can be reused without changing semantics.
3. Verify whether MACD multi-TF truly is missing from the current packet.
4. Reconcile any canonical documentation conflict on 1H authority.

### Deliverable

SPOT_V4_CONFLUENCE_EVIDENCE_GAP_MATRIX_V1.md

### Exit criteria

- every SOP evidence family mapped
- no unknown producer for any field labelled REUSE
- all real gaps explicitly listed
- zero runtime mutation

### Stop condition

If existing implementation cannot be confidently identified within the timebox, stop and document unresolved paths. Do not implement a replacement.

## Session 2 — Evidence reconciliation schema and ownership contract

### Goal

Define the contract before changing producers.

### Work

Create a versioned shadow schema for evidence reconciliation.

Freeze:

- evidence item fields
- evidence states
- evidence roles
- timeframe ownership
- contradiction semantics
- blocker versus non-blocker semantics
- exact identity requirements
- freshness/staleness behavior
- unavailable-data behavior

Mandatory semantics:

    UNAVAILABLE != CONTRADICT
    NEUTRAL != CONFIRM
    DEVELOPING != CONFIRM
    CONTEXT CONTRADICTION != HARD BLOCK

### Deliverable

Schema + contract tests only.

### Exit criteria

- schema deterministic
- exact generation identity required
- no score/vote implementation
- no READY/Telegram/BE effect
- tests PASS

## Session 3 — Reuse Trendline MTF + bounce/location evidence

### Goal

Bring the already-developed trendline research into the shadow evidence contract without rebuilding it.

### Work

Reuse prior Trendline20 / MTF stack logic.

For each relevant TF expose:

    trendline_available
    trend_direction
    trend_slope_normalized
    upper/lower line state
    supportive
    adverse
    break_confirmed
    reclaim_confirmed
    retest_hold
    failed_retest
    distance_to_line

Combine descriptively with existing horizontal S/R:

    dynamic_support + horizontal_support
    dynamic_resistance + horizontal_resistance

Add bounce/location evidence:

    TOUCH
    HOLD
    RECLAIM
    RETEST_HOLD
    FAILED_RECLAIM
    BREAKDOWN

No touch-trendline-equals-BUY behavior is permitted.

### Deliverable

Trendline/bounce evidence adapter + tests.

### Exit criteria

- reuses existing research logic
- no duplicate Trendline engine
- no canonical entry gate
- exact causal cutoff maintained
- tests and historical fixture parity PASS

## Session 4 — Complete SOP Analysis Data Packet gaps

### Goal

Fill only evidence fields proven missing by Session 1.

### Expected work

If MACD remains the confirmed gap, add causal multi-TF:

    MACD(12,26,9)
    macd_line
    signal_line
    histogram
    histogram_direction / acceleration
    state

Do not implement another RSI/EMA/volume/OI/taker engine if existing fields are already available.

Wire existing volume/RVOL, taker, OI, funding, spot-vs-futures, order book, relative strength and market-regime evidence into the reconciliation schema with provenance and timeframe.

Interpretation examples:

    price up + volume up
      = participation confirmation

    price down during pullback + volume down
      = healthy-pullback confirmation

    price down + selling volume expansion
      = correction-risk confirmation

    price up + declining participation
      = exhaustion warning

    OI increase
      = context only until interpreted with price + flow

### Deliverable

SOP Packet schema extension only for confirmed gaps + adapters for existing fields.

### Exit criteria

- SOP-required evidence availability complete or explicitly unavailable
- causal timestamps
- no duplicated upstream calculations
- packet remains evidence provider, not decision engine

## Session 5 — Shadow thesis / confluence reconciler

### Goal

Combine evidence semantically.

### Work

Implement shadow-only resolver producing thesis states.

Healthy bullish pullback example:

    4H HH/HL intact
    1H bullish structure intact
    trendline support holds
    horizontal support confluence
    15M correction not structurally broken
    pullback volume contracts
    momentum cooling/resetting
    → PULLBACK_HEALTHY

Bounce developing:

    support/trendline location valid
    15M reclaim developing
    5M CHoCH present
    volume/RVOL not yet expanded
    → BOUNCE_DEVELOPING

Reacceleration confirmed:

    15M reclaim / BOS
    5M micro-HL + BOS
    volume or buyer flow expands
    anti-chase passes
    room remains adequate
    → REACCELERATION_CONFIRMED

Correction risk:

    trendline break
    failed reclaim
    1H/15M structural damage
    selling volume expansion
    → CORRECTION_RISK

Critical rule: do not require all indicators to agree. The resolver must output unresolved conflicts and the next evidence needed.

### Deliverable

Shadow thesis module + deterministic fixtures.

### Exit criteria

- produces thesis + phase + confirmations + contradictions
- blocking and non-blocking conflicts separated
- minimum-sufficient-confirmation preserved
- no canonical decision authority

## Session 6 — Historical causal validation

### Goal

Verify that the thesis layer describes known market behavior correctly before forward promotion.

### Work

Replay existing positive and negative fixtures, including:

- FAST momentum / explosive
- continuation
- pullback
- swing
- reversal/exhaustion
- delayed/retest cases
- known early-entry regression cases

Measure:

    thesis before movement
    phase transitions
    false continuation
    false correction
    bounce detection latency
    trendline break / reclaim behavior
    15M vs 1H timing
    5M execution timing
    conflict resolution

Historical exact-lineage limitations must be documented; do not fabricate generation identity where the old freeze does not contain it.

Timing subproblem guardrails remain:

    candidate recall = 100% via fallback
    Control TP1 -> early-policy SL regression = 0
    TP1-first early >= Control
    SL-first early <= Control
    median MAE deterioration <= 0.5pp
    median MFE deterioration <= 0.5pp

### Deliverable

Historical scorecard + failure-case appendix.

### Exit criteria

- no threshold tuning after outcome reveal
- regressions explicitly listed
- no promotion based only on descriptive wins

## Session 7 — Exact-identity forward shadow validation

### Goal

Validate the thesis using the active exact generation identity.

### Required identity

    opportunity_id
    generation_instance_id
    entry_plan_id
    market_context_id

### Work

For every fresh generation record:

- thesis transitions
- 4H / 1H / 15M / 5M evidence states
- confirmation/contradiction transitions
- entryable timing
- 1H-aligned timing
- 15M-primary timing
- 5M execution timing
- subsequent TP1/SL/MFE/MAE/+4 outcome when matured

Do not join generations by S/R fingerprint.

### Minimum timing evidence gate

The existing timing question is not reopened until at least:

    exact Policy-A evaluable >= 8
    exact LTF-leading       >= 4

If the market has not produced enough cases, stop with WAIT_SAMPLE.

### Deliverable

Forward exact-identity scorecard.

### Exit criteria

One of:

    PASS_FORWARD_EVIDENCE
    WAIT_SAMPLE
    FAIL_THESIS_EDGE

No forced promotion.

## Session 8 — Promotion decision and canonical integration

### Goal

Promote only the parts supported by evidence.

Possible outcomes:

A. Evidence fails: keep thesis layer research-only.

B. Evidence partially passes: promote telemetry/context only; do not alter READY gate.

C. Evidence passes: prepare a separate canonical-change PR defining exactly:

- which thesis states can affect BS
- which evidence is hard requirement
- which evidence is confirmation only
- which evidence remains risk modifier
- exact TF ownership
- fallback behavior
- unavailable-data behavior

No direct deployment from the research PR.

## Session 9 — Runtime cutover and closeout, only if Session 8 authorizes it

### Goal

Deploy the approved minimal change through the existing Git-first process.

### Work

- merge reviewed canonical PR
- deploy exact merged SHA
- predeploy regression
- runtime hash parity
- backup / rollback receipt
- no blind git pull
- no unnecessary restart
- natural scheduler-cycle verification
- update release docs and CHANGELOG

### Exit criteria

    TESTS = PASS
    RUNTIME_PARITY = PASS
    NATURAL_CYCLE = PASS
    DOCUMENTATION = PASS
    ROLLBACK = RECORDED

If any condition fails, rollback or stop with explicit incomplete status.

## 8. Global guardrails for every session

1. Maximum session duration: 20 minutes.
2. Git-first; source SHA recorded before execution work.
3. Read latest main before each session.
4. Read/update relevant Git documentation before modifying behavior.
5. Reuse existing modules before creating new ones.
6. No silent threshold changes.
7. No hindsight-best cutoff selection.
8. No all-indicators-must-be-green rule.
9. No trendline-touch-is-buy rule.
10. No surrogate S/R fingerprint when exact generation identity exists.
11. No research module may write canonical READY.
12. No Telegram/BE/live-order mutation from research sessions.
13. Every session ends with a concise Git checkpoint documenting completed, incomplete, tests, evidence, and next allowed step.

## 9. Definition of done

The project is not complete merely because all indicators are present.

It is complete only when BS can causally produce, for one exact generation:

    WHAT is the thesis?
    WHY is it valid?
    WHICH TF confirms it?
    WHICH TF contradicts it?
    IS the contradiction blocking?
    IS price continuing, correcting, bouncing, or reversing?
    WHAT evidence is still missing?
    WHERE is invalidation?
    WHEN is the earliest non-chase execution trigger?

and the resulting timing behavior is supported by historical and forward evidence without degrading the existing safety guardrails.

Until then the thesis layer remains research/shadow only.


---

## Session 1 execution record — 2026-10-07

Status:

```text
FINAL_STATUS=PASS_SESSION1_REUSE_FIRST_GAP_MATRIX
RUNTIME_MUTATION=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Session 1 was rerun against current `main` after PR #865, #875 and #916.

The key change versus the original plan assumption is that MEDIUM/SWING
Parent Thesis and Lane Entry Timing are now already canonical PAPER
dependencies. They must therefore be reused, not recreated.

The authoritative gap matrix is:

`docs/research/SPOT_V4_CONFLUENCE_EVIDENCE_GAP_MATRIX_V1_20261007.md`

Confirmed remaining implementation gaps are only:

1. current-main adapter for the already-existing Trendline20 research engine;
2. SOP Data Packet MACD multi-TF completeness;
3. one shadow evidence-reconciliation/thesis consumer.

The new historical replay baseline is frozen as current post-#865/#875/#916
canonical behavior. The old pre-foundation A/B/C/D baseline must not be reused
as the control for the new hypothesis.

Next allowed work is Session 2 schema/ownership contract only.

---

## Session 2 execution record — 2026-10-07

Status:

```text
FINAL_STATUS=PASS_SESSION2_EVIDENCE_RECONCILIATION_CONTRACT

CURRENT_MAIN_AT_SESSION_START=
08231c1babeaf0f65cdc1a2edecec804cac355c8

CONTRACT_MODEL=
SPOT_V4_CONFLUENCE_EVIDENCE_RECONCILIATION_CONTRACT_V1

SCHEMA_VERSION=1.0.0
TARGETED_CONTRACT_TESTS=14/14_PASS

RUNTIME_MUTATION=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Session 2 froze the evidence-reconciliation schema and ownership contract only.
No Trendline, MACD, thesis-resolver, READY, PAPER, Telegram, BE, or runtime
behavior was changed.

Implemented research-only contract:

```text
screener_v33/spot_v4/confluence_evidence_contract_v1.py
```

Contract tests:

```text
tests/test_spot_v4_confluence_evidence_contract_v1.py
```

Authoritative Session-2 documentation:

```text
docs/research/
SPOT_V4_CONFLUENCE_EVIDENCE_RECONCILIATION_CONTRACT_V1_20261007.md
```

Frozen semantics:

```text
UNAVAILABLE != CONTRADICT
NEUTRAL != CONFIRM
DEVELOPING != CONFIRM
CONTEXT CONTRADICTION != HARD BLOCK

HARD_REQUIREMENT contradiction
-> blocking

CONFIRMATION / CONTEXT_RISK_MODIFIER contradiction
-> non-blocking risk

stale hard requirement
-> fail closed as stale evidence
   (not rewritten as CONTRADICT)
```

Exact current-generation identity is required using the current canonical
identity family:

```text
opportunity_id
generation_id
market_context_id
symbol
lane
side
```

Stronger producer identities such as `generation_instance_id`,
`entry_plan_id`, `parent_thesis_id`, and `lane_entry_timing_id` are
preserved when present and are never fabricated by the confluence contract.

Lane ownership remains post-#875/#916 native:

```text
FAST:
  1H context -> 15M structure -> 5M execution

MEDIUM:
  4H setup -> 1H parent thesis -> 15M entry
  -> optional 5M precision

SWING:
  D1/4H parent thesis -> 1H confirmation
  -> 15M entry -> optional 5M precision
```

The contract deliberately contains no score, vote, or all-timeframes-green
logic. It validates causal/provenance semantics and separates blocking conflicts
from non-blocking risks.

Current `main` was also compared with the Session-1 main baseline. The newer
commits through PR #948 touched Global Taxonomy Batch-50 evidence/deploy/docs
and release documentation, not this confluence contract surface.

Next allowed work is **Session 3 only**:

```text
reuse preserved Trendline20 research implementation
-> current causal frames
-> TF-tagged confluence evidence adapter
-> no universal hard gate
-> no READY authority
```

MACD multi-timeframe SOP packet completion remains Session 4.

### Session 2 closure drift check

Before session close, `main` advanced again to:

```text
d90e1b2ea9899308924ce52a40ed56072ec5e5e6
Merge PR #949 — Global Taxonomy V2 T4/T5 canonical foundation
```

PR #949 changed only Global Taxonomy V2 T4/T5 config/module/script/tests/docs plus
CHANGELOG and RELEASE_MANIFEST. It did not touch the Session-2 confluence
contract, Parent Thesis, Lane Entry Timing, canonical identity contract, READY
plan, or Trendline research paths.

Therefore:

```text
SESSION2_CONTRACT_INVALIDATED_BY_MAIN_DRIFT=NO
REBASE_OR_LATEST_MAIN_RECHECK_BEFORE_FUTURE_MERGE=REQUIRED
```

---

## Session 3 execution record — 2026-10-07

~~~text
FINAL_STATUS=PASS_SESSION3_REUSED_TRENDLINE_EVIDENCE_ADAPTER

PRESERVED_SOURCE_BRANCH=research/timing-advisor-v3-mtf-trendline-stack-20261004
PRESERVED_SOURCE_COMMIT=f8858715bfe3055c6967702f313817baf87df4e7
PRESERVED_SOURCE_SHA256=fb847cae104fc1b8740359edbd8eee06f8e342dc5198c0f951ad1f4bc5763df1

PRESERVED_REFERENCE_TESTS=7/7_PASS
SESSION2_CONTRACT_TESTS=14/14_PASS
SESSION3_ADAPTER_TESTS=12/12_PASS
TOTAL_TARGETED_TESTS=33/33_PASS

RUNTIME_MUTATION=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
~~~

Session 3 restored the preserved Trendline20 Close-Body engine byte-for-byte and
added only the research/shadow evidence adapter
screener_v33/spot_v4/confluence_trendline_evidence_v1.py.

Trendline evidence uses role=CONFIRMATION, so it cannot become a universal hard
gate. Existing horizontal S/R remains authoritative and is not replaced.
Trendline touch never equals BUY.

The preserved engine has no native failed-retest event. Session 3 records that
field as explicitly unavailable rather than inventing a detector.

Authoritative detail:

docs/research/SPOT_V4_CONFLUENCE_TRENDLINE_ADAPTER_V1_20261007.md

Next allowed work is Session 4 only: complete the confirmed SOP Analysis Data
Packet MACD multi-timeframe gap and wire existing evidence sources into the
reconciliation schema without duplicating upstream engines.
\n

### Session 3 post-main sync closure

~~~text
SYNCED_MAIN_SHA=15bd66f4d062e22f4a40eb935a4441a68feb6698
SESSION3_MAIN_SYNC=PASS
POST_MAIN_MERGE_TARGETED_TESTS=33/33_PASS
PRESERVED_SOURCE_SHA256=fb847cae104fc1b8740359edbd8eee06f8e342dc5198c0f951ad1f4bc5763df1
MERGE_MAIN_COMMIT=d11556c4c571d510e65c22af52754e541fa87c1e
~~~

The branch was merged forward from current main without force-push. PR #950–#953
changes were reviewed for overlap before synchronization. They concern Global
Taxonomy V2 and one READY-starvation planning document; none replaces the
Session-2 contract or Session-3 Trendline adapter.

After the main merge, all 33 targeted test bodies passed again and the
preserved Trendline20 source hash remained unchanged.
\n
---

## Session 4 execution record — 2026-10-07

FINAL_STATUS=PASS_SESSION4_CAUSAL_MULTI_TF_MACD_PACKET

SOP_PACKET_FAMILY=SOP_ANALYSIS_DATA_PACKET_V2
SOP_PACKET_SCHEMA=2.2.0
MOMENTUM_TFS=D1,12H,8H,6H,4H,1H,15M,5M
CLOSED_CANDLE_AUTHORITY=YES
LIVE_CANDLE_AUTHORITY=NO
ALL_TIMEFRAMES_MUST_AGREE=NO

SESSION2_CONTRACT_TESTS=14/14_PASS
EXISTING_PACKET_TESTS=10/10_PASS
SESSION4_MOMENTUM_TESTS=4/4_PASS
SESSION4_ADAPTER_TESTS=4/4_PASS
TOTAL_TARGETED_TESTS=32/32_PASS
LIVE_BTCUSDT_PACKET_SMOKE=PASS

RUNTIME_DEPLOY=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO

Session 4 closes the SOP v2.1 multi-timeframe MACD gap and establishes closed-candle authority by using Binance close_time <= decision time.

New modules:
screener_v33/spot_v4/sop_momentum_packet_v1.py
screener_v33/spot_v4/confluence_momentum_evidence_v1.py

Session 4 does not implement a thesis resolver, score, vote, or all-green gate.

Authoritative detail: docs/research/SPOT_V4_CONFLUENCE_MOMENTUM_PACKET_SESSION4_20261007.md

Next allowed work is Session 5 only: shadow thesis/confluence reconciler.

---

## Session 5 execution record — 2026-10-07

    FINAL_STATUS=PASS_SESSION5_SHADOW_THESIS_RECONCILER

    THESIS_RESOLVER=SPOT_V4_CONFLUENCE_THESIS_RECONCILER_V1
    DECISION_AUTHORITY=RESEARCH_SHADOW_ONLY
    EXECUTION_EFFECT=NONE

    SESSION2_CONTRACT_TESTS=14/14_PASS
    SESSION3_TRENDLINE_ADAPTER_TESTS=12/12_PASS
    SESSION4_MOMENTUM_ADAPTER_TESTS=4/4_PASS
    SESSION5_RECONCILER_TESTS=13/13_PASS
    TOTAL_TARGETED_TESTS=43/43_PASS

    SCORE=NONE
    VOTE=NONE
    ALL_INDICATORS_MUST_AGREE=NO
    MINIMUM_SUFFICIENT_CONFIRMATION=YES

    RUNTIME_DEPLOY=NO
    READY_MUTATION=NO
    PAPER_MUTATION=NO
    TELEGRAM_MUTATION=NO
    BE_MUTATION=NO
    LIVE_ORDER_CHANGE=NO

Session 5 adds only the shadow semantic reconciler. Existing structure, parent
thesis, lane timing, flow, market context, Trendline, and momentum producers
remain the data owners.

Hard blockers produce an explicit unresolved state and are never converted into
fake bullish/bearish evidence. Non-hard contradictions remain visible as risks.

Authoritative detail:

    docs/research/SPOT_V4_CONFLUENCE_THESIS_RECONCILER_V1_20261007.md

Next allowed work is Session 6 only: historical causal validation with frozen
Session-5 rules and no outcome-driven retuning.

