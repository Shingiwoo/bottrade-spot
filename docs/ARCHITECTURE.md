# SPOT V4 Current Architecture

## Status

```text
ACTIVE_RUNTIME_PATCH = 4.0.0-rc1.1-paper
ACTIVE_STRATEGY       = 4.0.0-rc1-paper
EXECUTION_MODE        = PAPER_ONLY
LIVE_TRADING          = false
BLOCK_LIVE_ORDER      = true
```

Active runtime:

```text
/home/coin_screener_v4_0_0_rc1_1
```

Frozen runtime source SHA:

```text
851e6ed825f59e2dd470e81956a220a84fe9269d
```

Strategy cohort clock:

```text
2026-08-13T08:08:14Z
```

Presentation-only patch clock:

```text
2026-08-13T09:53:46Z
```

## Ownership model

```text
Binance Spot public data
        ↓
V4 native discovery
        ↓
V4 tracker / journal
        ↓
V4 generation evaluator
        ↓
WATCH / ARMED / BLOCKED CURRENT GENERATION
        ↓
fresh-generation rearm
        ↓
canonical V4 PAPER READY
        ├── Telegram presentation adapter
        └── immutable paper freeze
                 ↓
           settlement ledger
                 ↓
           RC1 forward cohort
                 ↓
           entry-timing forensic
                 ↓
           RC2 fast-entry / multi-generation research
                 ↓
           generation-anchored invalidation V1
                 ↓
           RR-corrected anchored invalidation V1 R1
```

Canonical owners remain unchanged:

| Domain | Owner |
|---|---|
| Discovery mutable state | V4 |
| WATCH / ARMED lifecycle | V4 |
| Generation/rearm qualification | V4 |
| Canonical paper READY | V4 |
| Paper candidate freeze | V4 |
| Settlement/outcome | V4 |
| Telegram trading messages | V4 presentation adapter |
| Timing / invalidation forensics | Research tooling only |
| Live Binance orders | NONE |

## Generation-scoped strategy semantics

A lineage may contain multiple structural generations:

```text
LINEAGE
  ├── GENERATION 1 -> blocked / terminal
  ├── GENERATION 2 -> fresh structure
  └── GENERATION 3 -> later fresh structure
```

A blocker or terminal outcome in one generation does not permanently poison later generations. Each fresh generation recomputes structure, room, support/invalidation, risk, RR, SMC, freshness, CVD confirmation and anti-chase.

Stable identities remain separated:

```text
lineage_id
  -> generation_id
       -> plan_snapshot_id
```

## Safety invariants

The active RC1 PAPER strategy and current research preserve:

```text
MIN_ROOM_PCT              = 4.0
MIN_RR                    = 2.0
EMA13_HOLD_MIN_BARS       = 4 where required
LIVE_TRADING              = false
BLOCK_LIVE_ORDER          = true
```

The current research does **not** silently promote:

- a new room threshold;
- a new risk cap;
- a new RR threshold;
- SUPPORT_15M-only policy;
- a global 1m/3m READY replacement;
- global stop widening;
- historical Market Intelligence as a READY gate;
- live orders.

## Latest RC1 evidence boundary

2026-08-17 refresh:

```text
FROZEN / AUDITED                  = 27
TP1_FIRST                         = 10
STOP_FIRST                        = 17
CANONICAL_TP1_RATE_PCT            = 37.037037
DIRECTION_FAILURE_CANDIDATE       = 4
REPAIR_LATE_OR_TIGHT_EXECUTION    = 6
FRAME_OR_SYMBOL_ERROR_COUNT       = 0
```

The entry-timing forensic and RC2 multi-generation replay show that lower-timeframe timing alone is not sufficient for the repair class. No EMA V3 / direct fast-entry promotion is implied.

## Generation-anchored invalidation V1

V1 selects without future outcome input:

```text
latest mature generation before frozen RC1 READY
        ↓
latest mature support geometry from that same generation
before frozen READY
```

Compressed LONG invalidation is detected when the frozen stop is above the generation breakout/reclaim floor or remains materially tighter than same-generation support while not protecting below the higher-low structure.

Candidate replacement:

```text
replacement_invalid = min(
    frozen_invalid,
    same_generation_support_invalid,
)
```

V1 correctly separated structural lifecycle classes. In particular:

```text
SNDK -> compressed-stop candidate
ROBO -> valid structural stop followed by fresh rearm
```

On the 27-signal cohort V1 preserved all 10 baseline winners and found four `VALID_STRUCTURAL_STOP_THEN_REARM` cases.

## RR contract defect discovered in V1

The V1 anchored-plan builder preserved baseline entry and baseline canonical TP1 while widening the stop, but it only enforced risk cap. It did not fail closed when reward:risk fell below the existing canonical minimum.

Observed compressed controls:

```text
SNDK anchored RR TP1  = 1.649566
PLUME anchored RR TP1 = 1.554913
canonical minimum RR  = 2.0
```

Therefore the original V1 `COUNTERFACTUAL_READY` state for those plans was not canonical-valid and its promotion verdict is superseded.

This is not evidence to lower RR. It is evidence that stop geometry and target geometry must remain coupled.

## RR-corrected anchored invalidation V1 R1

`SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1_R1` keeps V1 support selection and lifecycle logic, but eligibility is now:

```text
point-in-time same-generation support exists
        ↓
anchored stop computed
        ↓
existing risk cap PASS
        ↓
RR_TP1 >= 2.0 PASS
        ↓
otherwise COUNTERFACTUAL_NOT_READY
```

The R1 forensic still preserves baseline TP1. It does **not** automatically push TP1 farther to manufacture RR=2.

If a later successor study recomputes target after widening stop, it must recompute the complete plan point-in-time:

```text
entry
anchored invalidation
minimum 4% / 2R target floor
nearest-resistance room
mode target cap
risk cap
SMC direction
market freshness
anti-chase
```

Only a fully valid plan could become a successor READY candidate.

## Structural stop / rearm separation

A valid structural stop is not rewritten merely because price later recovers.

```text
VALID_STRUCTURAL_STOP_THEN_REARM
  old generation invalidates structurally
  + fresh mature generation forms after STOP
  -> old trade remains STOP
  -> new generation may independently qualify later
```

ROBO is the key control for this behavior.

Retrospective lifecycle labels remain forensic only and cannot be used as READY inputs because they depend on later outcome evidence.

See [`SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md`](SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md).

## Paper READY and settlement

A qualified V4 generation becomes canonical READY only through the active V4 PAPER owner. Candidates are frozen before outcome evidence. Research scripts operate downstream and cannot rewrite historical ownership.

## Telegram presentation boundary

Canonical presentation contract:

```text
INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1
```

Routes remain:

```text
V4 WATCH / ARMED -> HM_EARLY_WATCH -> 🚀 PEMANTAUAN AWAL
V4 READY         -> HM_SMC_CONFIRMED -> 🔥 SIAP ENTRY
SYSTEM           -> SYSTEM -> ⚙️ SISTEM
```

See [`SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`](SPOT_TELEGRAM_PRESENTATION_CONTRACT.md).

## Runtime immutability

The active runtime executes:

```text
/home/coin_screener_v4_0_0_rc1_1/app
```

The mutable checkout `/home/bottrade-spot-sync` is research/preparation only. Advancing Git HEAD does not mutate the active cohort. A strategy change requires a reviewed successor runtime/cohort.

## Version evolution model

```text
active version N
      ↓
forward evidence identifies a specific defect
      ↓
forensic diagnosis
      ↓
source correction + tests + replay + docs
      ↓
version N+1 PAPER cutover only when canonical gates remain intact
      ↓
N retained as historical / rollback evidence
```

The project does not retain a known-deficient owner indefinitely, but it also does not promote a repair that succeeds only by violating an existing safety contract.

Live-money promotion remains a separate gate.

## Documentation ownership

Architecture changes must update this file, `README.md`, `CHANGELOG.md`, `RELEASE_MANIFEST.md`, `docs/SPOT_V4_0_0_UPGRADE_PLAN.md`, and affected domain documentation in the same branch/PR.

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).