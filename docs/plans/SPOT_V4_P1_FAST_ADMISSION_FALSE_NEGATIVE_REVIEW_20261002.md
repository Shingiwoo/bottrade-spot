# Spot V4 — P1.1 FAST Admission + P1.2 False-Negative Consolidated Review

Status: **REVIEW COMPLETE / NO CANONICAL MUTATION**
Date: **2026-10-02**
Base main: `a549c5bc8cc548df34afa48666df1ca02cb8f793`
Primary roadmap: `docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md`

## 1. Scope and safety boundary

This review closes only the two immediate evidence reviews:

- P1.1 FAST Admission forward-quality review;
- P1.2 consolidated FAST False-Negative 2h/6h/12h review.

No admission threshold, READY, PAPER, Telegram, BE, scheduler, Strategy/Profile authority, or LIVE-order behavior is changed.

Current source policy remains causal and evidence-only. The review also follows the current SOP v2.1 discipline: static RS is not sufficient when RS slope / immediate-flow deterioration matters, and evidence packets are not decision authority.

## 2. Runtime snapshot

Evidence evaluated around 2026-10-02 10:10–10:15 WIB from the active Spot runtime.

### FAST Admission

```text
decisive          = 47
TP1_REACHED       = 30
PRE_TP1_FAILURE   = 13
INVALID           = 4
TP1 rate          = 63.83%
median MFE        = +2.9762%
median MAE        = -2.9885%
```

Decision-action split:

| Action | N | TP1 | PRE_TP1_FAILURE | INVALID | TP1 rate |
|---|---:|---:|---:|---:|---:|
| DIRECT_ENTRY | 25 | 15 | 9 | 1 | 60.00% |
| BREAKOUT_CONFIRMATION | 22 | 15 | 4 | 3 | 68.18% |

Action choice alone is not a sufficient repair target.

### FAST False Negative

Fresh runtime denominator:

```text
registered   = 4006
resolved 2h  = 3878
resolved 6h  = 3577
resolved 12h = 3110
```

Overall +4% rate:

```text
2h  = 18.21%
6h  = 35.73%
12h = 45.37%
```

## 3. P1.1 findings

### 3.1 Static strength and immediate-flow PASS do not separate failures

All 47 reviewed admission rows had the current immediate-flow pass. The four INVALID controls also carried strong static relative-strength verdicts.

Median static RS:

| Outcome | RS 15m pp | RS 1h pp | RS 4h pp |
|---|---:|---:|---:|
| TP1_REACHED | +0.237 | +1.346 | +1.908 |
| PRE_TP1_FAILURE | +0.602 | +1.634 | +1.547 |
| INVALID | +1.126 | +2.224 | +3.298 |

Therefore a repair that merely requires stronger static RS or the existing one-shot immediate-flow PASS is not supported.

### 3.2 Freshness is not the discriminator

Median decision age and FAST-strength snapshot age are similar across winner and failure groups. No evidence supports tightening freshness from this cohort alone.

### 3.3 Market compatibility is informative but not a safe hard gate

```text
market_context_compatible = false
N=27 → TP1 16 / PRE_TP1_FAILURE 7 / INVALID 4

market_context_compatible = true
N=20 → TP1 14 / PRE_TP1_FAILURE 6 / INVALID 0
```

All four INVALID controls were incompatible, but 16 TP1 winners were also incompatible. This is useful interaction evidence, not support for a universal hard block.

### 3.4 Current room proxy is not safe for direct threshold promotion

The INVALID cases had room proxy values 0.00%, 0.08%, 0.23%, and 2.05%, but many winners also had low proxy room. For example, among rows with room <=0.25%, 12/18 still reached TP1.

The current room field is research geometry and must not be converted into a hard admission threshold without causal target/remaining-move integration.

### 3.5 PRE_TP1_FAILURE must remain separate from selection failure

One PRE_TP1_FAILURE case (TRBUSDT) later reached MFE +5.96% after paper management had already closed the position. Therefore paper-management outcome can contaminate an admission-quality review if PRE_TP1_FAILURE is treated as identical to INVALID.

## 4. P1.1 verdict

```text
P1.1 = PREREGISTER_NEW_FORWARD_TEST
GLOBAL_THRESHOLD_WEAKENING = NO
GLOBAL_THRESHOLD_TIGHTENING = NO
CANONICAL_ADMISSION_CHANGE = NO
```

The next admission test must be interaction-based and causal. It should compare, without same-cohort tuning:

- static RS vs RS slope / since-decision RS;
- one-shot flow PASS vs taker/volume persistence;
- current market-compatibility state and deterioration/recovery;
- causal remaining room / active target path instead of the current research room proxy;
- pure selection outcome separately from PRE_TP1 paper-management outcome.

Use existing producers where possible; do not add a new scheduler merely to collect the same data.

## 5. P1.2 consolidated findings

The three horizons are one research question, not three independent hypotheses.

### 5.1 Absolute false-negative concentration at 12h

At 12h, +4% hits are concentrated in:

| Class | +4 hits | Share of all +4 hits | +4 rate | Avg MFE | Avg MAE |
|---|---:|---:|---:|---:|---:|
| DECISION_MISSING | 596 | 42.21% | 41.85% | +6.89% | -3.99% |
| WAIT_RECLAIM | 358 | 25.35% | 46.92% | +7.55% | -3.12% |
| WAIT_RETEST | 303 | 21.46% | 47.94% | +7.94% | -4.58% |

Together these three classes account for about **89%** of observed +4% false-negative events at 12h.

### 5.2 WAIT_RECLAIM is the cleanest continuity/requalification candidate

At 12h, WAIT_RECLAIM has approximately:

```text
+4% rate        = 46.92%
avg MFE         = +7.55%
avg MAE         = -3.12%
MFE / |MAE|     ≈ 2.42
```

This supports continued monitoring and causal requalification after a WAIT_RECLAIM state. It does not support entering immediately at the original wait decision.

### 5.3 DECISION_MISSING is the largest absolute miss source

DECISION_MISSING contributes about 42% of 12h +4% misses. The repair target is decision continuity / exact current decision availability, not a weaker market-quality threshold.

Historical DECISION_MISSING rows must not be assumed to represent the current active lifecycle after later coverage repairs. Any canonical repair must be validated prospectively against the current pipeline.

### 5.4 INVALID must not be weakened

INVALID shows high later MFE, but also materially worse adverse excursion:

```text
12h +4% rate    ≈ 58.4%
avg MFE         ≈ +13.93%
avg MAE         ≈ -6.54%
```

The correct interpretation is not "INVALID should have been entered." It is evidence that a terminal generation can be followed by a later move. Preserve structural invalidation and evaluate fresh-generation / persistent-opportunity requalification separately.

### 5.5 CHASE remains protected

CHASE is too small for promotion and deteriorates by the 12h resolved subset. Nothing in this review supports removing anti-chase protections.

## 6. P1.2 verdict

```text
P1.2 = REPAIR
REPAIR_TARGET = DECISION_CONTINUITY_AND_REQUALIFICATION
INVALID_GATE_WEAKENING = NO
CHASE_GATE_WEAKENING = NO
GLOBAL_ENTRY_THRESHOLD_CHANGE = NO
```

Priority order for the repair design:

1. exact current-decision continuity for DECISION_MISSING;
2. persistent WAIT_RECLAIM → fresh causal requalification;
3. WAIT_RETEST → fresh geometry / new plan when structure becomes executable;
4. INVALID → fresh generation only after structural reset;
5. keep CHASE protected.

## 7. P1 status after this review

```text
P1.1 FAST Admission review
= COMPLETE
= PREREGISTER_NEW_FORWARD_TEST

P1.2 FAST False-Negative consolidated review
= COMPLETE
= REPAIR: continuity/requalification

P1.3 Primary consumed-plan STOP forensic
= NOT STARTED IN THIS SESSION

P1.4 SEB
= KEEP_COLLECTING_UNTIL_DECLARED_GATE
current resolved 6h = 0
required resolved 6h >= 30
```

Current SEB remains KEEP_SHADOW / WAIT_FORWARD_SAMPLE. No threshold tuning is allowed from the current cohort.

## 8. Next session

Do not skip ahead to P2 before the remaining P1 work is explicit.

Next exact task:

```text
P1.3 PRIMARY CONSUMED-PLAN STOP FORENSIC
9 PRIMARY STOP_FIRST
vs
8 PRIMARY TP1_FIRST controls
```

After P1.3, check whether P1.1/P1.2 repair implementation should be bundled with A4 inputs or handled as a bounded pre-P2 repair. P1.4 continues independently until its declared >=30 resolved-6h gate.
