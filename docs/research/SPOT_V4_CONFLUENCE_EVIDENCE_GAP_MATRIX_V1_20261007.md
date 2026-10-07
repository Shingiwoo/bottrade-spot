# Spot V4 — Confluence Evidence Gap Matrix V1

Status: **SESSION 1 COMPLETE / AUDIT ONLY / NO RUNTIME MUTATION**
Date: **2026-10-07**
Plan: `SPOT_V4_CONFLUENCE_THESIS_LAYER_IMPLEMENTATION_PLAN_V1_20261006.md`

## 1. Session boundary

This Session 1 follows the PR #864 reuse-first rule.

No indicator, thesis engine, READY path, scheduler, PAPER path, Telegram path,
BE path, or exchange execution path was changed.

Source-of-truth baseline frozen at session start:

```text
MAIN_SHA = ced6dfc5c9975482da4f074e3ab6f85c0ddaea2f
```

Relevant merged foundations already present before this session:

```text
PR #865 merge = 9969c237326b4827dd7ad9bba9e00f576632f59c
PR #875 merge = 2e37784ecfa159e567b80b53c7d17d84b7a2d1f6
PR #916 merge = 61b4d212e365d2b9a74ad166236d87d002291165
```

PR #916 has already promoted MEDIUM/SWING Parent Thesis and Lane Entry Timing
into canonical PAPER admission dependencies.

Therefore PR #864 must consume those current components rather than recreate
the pre-#875 research architecture.

## 2. SOP v2.1 requirements rechecked

The current Library SOP v2.1 requires technical coverage across:

```text
D1 -> 12H -> 8H -> 6H -> 4H -> 1H -> 15M -> 5M
```

Minimum technical packet evidence includes:

- OHLCV
- EMA13 / EMA21 / EMA50
- RSI14
- ATR
- recent swing high/low
- HH / HL / LH / LL inputs
- BOS / CHoCH inputs

The SOP also requires flow evidence where available:

- volume / RVOL
- OI
- funding
- taker flow
- spot-vs-futures flow
- order-book depth / imbalance

The mandatory 5-Oct momentum addendum additionally requires RSI14 and
MACD(12,26,9) per timeframe, with closed candles authoritative.

The SOP explicitly forbids an "all timeframes must be green" interpretation.

## 3. Current evidence inventory

| Evidence family | Existing producer / owner | TF coverage | Current authority | Session-1 disposition |
| --- | --- | --- | --- | --- |
| Exact generation identity | `early_evidence_bridge_v1.py`, canonical MEDIUM/SWING admission chain | exact generation | canonical identity | **REUSE** |
| Parent thesis identity/lifecycle | `lane_parent_thesis_lifecycle_v1.py` | MEDIUM 1H/4H; SWING 4H/D1 | canonical after #916 | **REUSE** |
| Lane entry timing | `lane_entry_timing_v1.py` | MEDIUM 4H→1H→15M→optional 5M; SWING D1/4H→1H→15M→optional 5M | canonical after #916 | **REUSE** |
| Native HTF HH/HL/LH/LL | `native_htf_structure_v1.py` using existing SMC | 1H / 4H / D1 | canonical evidence input | **REUSE** |
| CHoCH/BOS / structure events | existing `screener_v33.smc` consumed by native HTF structure | 1H / 4H / D1 plus existing LTF producers | structure evidence | **REUSE** |
| 15M structure acceptance | `lane_entry_timing_v1.py` + current execution evidence | 15M | canonical timing dependency | **REUSE** |
| 5M precision/opposition | `lane_entry_timing_v1.py` + current execution evidence | 5M | canonical timing dependency; optional positive confirmation but explicit opposition can block child execution | **REUSE** |
| Horizontal S/R | `screener_v33/support_resistance.py` | multi-TF | canonical geometry | **REUSE** |
| Active-resistance gate | #865 qualification path | entry/current state | canonical hard entry-quality gate | **REUSE** |
| Support-safe invalidation | #865 + `dual_invalidation_v1.py` / qualification | lane-aware | canonical | **REUSE** |
| Execution vs thesis invalidation | `dual_invalidation_v1.py`, #875/#916 | lane-aware | canonical | **REUSE** |
| EMA13/21/50 | `scripts/spot_v4_sop_analysis_data_packet_v2.py` | D1/12H/8H/6H/4H/1H/15M/5M | evidence packet | **REUSE** |
| RSI14 | same SOP packet producer | D1/12H/8H/6H/4H/1H/15M/5M | evidence packet | **REUSE** |
| ATR14 | same SOP packet producer | D1/12H/8H/6H/4H/1H/15M/5M | evidence packet | **REUSE** |
| Volume / RVOL | SOP packet + existing qualification/flow producers | all packet TFs; entry path emphasizes 1H/15M/5M | evidence / entry quality | **REUSE** |
| Taker flow | `binance_spot_taker_flow_evidence_v1.py`, SOP packet, existing guards | 5M/15M/30M/1H plus packet bars | evidence / timing guard | **REUSE** |
| OI | SOP packet | futures history / 1H+ horizons | context only | **REUSE** |
| Funding | SOP packet | current/history source | context only | **REUSE** |
| Spot-vs-futures flow | SOP packet | 1H comparison | context / confirmation | **REUSE** |
| Order book / imbalance | SOP packet | current depth snapshot | context / confirmation | **REUSE** |
| Relative strength vs BTC | `causal_market_context_v1.py`, SOP packet | 5M/15M/1H/4H; SOP requires 1H/4H/24H reasoning | canonical/context evidence depending consumer | **REUSE** |
| BTC / USDT.D context | `causal_market_context_v1.py` + macro context | multi-horizon | market context | **REUSE** |
| Momentum guard RSI/MACD | `unified_invalidation_research_v1.py` | **5M + 15M only** | canonical fresh-entry timing guard through #865 chain | **REUSE, PARTIAL TF COVERAGE** |
| MACD in SOP Data Packet V2 | none in current packet implementation | none | required by SOP v2.1 | **CONFIRMED GAP** |
| Trendline20 Close-Body engine | `research/tv_trendline_snr_reference_v1.py` on preserved pre-main research lineage | 15M/5M in old comparator; reusable algorithm | research-only | **REUSE FROM RESEARCH; ADAPTER NEEDED** |
| Swing HiLo20 comparator | same preserved research module | 15M comparator | research-only | **REUSE FROM RESEARCH; OPTIONAL COMPARATOR** |
| TV HH/HL 5x5 comparator | prior research reference implementation | research hierarchy | research-only | **COMPARATOR ONLY; DO NOT REPLACE CURRENT SMC** |
| Dynamic trendline confluence in current canonical path | no current-main producer | none | none | **WIRE-ONLY GAP USING EXISTING RESEARCH CODE** |
| Confluence thesis reconciliation output | no current component that emits unified CONFIRM/CONTRADICT by TF | none | none | **NEW SHADOW ADAPTER/RECONCILER REQUIRED** |

## 4. Important architecture change since the old Trendline research

The old A/B/C/D replay was executed before the current entry-quality and
lane-native foundation was complete.

The current canonical chain now already has:

```text
#865:
  active-resistance gate
  support-safe stop geometry
  15M/5M execution readiness
  momentum/flow guard
  current-state revalidation

#875:
  native HTF structure
  dual execution/thesis invalidation
  persistent parent thesis
  lane-native timing architecture

#916:
  Parent Thesis = canonical MEDIUM/SWING dependency
  Lane Entry Timing = canonical MEDIUM/SWING dependency
```

Therefore the old baseline must not be reused as the new control.

## 5. New replay baseline frozen by Session 1

The next confluence replay must use the **current post-#865/#875/#916
canonical foundation** as Variant A.

Frozen conceptual variants:

```text
A = CURRENT CORRECTED CANONICAL FOUNDATION
    #865 + #875 + #916
    existing SMC + horizontal S/R + lane-native parent/timing

B = A + parent/child structure telemetry reconciliation
    no second structure owner

C = B + reused Trendline20 dynamic-geometry evidence
    trendline state is CONFIRM / CONTRADICT / DEVELOPING / NEUTRAL
    NOT a universal hard gate

D = C + horizontal S/R + bounce/reclaim confluence interpretation
    using existing canonical S/R
    no duplicate S/R engine
```

Swing HiLo20 remains an optional structural-roadmap comparator and is not
promoted to canonical S/R authority.

## 6. Lane-specific interpretation frozen

### FAST

```text
1H context
-> 15M primary structure
-> 5M execution
```

### MEDIUM

```text
4H setup/trend
-> 1H parent thesis
-> 15M primary entry
-> optional 5M precision
```

### SWING

```text
D1/4H parent thesis
-> 1H confirmation/reacceleration
-> 15M primary acceptance
-> optional 5M precision
```

Trendline evidence must be interpreted inside these lane roles.

A 5M trendline contradiction may block or degrade the current child execution
without automatically invalidating a healthy SWING D1/4H parent thesis.

## 7. Confirmed real gaps

Only three implementation gaps remain for PR #864's first functional version.

### Gap A — Trendline adapter

The Trendline20 algorithm already exists and was previously tested.

Required work is:

```text
preserved research implementation
-> current causal frames
-> evidence adapter
-> TF-tagged trendline state
```

Do not rewrite the trendline algorithm.

### Gap B — SOP MACD multi-TF completeness

Current canonical fresh-entry momentum logic already computes MACD for 5M and
15M.

However current SOP Analysis Data Packet V2 does **not** emit MACD for:

```text
D1 / 12H / 8H / 6H / 4H / 1H / 15M / 5M
```

as required by the latest SOP v2.1 addendum.

The packet already has all required OHLCV and EMA primitives, so the missing
work is a bounded calculation/schema extension, not a new market-data
collector.

### Gap C — Evidence reconciliation / thesis presentation

The system already owns the underlying structure, S/R, timing, momentum and
flow facts.

What is missing is a shadow consumer that says, for one exact generation:

```text
4H structure = CONFIRM
1H thesis = CONFIRM
15M structure = DEVELOPING
5M execution = CONTRADICT
Trendline 1H = CONFIRM
Trendline 15M = DEVELOPING
S/R location = CONFIRM
Volume/RVOL = NEUTRAL
MACD 15M = RESET_IN_PROGRESS

blocking conflict:
  5M child execution opposition

non-blocking risk:
  15M momentum not yet fully reaccelerated

next valid trigger:
  5M opposition clears + 15M acceptance remains valid
```

This reconciler must remain shadow-only until replay and forward evidence pass.

## 8. What is explicitly NOT to be built again

Session 1 prohibits rebuilding:

- HH/HL/LH/LL engine
- CHoCH/BOS engine
- S/R engine
- active-resistance gate
- support-safe invalidation
- dual invalidation
- parent thesis lifecycle
- lane entry timing
- EMA
- RSI
- ATR
- volume/RVOL
- taker flow
- OI/funding
- spot-vs-futures flow
- order-book collector
- BTC/USDT.D market context
- relative-strength engine
- exact generation identity

## 9. Historical research reinterpretation boundary

Old negative results remain valid evidence for their frozen rules.

They are **not erased**.

Specifically:

- the old Trendline C/D hard-gate construction was too restrictive and
  produced zero entries in the bounded six-symbol replay;
- that is a real negative finding for that exact rule;
- however the old experiment was also evaluated against a baseline later shown
  by #865/#875 to have entry-quality and lane-foundation defects.

Therefore the next replay tests a **new hypothesis**:

> Trendline is lane-aware dynamic trend/bounce evidence inside the corrected
> canonical foundation, not a universal hard gate layered onto the old
> baseline.

This is not a retune of the old outcome-seen rule. It is a new post-foundation
research contract.

## 10. Session 1 exit criteria

```text
latest main read                         = PASS
SOP v2.1 requirements rechecked          = PASS
#865 foundation mapped                   = PASS
#875 foundation mapped                   = PASS
#916 canonical promotion mapped          = PASS
existing producers identified            = PASS
duplicate-development boundary frozen    = PASS
new corrected replay baseline frozen     = PASS

runtime mutation                          = NONE
READY mutation                            = NONE
PAPER mutation                            = NONE
Telegram mutation                         = NONE
BE mutation                               = NONE
LIVE order change                         = NONE

FINAL_STATUS = PASS_SESSION1_REUSE_FIRST_GAP_MATRIX
```

## 11. Next allowed session

**Session 2 only: evidence reconciliation schema + ownership contract.**

Session 2 must not implement Trendline or MACD yet.

It should freeze the schema that will consume current evidence, including:

- exact generation identity
- timeframe
- source/provenance
- CONFIRM / CONTRADICT / NEUTRAL / DEVELOPING / UNAVAILABLE
- HARD_REQUIREMENT / CONFIRMATION / CONTEXT_RISK_MODIFIER
- blocker vs non-blocker semantics

Trendline adapter remains Session 3.
MACD packet completion remains Session 4.
