# Spot Opportunity Recall Forensic — 2026-09-09

## Scope

This forensic is research-only and measures whether Spot discovery opportunities are converted into WATCH / ARMED / READY before material movement is consumed.

No production policy is changed.

```text
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

## Source semantics

Two denominators are deliberately kept separate.

### Broad symbol persistence cohort

Source: `paper/scheduler_selection_v1.jsonl`.

This is used for:

- earliest discovered / WATCH / ARMED timestamps available for each symbol;
- descriptive maximum `peak_move_pct` seen by the persistence ledger;
- discovery-to-promotion latency.

`peak_move_pct` here is **not automatically standardized 24h MFE** and must not be used directly for expectancy.

### Standardized Never-Ready 24h opportunity cohort

Source: `research/spot_v4_never_ready_forward_outcome_tracker_v1/{anchors,current}`.

This tracker has explicit `opportunity_id`, `generation_id`, geometry anchor, and standardized 24-hour `mfe_pct` / `mae_pct` after the anchor.

It is a **selected NEVER_READY cohort**. Therefore the fraction with `ready_transition=false` is not a system-wide READY failure rate. The useful statistic is how much material forward movement exists inside candidates that were never promoted.

### Episode-aware latency cohort

Source: `spot_v4_early_watch_latency_decomposition_20260827_v2.json`.

This is used for move-consumed and blocker attribution. Legacy `event_blockers` can be either a string or list; the runtime adapter normalizes strings atomically.

## Current runtime evidence

### Broad cohort

Current complete ledger aggregation:

```text
UNIQUE_SYMBOLS = 473

>=4%  = 462
>=20% = 177
```

For descriptive movers `>=4%`:

```text
NEVER_WATCH = 48
NEVER_ARMED = 56

discovery -> WATCH
median = 13.88h
p90    = 173.84h

discovery -> ARMED
median = 21.89h
p90    = 197.77h
```

For descriptive movers `>=20%`:

```text
NEVER_WATCH = 5
NEVER_ARMED = 6

discovery -> WATCH
median = 11.76h
p90    = 68.02h

discovery -> ARMED
median = 17.53h
p90    = 79.78h
```

This shows that the promotion delay is often measured in hours and, in the tail, days.

## Standardized 24h Never-Ready outcome

Current tracker snapshot:

```text
CURRENT_OPPORTUNITIES          = 582
HORIZON_COMPLETE_WITH_MFE      = 400
```

Exclusive 24h MFE buckets:

```text
<4%       = 217
4-<8%     = 67
8-<12%    = 46
12-<20%   = 39
20-<30%   = 16
30-<50%   = 12
>=50%     = 3
```

Cumulative material movement inside this selected Never-Ready cohort:

```text
>=4%  = 183
>=8%  = 116
>=12% = 70
>=20% = 31
>=30% = 15
>=50% = 3
```

Top standardized 24h examples include:

```text
ZKCUSDT   +66.07%
MOVRUSDT  +54.56%
PROMUSDT  +50.77%
PROMUSDT  +43.59%
HEMIUSDT  +42.19%
ZKPUSDT   +40.04%
```

The conclusion is not "READY failure = 100%"; that would be circular because this tracker specifically follows never-ready opportunities. The conclusion is:

> A material number of candidates that never become READY still produce large 24-hour MFE after valid geometry exists.

This makes Never-Ready false-negative analysis a first-class requirement for the next entry engine.

## Episode-aware latency

For the unique-symbol earliest-notification sample:

```text
N = 32
>=4% movers = 28
```

Among those 28 movers:

```text
move consumed at notification
median = 10.14%
p90    = 21.88%

first discovery -> observed promotion event
median = 1418.57 minutes
       ≈ 23.64 hours
```

After correcting legacy blocker normalization:

```text
PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED = 28 / 28
```

This confirms the previous systemic diagnosis: persistent acceptance is over-dominant in the missed/late mover cohort.

## Important history correction

A symbol-level snapshot can misclassify a coin as `NEVER_WATCH` when an earlier historical episode already reached WATCH. Therefore:

```text
SYMBOL SNAPSHOT != EPISODE LIFECYCLE
```

Examples such as QI/KAT/AERO must be evaluated using episode identity, not only the latest selection snapshot.

The V1 dataset contract therefore prioritizes:

```text
episode_id
opportunity_episode_id / opportunity_id
detection_id
lineage_id
```

and marks symbol-only aggregation as provisional/descriptive.

## Fixtures

Mandatory forensic fixtures should include:

- VET — detection lineage beginning on 13 August and later requalification opportunity around 19 August;
- FF — early discovery with delayed downstream qualification in multiple cohorts;
- MIRA — comparison case that eventually reached V4_SHADOW_READY;
- BICO / TUT — major delayed-promotion examples;
- ZKC / MOVR / PROM / HEMI / ZKP — standardized 24h never-ready high movers;
- ONG — major mover positive-control for a symbol that did eventually show READY in V4 event history.

These names are regression fixtures, not strategy-specific tuning targets.

## Architectural consequence

The evidence supports a new research path:

```text
BUY_ALL / DISCOVERY
        ↓
PERSISTENT OPPORTUNITY EPISODE
        ↓
DORMANT / REACCUMULATION / PRE-IGNITION
        ↓
DYNAMIC REQUALIFICATION
        ↓
15M PRIMARY STRUCTURE
        ↓
ENTRY PLAN
        ↓
5M EXECUTION PRECISION
        ↓
READY
```

For FAST / MEDIUM research:

```text
15M = primary entry structure
5M  = execution precision
1H  = context / confidence, not universal entry blocker
```

Real safety gates remain hard:

- liquidity;
- structural invalidation;
- risk cap;
- severe chase;
- data freshness;
- market hard risk.

Evidence such as BOS, CHoCH, HL, EMA acceptance, volume, relative strength, SMC, support maturity, and resistance ladder should be evaluated as strategy/profile evidence rather than automatically composing one universal all-AND entry veto.

## Next acceptance metrics

Any successor entry engine must be paired against current behavior on the same episodes and report:

```text
ENTRY_RECALL_4PCT
ENTRY_RECALL_8PCT
ENTRY_RECALL_20PCT
NEVER_READY_FALSE_NEGATIVE_RATE
median / p90 move_consumed_at_entry
TP1_FIRST / STOP_FIRST
MFE / MAE
```

Initial timing objective remains:

```text
median move_consumed_at_entry < 3%
preferably < 2%
```

No threshold or production READY policy should be changed until the paired causal replay demonstrates improved recall without unacceptable direct-SL / control degradation.
