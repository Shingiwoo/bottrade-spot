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
        ├── same-generation structural stop
        ├── recomputed 4%/2R TP1
        ├── nearest-resistance target-room fit
        ├── risk / SMC / freshness / anti-chase
        └── ordered replay if ex-ante plan qualifies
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
| Timing / invalidation / full-plan forensics | Research tooling only |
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
- Market Intelligence as a historical READY gate;
- live orders.

## Evidence boundary before R2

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

RR-corrected R1 added the missing minimum-RR invariant and showed:

```text
SNDK anchored RR  = 1.649566 < 2.0
PLUME anchored RR = 1.554913 < 2.0
```

Therefore stop widening alone is HOLD.

## Full-plan recompute R2 boundary

`SPOT_V4_GENERATION_ANCHORED_FULL_PLAN_RECOMPUTE_R2` is read-only and has `EXECUTION_EFFECT=NONE`.

For compressed rows only it recomputes, at the frozen RC1 READY timestamp:

```text
same-generation support invalidation
        ↓
existing plan builder recomputes TP1 = max(4%, 2R)
        ↓
existing mode target cap
        ↓
R2 target-room gate:
recomputed TP1 must fit nearest active resistance room
        ↓
existing mode risk cap
        ↓
SMC direction
        ↓
closed-frame freshness
        ↓
existing anti-chase
```

The generic room gate alone is insufficient after widening structural risk because 4% available room does not guarantee that a 4.8% or 5.2% 2R target is reachable before the nearest active resistance. R2 therefore compares the recomputed target percentage directly with `nearest_resistance_room_pct`.

If no active nearest resistance exists, the target-room state is `OPEN_ROOM_NO_ACTIVE_RESISTANCE`.

## Freshness and historical market guard

R2 uses canonical `market_guard.evaluate_frame_set_freshness` on the point-in-time closed frames.

Historical order-book and exchange-status exactness is not reconstructed. Because recomputation occurs at the exact timestamp of an already-frozen RC1 READY, market-guard evidence is recorded as inherited from that frozen READY timestamp, with:

```text
full_live_book_executability_exact = false
```

No future outcome is used in stop, target, support, mode or READY selection.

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

The project does not keep a known-deficient paper owner indefinitely merely to collect more evidence from the same known defect. Live-money promotion remains a separate gate.

## Documentation ownership

Architecture changes must update this file, `README.md`, `CHANGELOG.md`, `RELEASE_MANIFEST.md`, and the affected domain documentation in the same branch/PR.

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).
