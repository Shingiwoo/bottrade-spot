# SPOT V4 Current Architecture

## Status

```text
ACTIVE_RUNTIME_PATCH = 4.0.0-rc1.1-paper
ACTIVE_STRATEGY       = 4.0.0-rc1-paper
EXECUTION_MODE        = PAPER_ONLY
LIVE_TRADING          = false
BLOCK_LIVE_ORDER      = true
```

Current active runtime:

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
           RC1 cohort evidence
                 ↓
      entry timing forensic V1
                 ↓
      RC2 timing replay V1
                 ↓
      RC2 multi-generation replay V2
                 ↓
      generation-anchored invalidation forensic V1
        ├── frozen-stop structural-position audit
        ├── same-generation support geometry
        ├── ordered stop counterfactual
        └── structural-stop / fresh-rearm separation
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

A blocker or terminal outcome in one generation does not permanently poison later generations. Each fresh generation recomputes structure, room, support/invalidation, risk, SMC, freshness, CVD confirmation and anti-chase.

Stable identities remain separated:

```text
lineage_id
  -> generation_id
       -> plan_snapshot_id
```

## Safety invariants

The active RC1 PAPER strategy and the current research branch preserve:

```text
MIN_ROOM_PCT              = 4.0
EMA13_HOLD_MIN_BARS       = 4 where the continuation contract requires it
LIVE_TRADING              = false
BLOCK_LIVE_ORDER          = true
```

The current work does **not** silently promote:

- a new room threshold;
- a new risk cap;
- a new RR threshold;
- SUPPORT_15M-only policy;
- a global 1m/3m READY replacement;
- global stop widening;
- Market Intelligence as a historical READY gate;
- live orders.

## RC1 timing evidence boundary

`SPOT_V4_ENTRY_TIMING_FORENSIC_V1` preserves `TP1_FIRST` signals as controls and originally grouped `STOP_FIRST + original TP1 later` as `REPAIR_LATE_OR_TIGHT_EXECUTION`. This label is hindsight diagnosis only, not a READY input.

RC2 V1 tested bounded 1m/3m timing against the latest mature generation. RC2 V2 expanded that to every mature generation in the bounded pre-READY window. V2 validation at `218552cb9bca0d02d99cbaa07760c3d9a027aed2` passed documentation, `51` targeted tests, `760` full regression tests, and zero replay frame errors. It preserved all six RC1 winners but still did not convert the two original repair controls.

The V2 drill-down then separated the two controls:

```text
SNDK
  frozen invalidation above fresh breakout/reclaim floor
  same-generation mature support existed lower

ROBO
  frozen invalidation already below breakout and higher-low structure
  wider earlier-generation stop still produced STOP_FIRST
```

This is why the next correction is invalidation/lifecycle specific rather than another EMA variant.

## Generation-anchored invalidation forensic boundary

`SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1` is read-only and has `EXECUTION_EFFECT=NONE`.

It selects, without future outcome input:

```text
latest mature generation before frozen RC1 READY
        ↓
latest mature support geometry from the same generation
that existed before RC1 READY
```

A LONG stop is considered compressed when it sits above the generation breakout/reclaim floor, or is materially tighter than same-generation support while not protecting below the higher-low structure.

A replacement stop is considered only when that point-in-time support already existed:

```text
replacement_invalid = min(
    frozen_invalid,
    same_generation_support_invalid,
)
```

The counterfactual preserves the frozen RC1 entry and canonical TP1. It enforces the most conservative existing Main-mode risk cap. If support evidence is absent or the resulting risk exceeds the existing cap, the replay fails closed.

This design prevents the system from solving a bad signal by simply making the stop wider.

## Structural stop / rearm separation

For stopped signals the forensic redetects mature structural generations after the canonical stop event. A post-stop generation counts only when its higher-low was confirmed before its trigger.

Retrospective classes are:

```text
PRESERVE_RC1_WINNER

TIGHT_EXECUTION_REPAIR_CONFIRMED
  compressed frozen stop
  + point-in-time anchored replacement
  + ordered replay becomes TP1_FIRST

VALID_STRUCTURAL_STOP_THEN_REARM
  original stop already structurally anchored
  + original TP1 later
  + fresh mature generation forms after STOP

STRUCTURAL_STOP_RECOVERY_UNRESOLVED
  structural stop + later recovery
  but no fresh-generation proof yet
```

These labels are forensic only. They cannot be fed into READY because they use later outcome information.

See [`SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md`](SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1.md).

## Paper READY and settlement

A qualified V4 generation becomes canonical READY only through the active V4 PAPER owner. The candidate is frozen before outcome evidence. Research scripts operate downstream and cannot rewrite historical candidate ownership.

## Telegram presentation boundary

Current presentation contract:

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

The active runtime executes the frozen snapshot under:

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
version N+1 PAPER cutover when correction is established
      ↓
N retained as historical / rollback evidence
```

The project does not keep a known-deficient paper owner indefinitely merely to collect more evidence from the same known defect. Live-money promotion remains a separate gate.

## Documentation ownership

Architecture changes must update this file, `README.md`, `CHANGELOG.md`, `RELEASE_MANIFEST.md`, and the affected domain documentation in the same branch/PR.

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).