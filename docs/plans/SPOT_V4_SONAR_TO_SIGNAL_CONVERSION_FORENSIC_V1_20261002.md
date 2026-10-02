# Spot V4 — Sonar-to-Signal Conversion Forensic V1

Status: **FORENSIC COMPLETE / REPAIR PLAN DEFINED / NO TRADING MUTATION**
Date: **2026-10-02**
Primary objective: `docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md`

## 1. Question

Six same-wave movers were reviewed: `SANDUSDT`, `MANAUSDT`, `ENJUSDT`, `MINAUSDT`, `AXSUSDT`, `ALGOUSDT`.

External Sonar/Osiris and internal BOTTRADE-SPOT Sonar both detected them. SAND became an actual Signal Dev PAPER signal; the others did not appear as an active PAPER signal at the observed time.

## 2. Evidence boundary

Read-only sources: Unified Attention Sonar pulse history, Fast Strength, Sonar Qualification, Sonar Entry Decision, Unified Generation, Final Entry Policy, Final Qualification, Target/Exit, Canonical READY, Signal Dev PAPER, and Binance public 5m klines after frozen Sonar timestamps.

Outcome bars were not used to rewrite decision-time state.

## 3. Primary result

```text
SONAR_INTERNAL_DETECTION          = PASS
GLOBAL_SONAR_THRESHOLD_DEFECT     = NOT_PROVEN
PERSISTENT_CONVERSION_GAP         = PROVEN_BY_FIXTURES
DIRECT_GLOBAL_GATE_RELAXATION     = REJECTED
```

All six were internally detected. Their paths diverged after detection.

## 4. Positive control — SAND

```text
first Sonar ARMED = 2026-10-02T00:09:38Z
score             = 67
anchor            = 0.04505
opportunity       = UO-16f24c23be80d35e2891

active generation = UG-2555bc66e3f647b68b4e
entryable         = 00:25:54Z @ 0.04502
qualified         = 00:26:07Z
target/exit ready = 00:26:08Z
CANONICAL_READY   = 00:26:09Z
signal_id         = BSP-71910f9545bef06df0c1eee9

PAPER fill        = 05:32:00Z @ 0.04627
highest TP seen   = TP3

6h MFE from Sonar = +4.151%
6h MAE            = -1.731%
first +4%         ≈ 355.4 min
```

SAND is the desired persistent-opportunity control: early evidence, exact opportunity/generation continuity, later actionable plan, Canonical READY, and PAPER signal.

It also remains a P1.1R fill-capture example because planned TP1 was only about +1.21% above eventual PAPER fill.

## 5. MANA — late promotion

```text
first BUILDING = 04:24:58Z
first ARMED    = 07:14:17Z
score          = 57
anchor         = 0.094
decision       = WAIT_RECLAIM → WAIT_RETEST
final qual     = WAIT_ENTRY_POLICY
Canonical READY = none for this expansion

forward from ARMED:
MFE ≈ +17.02%
MAE ≈ -1.06%
+4%  ≈ 5.7 min
+8%  ≈ 35.7 min
+10% ≈ 55.7 min
```

By ARMED, MANA had only minutes before expansion. The research target is earlier BUILDING persistence/revalidation, not forced entry after late ARMED.

## 6. ENJ — long lead but no persistent conversion

```text
BUILDING first = 00:09:38Z
ARMED          = 02:41:07Z @ 0.03017, score 67
peak IGNITION  = 07:14:17Z, score 91

6h MFE = +8.949%
6h MAE = -0.265%
+4%  ≈ 263.9 min
+8%  ≈ 283.9 min
```

ENJ had hours of low-MAE lead time. Early Sonar identity was `MICRO:ENJUSDT`, while earlier Unified generation identity belonged to a different `UO-...` opportunity. Final Qualification repeatedly remained `WAIT_ENTRY_POLICY`. Qualification later reached BREAKOUT_CONFIRMATION but still did not become an actionable PAPER path.

## 7. MINA — entryable geometry lost at final qualification

```text
ARMED           = 02:39:36Z @ 0.1557, score 53
peak IGNITION   = 06:45:50Z, score 79
generation      = UG-70e052cbcb2c9a54da40
same opportunity= UO-aeaead30f87efed08bd4
entry policy    = ENTRYABLE_RESEARCH_CANDIDATE @ 0.1553

final qual:
WAIT_OWNER_CONFLICT → WAIT_ENTRY_POLICY

Sonar decision:
DIRECT_ENTRY → WAIT_RECLAIM

6h MFE = +7.579%
6h MAE = -1.413%
+4% ≈ 265.4 min
```

MINA is the strongest fixture for entry-policy/final-qualification coherence. It does not justify bypassing owner arbitration.

## 8. AXS — early Sonar without early active generation

```text
ARMED          = 01:54:30Z @ 1.143, score 56
peak IGNITION  = 07:14:17Z, score 75
Fast Strength  = shortly after ARMED
early active generation = none
later generations = WAIT_RETEST_CANDIDATE

6h MFE = +8.049%
6h MAE = -0.612%
+4% ≈ 310.5 min
+8% ≈ 360.5 min
```

AXS is a Sonar-evidence → Unified opportunity/generation continuity fixture.

## 9. ALGO — READY existed, PAPER suppression was downstream

```text
BUILDING       = 00:45:54Z
IGNITION       = 06:59:15Z @ 0.1304, score 85
generation     = UG-0d553f0b5ffd67dc4bb5
entryable      = 06:58:59Z @ 0.1296
final qual     = QUALIFIED_RESEARCH_CANDIDATE
target/exit    = TARGET_EXIT_PLAN_RESEARCH_CANDIDATE
CANONICAL_READY= 06:59:08Z
signal_id      = BSP-6b1f7495e740e6b40804b868
```

ALGO did not become a persisted Signal Dev PAPER signal because FAST Strength-First PAPER admission suppressed it.

Examples around the READY identity:

```text
06:59:47  WAIT_RECLAIM, RS WEAK, flow pass -> suppressed
07:01:46  WAIT_RECLAIM, RS STRONG, fresh MICRO provenance, flow pass -> still non-actionable
later     WAIT_RETEST / weaker flow -> suppressed
```

This matches the canonical contract: Canonical READY is immutable BS plan authority, while FAST PAPER creation additionally requires an actionable Sonar entry plus flow/RS and exact episode binding.

Forward from late IGNITION at audit time:

```text
MFE ≈ +2.147%
MAE ≈ -0.613%
no +4% in available post-pulse window
```

ALGO therefore does not prove FAST Strength-First PAPER admission is too strict.

## 10. Matched negative controls

Comparable ARMED states do not always reach the Primary Objective +4% floor:

| Symbol | State | Score | 6h MFE | 6h MAE | +4% |
|---|---|---:|---:|---:|---|
| COTI | ARMED | 52 | +3.535% | -1.154% | NO |
| PENDLE | ARMED | 62 | +2.988% | -0.498% | NO |
| PYTH | ARMED | 56 | +3.453% | -0.430% | NO |
| GRT | ARMED | 56 | +2.982% | -1.368% | NO |
| ACT | ARMED | 60 | +4.750% | -3.972% | YES, late/high MAE |

A delayed positive control also exists: GALA ARMED score 62, 6h MFE +9.134%, MAE -0.609%, +4% after ~299 min.

Therefore Sonar state/score alone cannot be an entry rule.

## 11. Root-cause classification

```text
ROOT A — persistent early evidence does not always preserve exact BS identity
  strongest fixtures: ENJ, AXS

ROOT B — valid generation/entryability can lose continuity at final qualification
  strongest fixture: MINA

ROOT C — promotion can occur too late for realistic capture
  strongest fixture: MANA

ROOT D — Canonical READY vs PAPER admission is a distinct, intentional boundary
  fixture: ALGO

POSITIVE CONTROL
  SAND
```

## 12. Rejected repairs

Current evidence does not support:

```text
IGNITION => ENTRY
ARMED => ENTRY
remove WAIT_RETEST
remove WAIT_RECLAIM
increase FAST risk cap
weaken RS globally
weaken flow globally
disable FAST Strength-First PAPER admission
```

Negative controls make these changes unsafe.

## 13. Repair sequence

Current-main prerequisites are already complete:

```text
P1.1R Actual-Fill Capture Semantics = COMPLETE / ACTIVE
P1.2R Exact Decision Reconciliation = COMPLETE / ACTIVE
P1.3 consumed-plan forensic         = COMPLETE / HOLDOUT COLLECTING
P1.4 SEB manual review              = COMPLETE / KEEP_SHADOW
P2 A4 integration                   = COMPLETE
P5 bounded MI current scope         = COMPLETE / READ-ONLY
```

The next bounded task is therefore:

### P1.5 — Sonar→BS Conversion Attribution V1

Reuse existing SEB/P1 evidence infrastructure. Do not add another open-ended scheduler or market-data collector.

Required conversion fields:

```text
first BUILDING
first ARMED
first IGNITION
exact opportunity identity
exact generation identity
first entryable policy
first qualified state
Canonical READY
PAPER admitted / suppressed
suppression reason
stage lead times
+4/+8 timing
MFE/MAE
```

Only after bounded forward evidence may a semantic repair be proposed for persistent Sonar evidence → Unified opportunity/generation continuity or same-generation fresh revalidation.

## 14. Preferred design direction

The fixture pattern favors:

> persist early opportunity evidence and revalidate it when expansion becomes causal, rather than entering early on weak evidence or waiting for late IGNITION and chasing.

```text
BUILDING / ARMED
→ persistent exact opportunity identity
→ structure remains valid
→ fresh 15M / 5M revalidation
→ RS / flow / room / structural risk
→ fresh generation or same-generation requalification
→ actionable plan only if remaining capture still exists
```

## 15. Final verdict

```text
SONAR_INTERNAL_DETECTION          = PASS
PERSISTENT_CONVERSION_GAP         = PROVEN_BY_FIXTURES
ALGO_SUPPRESSION_FALSE_NEGATIVE   = NOT_PROVEN
MANA_MISSED_CONVERSION            = STRONG_EVIDENCE
ENJ_MISSED_CONVERSION             = STRONG_EVIDENCE
MINA_MISSED_CONVERSION            = STRONG_EVIDENCE
AXS_MISSED_CONVERSION             = STRONG_EVIDENCE
SAND_POSITIVE_CONTROL             = VALID
NEGATIVE_CONTROLS_PRESENT         = YES
DIRECT_GATE_RELAXATION            = REJECTED
NEXT_REPAIR                       = P1.5 SONAR→BS CONVERSION ATTRIBUTION
NEXT_SEMANTIC_RESEARCH_TARGET     = PERSISTENT SONAR→BS CONVERSION
```

No READY, PAPER, Telegram, BE, scheduler, MI, or LIVE-order behavior is changed by this forensic.
