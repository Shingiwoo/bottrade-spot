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
BOUNDED ADMISSION SCHEDULER (active RC1 current-priority owner)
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
      timing / geometry / direction forensics
                 ↓
      admission-latency forensic
                 ↓
      fair-admission scheduler shadow V1
      (selection-only; no runtime ownership)
                 ↓
      promotion bottleneck forensic V3
      (dynamic-HL + trigger attribution; no runtime ownership)
```

Canonical owners remain unchanged:

| Domain | Owner |
|---|---|
| Discovery mutable state | V4 |
| Active bounded admission scheduler | V4 RC1 current priority |
| WATCH / ARMED lifecycle | V4 |
| Generation/rearm qualification | V4 |
| Canonical paper READY | V4 |
| Paper candidate freeze | V4 |
| Settlement/outcome | V4 |
| Telegram trading messages | V4 presentation adapter |
| Fair-admission scheduler V1 | Research tooling only |
| Promotion Bottleneck Forensic V3 | Research tooling only |
| Timing / invalidation / full-plan / direction / execution taxonomy forensics | Research tooling only |
| Live Binance orders | NONE |

## Active admission scheduler semantics

RC1.1 formally admits every recent V4 discovery before the `max_symbols` slice, so legacy WATCH/ARMED is not a hard eligibility requirement. However current ranking is lexicographic:

```text
watch_rank
  2 = legacy ARMED
  1 = legacy WATCH
  0 = neither
then
movement priority
then
discovery timestamp
then
last-seen timestamp
```

Because `watch_rank` is the first key, any WATCH/ARMED symbol outranks every no-stage discovery regardless of movement. With `max_symbols=60`, this can create de-facto starvation when at least 60 higher-stage symbols remain active.

This is now treated as a scheduler/coverage concern rather than a room/risk/SMC/trigger concern.

## Fair-admission research boundary

`SPOT_V4_FAIR_ADMISSION_SCHEDULER_SHADOW_V1` is a selection-only research comparator. It does not run the generation evaluator and makes no additional Binance market-data calls.

It reads the same recent-discovery pool and compares:

```text
CURRENT
  top 60 by existing watch-rank-first priority

SHADOW
  adaptive least-recently-selected fairness lane
  + remaining current-priority lane
  = same total 60-symbol budget
```

The initial target full-pool coverage horizon is 75 minutes, based on the admission forensic's >=20% mover episode p25 discovery-to-+4% time of 75.1056 minutes. This is not a trading threshold.

At an observed pressure point of about 474 active unique symbols:

```text
fair_slots     = ceil(474 * 5 / 75) = 32
priority_slots = 28
total          = 60
```

Research state is stored under `/mnt/spot/ext/replay`, never active runtime `paper/` state.

```text
EXECUTION_EFFECT       = NONE
STRATEGY_CHANGE        = NO
COHORT_RESET           = NO
LIVE_ORDER_CHANGE      = NO
PRODUCTION_GATE_CHANGE = NO
READY_CREATED          = 0
MARKET_DATA_REQUESTS   = 0 additional
```

## Admission-latency evidence

`SPOT_V4_ADMISSION_LATENCY_FORENSIC_V1` produced the following episode-level diagnostics:

```text
>=+4% mover episodes  = 2000
  V4 before +4%       = 682
  V4 after +4%        = 447
  no V4 event         = 871
  READY before +4%    = 62

>=+12% mover episodes = 491
  V4 before +4%       = 227
  V4 after +4%        = 173
  no V4 event         = 91
  READY before +4%    = 12

>=+20% mover episodes = 229
  V4 before +4%       = 122
  V4 after +4%        = 94
  no V4 event         = 13
  READY before +4%    = 6
```

The tracker can emit overlapping episodes for one symbol, so these are not independent trade samples. The evidence is used to diagnose funnel latency only.

## Promotion Bottleneck Forensic V3 boundary

After admission was separated from strategy gates, V3 isolates two post-admission maturation hypotheses without changing the owner graph above.

Frozen scope:

```text
PRIMARY FALSE NEGATIVE = TUT / RED / LA / XAI
MIXED CONTROLS         = ACE / EDEN / GPS
ROOM CONTROL           = ONG
LATE-READY CONTROL     = OPN
```

### H1 — persistent acceptance structural pullback

The running acceptance implementation receives the original generation's higher-low evidence and freezes `structural_pullback` before scanning the later acceptance window. By contrast, the later generation-at-acceptance evaluator recomputes the latest higher-low from candles closed by the acceptance timestamp.

V3 does not change that implementation. It adds a read-only comparator:

```text
CURRENT
original generation HL
→ frozen structural_pullback
→ closed-candle acceptance search

COUNTERFACTUAL
for each closed 5M candle after trigger
→ recompute latest HL point-in-time
→ same EMA13 hold requirement
→ same opposing-volume contraction
→ same acceptance proxy
→ unchanged generation evaluator
→ unchanged fresh-generation rearm contract
```

Dynamic acceptance is not sufficient for READY. It must still pass current room, support/maturity, risk/stop safety, SMC, CVD/freshness, anti-chase, and final-trigger semantics.

### H2 — final-trigger attribution

The current final trigger is audited as implemented:

```text
trigger_valid =
    higher_low
    AND persistent_acceptance
    AND volume_accel >= configured minimum
    AND local_chase <= configured limit
```

V3 records the pass/fail attribution of all four components and verifies stored-vs-recomputed formula parity. This is specifically intended to turn TUT's broad `TRIGGER_CONFIRMATION_REQUIRED` blocker into an exact cause before any threshold discussion.

V3 invariants:

```text
EXECUTION_EFFECT       = NONE
STRATEGY_CHANGE        = NO
COHORT_RESET           = NO
LIVE_ORDER_CHANGE      = NO
PRODUCTION_GATE_CHANGE = NO
THRESHOLD_CHANGE       = NO
MIN_ROOM_PCT           = 4.0 unchanged
```

See [`SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3.md`](SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3.md).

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

`stable_generation_id()` includes `trigger_at`; frequent generation IDs therefore do not by themselves prove a churn bug. Promotion persistent acceptance is taken from candidate evidence, not from repeated event count under one generation ID.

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
- Fair Admission Scheduler Shadow V1 as the active paper scheduler;
- Dynamic Higher-Low acceptance as active paper policy;
- final-trigger threshold changes from V3 forensic output;
- Market Intelligence as a historical READY gate;
- live orders.

## Research evidence evolution

RC2 timing V1 and multi-generation V2 proved that lower-timeframe timing and earlier-generation selection can help individual cases but do not repair the key stop controls consistently.

Generation-anchored invalidation separated compressed stops from valid structural stops followed by fresh rearm. Full-plan R2 then showed geometry repair was not discriminative: SNDK could be repaired while PLUME passed the same gates and remained `STOP_FIRST`.

Direction Quality V1 found no clean pre-READY discriminator. THETA holdout was not caught by any of the five frozen clean rules. Execution Failure Taxonomy V1 found earlier lower-timeframe timing evidence in all nine rows, including partial-recovery controls, so timing evidence alone is not a successor rule.

Admission Latency Forensic V1 then separated a real pre-evaluation scheduler bottleneck from strategy maturation. FAIR Admission Scheduler V1 remains the forward coverage experiment. Promotion Bottleneck Forensic V3 runs independently to determine whether the remaining post-admission false negatives are caused by static original-HL acceptance, one exact final-trigger component, or valid unchanged safety geometry.

## Freshness and historical market guard

Research scripts may use canonical closed-frame freshness where methodologically valid. Historical order-book and exact executed-flow state are not invented from OHLCV.

Where historical live-book exactness is unavailable, it remains explicitly unavailable rather than being inferred.

## Structural stop / rearm separation

A valid structural stop remains terminal for that generation. Later recovery can only become a new opportunity through a fresh generation/rearm. ROBO-like cases are not converted into wider first trades.

## Paper READY and settlement

A qualified V4 generation becomes canonical READY only through the active V4 PAPER owner. Research scripts operate outside the active owner and cannot rewrite historical candidate ownership.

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

The fair-admission shadow and Promotion Bottleneck Forensic V3 send no Telegram messages.

See [`SPOT_TELEGRAM_PRESENTATION_CONTRACT.md`](SPOT_TELEGRAM_PRESENTATION_CONTRACT.md).

## Runtime immutability

The active runtime executes the frozen snapshot under:

```text
/home/coin_screener_v4_0_0_rc1_1/app
```

The mutable checkout `/home/bottrade-spot-sync` is research/preparation only. Advancing Git HEAD does not mutate the active cohort. A scheduler or promotion strategy change requires a reviewed successor runtime/cohort.

## Version evolution model

```text
active version N
      ↓
forward evidence identifies a specific defect
      ↓
forensic diagnosis
      ↓
shadow correction with unchanged safety budget
      ↓
source correction + tests + replay + docs
      ↓
version N+1 PAPER cutover only when correction is established
```

Research evidence that fails to identify a discriminative correction is retained as a negative result and must not be converted into threshold churn merely to produce a successor version.

Live-money promotion remains a separate gate.

## Documentation ownership

Architecture changes must update this file, `README.md`, `CHANGELOG.md`, `RELEASE_MANIFEST.md`, and the affected domain documentation in the same branch/PR.

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).

## Signal-plane boundary — V1

<!-- SPOT_V4_SIGNAL_PLANES_V1_SYNC_2026_09_09 -->

```text
BOTTRADE-SPOT
  Signal Plan
    ├─ RESEARCH SIGNAL  -> SIMULATE only
    └─ CANONICAL READY  -> existing execution intake contract

BOTTRADE-EXECUTE
  policy/routing owner
    ├─ SIMULATE
    └─ SANDBOX -> BINANCE_DEMO | BINANCE_TESTNET

LIVE -> HARD BLOCK
```

The producer owns signal geometry and eligibility; it does not own final execution permission. Research evidence cannot authorize sandbox or live exchange mutation. Canonical READY compatibility is preserved.

## Opportunity recall and persistent-opportunity research boundary

<!-- SPOT_OPPORTUNITY_RECALL_V1_SYNC_2026_09_09 -->

```text
DISCOVERY
  ↓
OPPORTUNITY RECALL / EPISODE IDENTITY
  ↓
PERSISTENT OPPORTUNITY (research)
  ├─ DORMANT / BASE / REACCUMULATION
  ├─ PRE_IGNITION
  ├─ STRUCTURE_FORMING
  └─ ENTRY_WINDOW
       15M structure + 5M execution
       1H secondary confidence only

CANONICAL READY OWNER
  = unchanged by this research branch
```

The core invariant is `LINEAGE = persistent` and `STRUCTURE = dynamically recomputed`. Time or child-generation changes do not terminate a thesis by themselves; only explicit hard invalidation does. Persistent acceptance and similar confirmation facts are retained as profile/strategy evidence in this research path rather than universal execution authority.

