# Spot V4 — BS Data Hygiene, A2 Recovery, and Evidence Review

Date: 2026-10-01

Status: **A2 RECOVERED / EVIDENCE REGISTRY FRESH / REVIEW COMPLETE / STORAGE-LEAK HARDENING PENDING**

## Scope

This session was limited to BS research/data hygiene and evidence review.

No trading authority or execution behavior was changed:

```text
DECISION_AUTHORITY = NONE
BS_GATE_CHANGE      = NO
READY_CHANGE        = NO
PAPER_CHANGE        = NO
TELEGRAM_CHANGE     = NO
BE_CHANGE           = NO
LIVE_ORDER_CHANGE   = NO
```

The canonical SOP analytical rule remains evidence-only: data packet/runtime evidence
does not become BUY/SELL or READY authority.

## 1. Initial incident

A2 Multi-Horizon Outcome became STALE because its hourly incremental refresher
correctly refused to run under the existing 120 GiB free-space guard:

```text
status              = SKIP_DISK_GUARD
free_bytes          = 112758767616
required_free_bytes = 128849018880
```

The 120 GiB guard was not lowered.

## 2. Data hygiene

Cleanup followed `docs/SPOT_STORAGE_LAYOUT_V1.md`.

Protected canonical runtime/evidence was not deleted, including:

```text
/home/coin_screener_v4_0_0_rc1_1/state
/home/coin_screener_v4_0_0_rc1_1/paper
research/spot_v4_signal_dev_paper_v1
research/spot_v4_multi_horizon_outcome_dataset_v1
/home/coin_screener_v3_3_35_package/shadow_acceptance_v3335
/home/coin_screener_v3_3_35_package/research/spot_v4_forward_shadow_p4_v2
```

Removed data was limited to disposable/orphan artifacts:

```text
Sonar orphan atomic tmp files:
  first pass      = 292 files / ~5.56 GiB
  root pass       = 38 files / 1,106,819,461 bytes

clean + merged bottrade-spot worktrees:
  deleted         = 141
  estimated bytes = 3,179,122,688

user-owned /mnt/spot/ext scratch:
  files deleted   = 147,341
  bytes deleted   = 5,285,000,128

root cleanup:
  reclaimed bytes = 2,663,096,320
```

Root cleanup final status:

```text
GUARD_120GIB_SATISFIED=YES
FINAL_STATUS=PASS_ROOT_SCRATCH_CLEANUP_A2_GUARD_RESTORED
```

Audit material:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_BS_DATA_HYGIENE_A2_RECOVERY-20261001T153500Z/
```

## 3. A2 recovery

A2 was manually refreshed with the existing deployed F3 source and the unchanged
120 GiB guard.

```text
source Git SHA          = a1b0df42418828d63efec6eb540b0c2190f66b38
previous dataset rows   = 940
current eligible rows   = 1178
new anchor rows         = 238
refreshed existing rows = 940
union rows              = 1178
identity drift          = 0
status                  = PASS
finished_at             = 2026-10-01T16:21:29.976789Z
dataset_sha256          = d36a4d0043883c5ca16609f9ae2917683d103c2828e47fb9f65a048d2d26f59b
```

Post-recovery Evidence Registry:

```text
total            = 14
fresh            = 14
stale            = 0
broken           = 0
ready_for_review = 4
collecting       = 9
wait_dependency  = 1
```

R1 Origin Strategy and SGT3 also returned to FRESH naturally; their temporary
STALE state was freshness-age related rather than a producer failure.

## 4. FAST Admission Forward Quality review

Current causal forward cohort:

```text
signals          = 43
decisive         = 42
initial minimum  = 10

TP1_REACHED      = 26
PRE_TP1_FAILURE  = 12
INVALID          = 4
FILLED_OPEN      = 1

TP1 rate decisive = 61.9%
median MFE         = +2.9762%
median MAE         = -2.9885%
```

Producer status is `INITIAL_EVIDENCE` and the reporting threshold has been
met, therefore the dataset is ready for human/research review.

However the producer explicitly remains:

```text
quality_policy_change_supported = false
sonar_capacity_change_supported = false
```

Therefore this review does not authorize capacity or gate changes.

## 5. FAST false-negative review

Current forward-only cohort:

```text
registered   = 3210
resolved 2h  = 3035
resolved 6h  = 2720
resolved 12h = 2272
```

All rejected/waiting FAST movers:

| Horizon | +4% | +6% | +8% | +10% |
|---|---:|---:|---:|---:|
| 2h | 17.8019% | 9.6870% | 6.3262% | 4.7776% |
| 6h | 36.6642% | 24.9265% | 17.8309% | 13.6029% |
| 12h | 45.9543% | 33.9349% | 27.1567% | 23.5475% |

This confirms material false negatives exist. It does not prove that the
corresponding WAIT/INVALID gates should be globally weakened because the cohort
also contains adverse excursion and does not share an identical accepted-control
contract.

The valid repair direction remains causal persistence/requalification and fresh
generation ownership rather than global threshold relaxation.

## 6. Consumed-plan requalification diagnostic

Current shadow:

```text
registered                        = 1066
superseded_before_requalification = 1009
waiting_current_qualification     = 22
shadow_plan_frozen                = 35
open                              = 9
decisive                          = 24
TP1_FIRST                         = 6
STOP_FIRST                        = 18
TP1_FIRST rate                    = 25.0%
unique decisive symbols           = 10
unique decisive FAST episodes     = 23
```

Action breakdown:

```text
BREAKOUT_CONFIRMATION  3 TP1 / 8 STOP  = 27.27%
DIRECT_ENTRY           3 TP1 / 10 STOP = 23.08%
```

Diagnostic-only extension split:

```text
EMA13 15M extension 2–4% : 5 TP1 / 11 = 45.45%
EMA13 15M extension 4–6% : 1 TP1 /  9 = 11.11%
```

This split is too small and too correlated by symbol/episode to become a new
threshold. It is only a forensic lead.

Current review verdict:

```text
REPAIR_DIAGNOSTIC_ONLY_NOT_PROMOTION
```

Do not promote the consumed-plan shadow to canonical admission from this sample.

## 7. R4 / R5 / A3.2

R4:

```text
registration = 23
decisive     = 23
TP1_FIRST    = 5
STOP_FIRST   = 18
TP1 rate     = 21.73913%
cycle errors = 0
status       = PASS_R4_FORWARD_OUTCOME
```

R5:

```text
members                         = 22
decisive                        = 12
minimum decisive per exact cell = 30
cells passing frozen gate       = []
promotion decision              = NOT_PERFORMED
cycle errors                    = 0
integrity errors                = 0
```

R5 remains WAIT SAMPLE.

A3.2:

```text
runtime mode                        = PRECALIBRATION
forward annotation rows             = 243
PRECALIBRATION_INSUFFICIENT_SUPPORT = 4 cells
HOLDOUT_VALIDATED_PROVISIONAL       = 1 cell
FORWARD_MONITORED_STRONG            = 1 cell
```

A3.2 remains WAIT MORE / PRECALIBRATION.

## 8. Next repair — storage leak hardening

The one-time cleanup recovered A2, but new orphan atomic temp files were already
observed again under:

```text
research/spot_v4_sonar_forward_validation_v1
research/spot_v4_sonar_clean_forward_cohort_v2
```

The writers use PID-named atomic temp files. Interrupted writers can leave large
`.tmp` files behind. This is not a trading-logic defect, but it can consume the
small free-space margin and cause A2 to hit the 120 GiB guard again.

Next bounded engineering task:

```text
add stale-temp self-cleanup to the two Sonar atomic writers
+ protect live writer PID/temp
+ deterministic tests
+ exact-SHA deploy
+ verify no new orphan accumulation
```

Do not lower the A2 disk guard as a substitute.

## 9. Evidence snapshot

Machine-readable review snapshot:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_BS_DATA_HYGIENE_A2_RECOVERY-20261001T153500Z/
evidence_review.snapshot.json
```

This snapshot records SHA256 provenance for the A2, FAST Admission,
false-negative, consumed-plan, R4, R5, and A3.2 source files.
