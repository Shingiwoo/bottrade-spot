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
      RC2 timing replay V1/V2
                 ↓
      generation-anchored invalidation V1/R1
                 ↓
      full-plan recompute R2
                 ↓
      READY direction-quality forensic V1
                 ↓
      THETA holdout + execution-failure taxonomy V1
        ├── exact frozen-rule holdout, no refit
        └── 6 repair + 3 mature partial-recovery taxonomy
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
| Timing / invalidation / full-plan / direction / execution taxonomy forensics | Research tooling only |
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

The active RC1 PAPER strategy and current research preserve:

```text
MIN_ROOM_PCT              = 4.0
MIN_REWARD_RISK           = 2.0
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
- full-plan R2 as READY policy;
- Direction Quality V1 candidate rules as READY blockers;
- Execution Failure Taxonomy V1 as execution policy;
- Market Intelligence as a historical READY gate;
- live orders.

## Research evidence evolution

RC2 timing V1 and multi-generation V2 proved that lower-timeframe timing and earlier-generation selection can help individual cases but do not repair the key stop controls consistently.

Generation-anchored invalidation then separated:

```text
SNDK
  compressed RC1 stop above/inside its generation structural floor

ROBO
  RC1 stop already below the generation structural floor
  + later fresh structural generations
  → VALID_STRUCTURAL_STOP_THEN_REARM

PLUME
  compressed relative to same-generation support
  but deeper anchored stop still loses
```

RR-corrected R1 added the minimum-RR invariant and showed:

```text
SNDK anchored RR  = 1.649566 < 2.0
PLUME anchored RR = 1.554913 < 2.0
```

Therefore stop widening alone is HOLD.

## Full-plan recompute R2 result

`SPOT_V4_GENERATION_ANCHORED_FULL_PLAN_RECOMPUTE_R2` was read-only with `EXECUTION_EFFECT=NONE` and recomputed structural stop, 4%/2R TP1, target-room fit, existing risk cap, SMC, frame freshness, and anti-chase for compressed candidates.

The decisive result was not discriminative:

```text
SNDK  → COUNTERFACTUAL_READY → TP1_FIRST
PLUME → COUNTERFACTUAL_READY → STOP_FIRST
```

So geometry repair can be necessary for some cases but is insufficient as an eligibility discriminator. R2 remains unpromoted.

## READY direction-quality forensic V1 result

`SPOT_V4_READY_DIRECTION_QUALITY_FORENSIC_V1` evaluated only point-in-time evidence visible before READY for a frozen cohort of 10 winners and 4 confirmed direction failures.

Validated result:

```text
FEATURE_FLAG_COUNT                        = 23
CANDIDATE_RULE_COUNT                      = 15
ZERO_WINNER_FALSE_REJECT_RULE_COUNT       = 5
BEST_CLEAN_DIRECTION_FAILURE_REJECT_COUNT = 1
RESEARCH_VERDICT                          = NO_CLEAN_PRE_READY_DIRECTION_DISCRIMINATOR_IN_V1
```

No V1 rule is a canonical READY blocker.

## THETA holdout and execution-failure taxonomy boundary

`SPOT_V4_EXECUTION_FAILURE_TAXONOMY_V1` is downstream research tooling only.

Its first task treats THETA as a true holdout after THETA matured from unresolved to confirmed direction failure. The tool validates the exact frozen Direction Quality V1 summary and exact five clean rules before applying them to THETA. THETA cannot be used to refit or regenerate those rules.

Its second task freezes a nine-row descriptive execution cohort:

```text
6 original REPAIR_LATE_OR_TIGHT_EXECUTION
+
3 mature bounded-window PARTIAL_POST_STOP_RECOVERY
  SYN
  MITO
  SNDKB
```

The taxonomy may report timing evidence, entry-improvement observations, post-stop recovery and frozen-plan geometry. It explicitly does not claim that earlier timing or a different stop/target caused the historical outcome.

```text
EXECUTION_EFFECT       = NONE
STRATEGY_CHANGE        = NO
COHORT_RESET           = NO
LIVE_ORDER_CHANGE      = NO
PRODUCTION_GATE_CHANGE = NO
```

## Freshness and historical market guard

Research scripts may use canonical closed-frame freshness where methodologically valid. Historical order-book and exact executed-flow state are not invented from OHLCV.

Where historical live-book exactness is unavailable, it remains explicitly unavailable rather than being inferred.

## Structural stop / rearm separation

A valid structural stop remains terminal for that generation. Later recovery can only become a new opportunity through a fresh generation/rearm. ROBO-like cases are not converted into wider first trades.

## Paper READY and settlement

A qualified V4 generation becomes canonical READY only through the active V4 PAPER owner. Research scripts operate downstream and cannot rewrite historical candidate ownership.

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

Research evidence that fails to identify a discriminative correction is retained as a negative result and must not be converted into threshold churn merely to produce a successor version.

Live-money promotion remains a separate gate.

## Documentation ownership

Architecture changes must update this file, `README.md`, `CHANGELOG.md`, `RELEASE_MANIFEST.md`, and the affected domain documentation in the same branch/PR.

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).
