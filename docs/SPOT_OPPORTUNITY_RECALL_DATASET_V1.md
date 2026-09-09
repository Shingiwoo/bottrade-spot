# SPOT Opportunity Recall Dataset V1

## Status

`SPOT_OPPORTUNITY_RECALL_DATASET_V1` is **research-only**.

It does not change:

- canonical `READY`;
- strategy thresholds;
- paper execution;
- Telegram routing;
- live-order eligibility.

## Why this dataset exists

Spot discovery has repeatedly found symbols before material expansion, while downstream promotion can be late or never happen. Historical high-mover trackers also contain repeated checkpoints for the same symbol, so raw observation counts must not be treated as independent setups.

The dataset therefore measures the entire opportunity funnel:

```text
first detection
→ WATCH
→ ARMED
→ READY
→ +4 / +8 / +12 / +20 / +30 / +50
```

The primary question is no longer only "did a READY signal win?" It is also:

> Of all opportunities that later moved materially, how many were converted into an entry before the move was consumed?

## Identity contract

Identity is selected in this order:

1. `episode_id`;
2. `opportunity_episode_id`;
3. `detection_id`;
4. `lineage_id`;
5. symbol-only fallback.

`generation_id` does **not** split a stable opportunity episode. Generations are retained as child evidence.

When only a symbol is available, the builder emits:

```text
identity_quality = PROVISIONAL_SYMBOL_FALLBACK
```

Such rows are suitable for descriptive recall audits but must not be presented as a count of independent setups.

## Magnitude classes

Exclusive classes:

```text
MOVE_LT4
MOVE_4_8
MOVE_8_12
MOVE_12_20
MOVE_20_30
MOVE_30_50
MOVE_50_PLUS
MOVE_100_PLUS
```

`peak_move_pct` from historical persistence ledgers is accepted as descriptive evidence. It is **not automatically a standardized 24-hour MFE**. Trading expectancy must use a cohort with a consistent forward horizon.

## Ignition classes

Ignition uses, in priority order:

1. `first_valid_15m_structure_at`;
2. `first_armed_at`;
3. `first_watch_at`.

Classes:

```text
FAST_IGNITION           <= 2h
MEDIUM_IGNITION          2h–12h
DELAYED_IGNITION        12h–72h
LONG_DELAYED_IGNITION    3d–7d
DORMANT_REACTIVATION     >7d
NO_IGNITION_OBSERVED
```

This supports persistent-opportunity cases such as a detection that remains dormant for days and later re-qualifies into a tradable 15-minute structure.

## Lifecycle classes

```text
NEVER_WATCH
WATCH_ONLY
ARMED_NO_READY
READY_EARLY
READY_AFTER_4PCT
READY_AFTER_8PCT
READY_AFTER_12PCT
READY_AFTER_20PCT
READY_AFTER_30PCT
READY_AFTER_50PCT
READY_THRESHOLD_TIME_UNKNOWN
```

A `HARD_MISS` at threshold N means the episode reached N% but never produced READY.

## Recall metrics

For each threshold, V1 emits:

- reached episode count;
- episodes with known first-threshold timestamp;
- READY before threshold count;
- `entry_recall_known_time`;
- hard-miss count/rate.

Recall is intentionally computed only where first-threshold time is known. V1 does not infer a "READY before +4%" result merely from final MFE.

## Core episode fields

The builder preserves or derives:

```text
first_internal_detected_at
first_telegram_notified_at
first_detected_price

first_watch_at
first_armed_at
first_ready_at

first_4pct_at
first_8pct_at
first_12pct_at
first_20pct_at
first_30pct_at
first_50pct_at

price_at_watch
price_at_armed
price_at_ready

move_consumed_at_watch_pct
move_consumed_at_armed_pct
move_consumed_at_ready_pct

first_valid_15m_structure_at
first_valid_5m_execution_at

max_mfe_4h
max_mfe_12h
max_mfe_24h
max_mfe_72h
max_mfe_7d
mae_pct

blocker_at_detection
blocker_at_first_4pct
blocker_at_first_8pct
blocker_before_ignition
```

## Intended evidence sources

V1 accepts JSON and JSONL and tolerates common historic wrappers:

```text
entries
ranking
candidates
observations
records
items
episodes
rows
```

Expected sources include persistence/selection ledgers, V4 stage events, early-watch outcome trackers, and episode-aware timing forensic outputs.

An actively-written JSONL file can have an incomplete final physical line. V1 ignores only that final incomplete row; malformed JSON earlier in the file is an error.

## Golden cases

The first research run should explicitly inspect:

- VET: persistent opportunity / delayed ignition / missed initial promotion;
- FF: early discovery with long discovery→WATCH/ARMED latency;
- QI, KAT, AERO: material movers that can remain `NEVER_WATCH`;
- MIRA: a comparison case that eventually produced `V4_SHADOW_READY`;
- BICO, TUT, SCRT, SC, T, ONG: large-move / delayed-promotion fixtures.

The purpose is not to tune rules to these names. They are regression cases for the systemic opportunity-recall problem.

## Acceptance before any policy change

A future Entry Engine candidate should be compared against canonical behavior using at least:

```text
ENTRY_RECALL_4PCT
ENTRY_RECALL_8PCT
ENTRY_RECALL_20PCT
hard_miss_rate
never_watch_rate
never_ready_rate
median/p90 move_consumed_at_entry
TP1_FIRST / STOP_FIRST
MFE / MAE
```

Initial timing objective:

```text
median move_consumed_at_entry < 3%
preferably < 2%
```

This objective is not permission to weaken real safety gates. Liquidity, structural invalidation, risk cap, severe chase, data freshness, and market hard-risk remain safety constraints.
