# Spot V4 Early Tracker / Promotion Timing Shadow V1 — Evidence 2026-09-09

## Scope

Research/shadow evidence only. No strategy, READY, room minimum, anti-chase, paper execution, or live-order policy is changed by this evidence pass.

Evidence window: `2026-09-08T00:00:00Z` through `2026-09-09T14:50:00Z`.

Cohort source: first entry into `SPOT_V4_MAJOR_MOVER_TELEGRAM_V1` shortlist during the evidence window.

Strict causal bound: a discovery snapshot is eligible only when its `snapshot_as_of` is at or after that symbol's first shortlist entry and no later than the evidence cutoff.

## Correction to the initial IOST diagnosis

The first IOST audit inferred that IOST had entered the main evaluation universe late because it did not appear in the inspected `discovery/run_*` output until later. Further runtime evidence disproves that interpretation as a general statement.

IOST was already present in the paper lifecycle earlier and reached `V4_ARMED` in major-mover monitoring on 2026-09-08. Therefore the previous `universe lag` diagnosis is **superseded**. The relevant research question is promotion/trigger timing: when causal 15M structure, support, room and execution readiness align, does the pipeline progress to canonical READY appropriately?

## Definitions

- **Geometry window**: fresh bullish 15M CHoCH→BOS + `ready_direction_gate=PASS` + mature support + nearest-resistance room `>=4%`.
- **Execution-ready window**: geometry window + `execution_readiness_score >= 4`.
- **Trigger-stage window**: execution-ready window + at least one eligible lane with status in `WAIT_TRIGGER`, `WAIT_RETEST`, `READY`, `ARMED`, or `CONFIRMED`.
- These labels are research classifications. A geometry window is not itself a canonical entry signal.

## Cohort result

| Metric | Count |
|---|---:|
| Cohort symbols | 39 |
| Discovery snapshots available | 36 |
| Symbols with fresh 15M structure | 19 |
| Symbols with geometry window | 4 |
| Symbols with execution-ready window | 3 |
| Symbols with trigger-stage window | 3 |
| Symbols with canonical READY after cohort entry | 3 |

Causal classifications:

- `NO_FRESH_15M`: 17
- `NO_DISCOVERY_SNAPSHOT`: 3
- `NO_GEOMETRY_WINDOW`: 15
- `TRIGGER_STAGE_NO_READY`: 3
- `GEOMETRY_ONLY_EXEC_LT4`: 1

The canonical READY count is a cohort-wide statistic; the three READY symbols were not the same four symbols classified with geometry windows in this bounded discovery sample.

## Actionable geometry cases

### FFUSDT

- First geometry window: `2026-09-09T13:15:01.869988Z`
- Price: `0.15138`
- Room: `4.6771%`
- Execution readiness: `4`
- Mode/status: `PRE_PUMP_STRUCTURE_ARMED / WAIT_TRIGGER`
- Canonical READY: no
- Subsequent observed maximum return from the geometry reference: `+0.1387%`
- Subsequent observed minimum return: `-0.3303%`

Interpretation: useful negative control. Not promoting FF to READY was beneficial in this sample.

### SCRUSDT

- First geometry window: `2026-09-09T10:45:02.171968Z`
- Price: `0.02227`
- Room: `8.0809%`
- Execution readiness: `4`
- First geometry status: `NO_CANDIDATE_AT_CHECKPOINT`
- Trigger-stage windows occurred later in the causal sequence.
- Canonical READY: no
- Subsequent observed maximum return: `+1.5267%`
- Subsequent observed minimum return: `-1.0328%`

Interpretation: second negative control. A geometry/readiness pass does not imply the trigger/promotion should be relaxed universally.

### SCUSDT

- First causal geometry window after cohort entry: `2026-09-09T12:15:02.043509Z`
- Price: `0.000823`
- Room: `11.0968%`
- Execution readiness: `5`
- Mode/status: `PRE_PUMP_STRUCTURE_ARMED / WAIT_TRIGGER`
- Canonical READY: no
- Subsequent observed maximum return: `+8.8700%`
- Subsequent observed minimum return: `0.0000%`
- Last observed return in the bounded evidence series: `+5.1033%`

Interpretation: **clearest promotion-timing miss in this cohort**. This case warrants targeted candidate→trigger/promotion replay. It does not justify a broad threshold reduction by itself.

### IOSTUSDT

- First geometry window: `2026-09-09T11:15:02.541292Z` / 18:15 WIB
- Price: `0.001227`
- Room: `5.319%`
- Support maturity: pass
- Direction gate: pass
- Execution readiness: `3`
- Mode/status: `VOL_ANOMALY / WATCH_SETUP`
- Plan blockers: none at the geometry layer
- Canonical READY: no
- Subsequent observed maximum return: `+16.7074%`
- Subsequent observed minimum return: `-2.4450%`

Interpretation: **readiness false-negative candidate**, not a proven READY miss. The geometry was attractive and the later move was large, but execution readiness remained below the current promotion requirement. One case is insufficient to lower the readiness threshold.

At later IOST snapshots, room fell below 4% and eventually to zero / inside active resistance. Those late anti-chase blocks remain correct and must not be relaxed.

## Decision

`FINAL_STATUS=EVIDENCE_PASS_KEEP_SHADOW`

Do not promote the early-universe bridge to production ownership from this sample. Do not lower the 4% room minimum and do not lower execution-readiness thresholds.

The next bounded research target is **candidate → trigger/promotion timing**, using SC as the positive miss fixture and FF/SCR as negative controls, while retaining IOST as a separate readiness false-negative fixture.

## Runtime evidence artifacts

- `/mnt/spot/ext/tmp/spot_v4_early_tracker_universe_bridge_shadow_v1_evidence_20260909.json`
- `/mnt/spot/ext/tmp/spot_v4_early_tracker_universe_bridge_shadow_v1_evidence_20260909.txt`
- `/mnt/spot/ext/tmp/spot_v4_early_tracker_universe_bridge_shadow_v1.run.receipt.txt`

## Safety invariants

- `STRATEGY_CHANGE=NO`
- `READY_POLICY_CHANGE=NO`
- `EXECUTION_READINESS_THRESHOLD_CHANGE=NO`
- `ROOM_MINIMUM_CHANGE=NO`
- `ANTI_CHASE_CHANGE=NO`
- `PAPER_EXECUTION_CHANGE=NO`
- `LIVE_ORDER_CHANGE=NO`
- `SHADOW_PROMOTION=NO`
