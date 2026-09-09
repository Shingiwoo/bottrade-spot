# Spot Opportunity Recall — Phase 1 Runtime Acceptance

Date: 2026-09-09

## Verdict

Real-runtime evidence satisfies the Phase-1 gates required before Persistent Opportunity research can proceed.

```text
EPISODE_IDENTITY=PASS
CAUSAL_ORDERING=PASS
DEDUP=PASS
WINNER_CONTROL_COHORT=PASS
VET_FIXTURE=PASS
REQUIRED_FIXTURE_COVERAGE=PASS
PHASE1_ACCEPTANCE=PASS
```

This acceptance is research-only and does not authorize a canonical READY policy change.

```text
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

## Runtime evidence sources

The acceptance run used current retained Spot evidence from:

```text
paper/scheduler_selection_v1.jsonl
research/spot_v4_early_watch_latency_decomposition_20260827_v2.json
research/spot_v4_never_ready_forward_outcome_tracker_v1/anchors/
research/spot_v4_never_ready_forward_outcome_tracker_v1/current/
paper/latest_states.before_rc1_1_presentation.json
logs/discovery_20260819T160002Z.log
```

The generated runtime receipt is retained at:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_opportunity_recall_forensic_v1/latest_phase1_acceptance.json
```

## Denominators

```text
broad_unique_symbols                = 473
scheduler_rows                      = 3752
scheduler_invalid_json_rows         = 1

latency_exact_episode_count_raw     = 59
latency_exact_episode_count_causal  = 58
latency_legacy_quarantine_count     = 1

tracker_anchor_exact_opportunities  = 480
tracker_current_opportunities       = 582
tracker_24h_complete                = 400
tracker_24h_winner_ge4              = 183
tracker_24h_control_lt4             = 217

generation_collision_count          = 0
latency_duplicate_episode_count     = 0
tracker_duplicate_opportunity_count = 0
```

The scheduler JSONL is actively written. One malformed/incomplete row was skipped by the bounded forensic reader and is recorded in the receipt rather than hidden.

## Causal quarantine

One legacy row is excluded from causal latency calculations:

```text
episode_id = AMPUSDT:20260826T0804Z
first_discovered_at_minute = 2026-08-26T08:04:00Z
event_observed_at          = 2026-08-26T02:15:05.060936Z
reason                     = EVENT_OBSERVED_BEFORE_DISCOVERY
```

This is treated as a legacy join/anchoring defect and remains visible in the acceptance receipt.

A separate semantic correction is important:

```text
event_trigger_at < opportunity detection
```

is not automatically a causal violation because `event_trigger_at` can be provenance from an older generation. Phase-1 causal ordering therefore rejects an `event_observed_at` or delivery before opportunity discovery, while generation trigger provenance may legitimately precede the opportunity checkpoint.

## VET regression fixture

The runtime itself provides the required delayed-ignition regression evidence.

### 13 August

From `paper/latest_states.before_rc1_1_presentation.json`:

```text
symbol        = VETUSDT
state         = V4_WATCH
generation_id = SG-a7d9541ddf833f448ce4
observed_at   = 2026-08-13T09:50:04.801511Z
trigger_at    = 2026-08-13T09:44:59.999000Z
blocker       = PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED
```

Historical discovery logs on 13 August also repeatedly show VET as `PRE_PUMP_STRUCTURE_ARMED` / `ARMED` / `PRE_PUMP_WATCH` around the same price region. This confirms that VET was repeatedly visible to the system rather than being a one-off checkpoint.

### 19 August — 23:00 WIB

From `logs/discovery_20260819T160002Z.log`:

```text
VETUSDT
lane       = SQUEEZE
status     = WAIT_TRG
price      = 0.00468
change24   = +5.76%
score      = 13/27
trigger    = 0.004787
TP1        = 0.0055778141
warn       = 0
```

Market context in the same run:

```text
structure4H = UP_WEAK
CVD         = NEUTRAL
BBW         = SQZ_EXP
OBV         = TREND_OK
```

The same log ends with:

```text
Tidak ada READY_SIGNAL yang lolos revalidasi.
```

Therefore the VET regression target is not based only on chart hindsight. The system itself had an early WATCH lineage on 13 August and a `WAIT_TRG` candidate at approximately `0.00468` on 19 August 23:00 WIB, yet did not produce READY.

## Required fixture coverage

The current retained evidence contains all mandatory fixture symbols:

```text
VETUSDT  = PRESENT
FFUSDT   = PRESENT
TUTUSDT  = PRESENT
BICOUSDT = PRESENT
MOVRUSDT = PRESENT
ONGUSDT  = PRESENT
```

These fixtures are regression cases, not symbol-specific tuning targets.

## Consequence

Phase 1 is closed for the purpose of beginning Phase-2 research.

The permitted next step is:

```text
PERSISTENT OPPORTUNITY ENGINE
+
DYNAMIC REQUALIFICATION
```

with the following invariant:

```text
LINEAGE   = persistent
STRUCTURE = dynamically recomputed
```

No canonical READY cutover is authorized by this acceptance alone.
