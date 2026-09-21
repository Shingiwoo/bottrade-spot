# Spot V4 — ESP Outcome Settlement V1 Deployment Closeout

Date: 2026-09-21/22

Final status: **DEPLOYED / RUNTIME PARITY PASS / NATURAL SETTLEMENT ACTIVE**

## Final deployment provenance

```text
DEPLOY_SHA=13c9bbe22cd356196618b9cc41e88b1485d6330b
PR_IMPLEMENTATION=#188
SERVICE_RESTART=NO
NEW_SERVICE=NO
NEW_TIMER=NO
```

Runtime files were copied from the detached exact-SHA worktree only.

## Runtime hash parity

```text
screener_v33/spot_v4/early_setup_profile_outcome_settlement_v1.py
sha256=fdd2224bd52604e8b6af2f6ccca93331f633fd88de2ae27a50fc603fac07c8f1
PARITY=PASS

scripts/spot_v4_mtf_early_w3_telegram_cadence_v1.py
sha256=5fbd034b74646ca9d9860d34b1599160376134e54f39cb80cbc4a1be12385626
PARITY=PASS
```

Runtime compile:

```text
COMPILE=PASS
```

## Runtime contract

```text
MODEL=SPOT_V4_EARLY_SETUP_PROFILE_OUTCOME_SETTLEMENT_V1
SCHEMA_VERSION=1.0.0
FIRST_TOUCH_RESOLUTION=5M_CLOSED_CANDLE
SAME_CANDLE_POLICY=AMBIGUOUS
HORIZON_HOURS=24
DEFAULT_MAX_CANDIDATES_PER_CYCLE=4
OUTCOME_SELECTION_FEEDBACK=NO
```

## First real smoke cycle

A bounded real-data smoke cycle was run after runtime parity using the production module against the existing immutable ESP registration set.

```text
observed_at=2026-09-21T22:37:18.999656Z
source_registration_count=39
selected_this_cycle=4
current_snapshot_count=4
terminal_event_count=3
decisive_count=3
TP1_FIRST=1
STOP_FIRST=2
decisive_tp1_rate_pct=33.33
finalized_24h_count=1
error_count_this_cycle=0
```

This was deployment validation only. It did not mutate the source ESP registrations or any canonical trading authority.

## Natural orchestration evidence

The next eligible root-owned MTF cadence launched the deployed code naturally.

```text
cadence_process_started_at≈2026-09-21T22:45:12Z
settlement_observed_at=2026-09-21T22:45:14.058103Z
source_registration_count=39
selected_this_cycle=4
current_snapshot_count=8
terminal_event_count=5
decisive_count=5
TP1_FIRST=2
STOP_FIRST=3
decisive_tp1_rate_pct=40.0
risk_cap_pass_decisive_count=5
risk_cap_pass_tp1_rate_pct=40.0
finalized_24h_count=1
error_count_this_cycle=0
rejected_source_reason_counts={}
status=PASS_OUTCOME_SETTLEMENT
```

Therefore natural runtime orchestration is confirmed.

## Bootstrap semantics

The settlement plane may read ESP registrations that already existed when the settlement module was deployed because those source files are already immutable, outcome-free feature-freeze artifacts.

```text
source_registration_backfill=ALLOWED_EXISTING_IMMUTABLE_ESP_ONLY
historical_candidate_backfill=false
selection_uses_outcome=false
```

This is not a historical reconstruction of candidates. It only settles previously frozen forward ESP identities.

## Artifact evidence

Runtime output:

```text
research/spot_v4_early_setup_profile_outcome_settlement_v1/
├── state.json
├── latest_summary.json
├── current/
├── terminal_events/
└── finalized/
```

Observed file mode:

```text
0644
```

so SentinelX/Frix can audit the outcome plane without root file reads.

## Authority boundary

```text
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PROFILE_AUTHORITY_MUTATION=NO
TARGET_AUTHORITY_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
OUTCOME_SELECTION_FEEDBACK=NO
CANONICAL_PROMOTION=NO
```

## Operational note

The canonical five-minute paper owner continues to exhibit pre-existing long cycles and lock skips. This settlement layer runs inside the already-existing detached MTF cadence and did not create a new service or timer.

## Closeout verdict

```text
FINAL_STATUS=DEPLOYED_NATURAL_SETTLEMENT_ACTIVE
DEPLOY_SHA=13c9bbe22cd356196618b9cc41e88b1485d6330b
RUNTIME_HASH_PARITY=PASS
COMPILE=PASS
REAL_DATA_SMOKE=PASS
NATURAL_ORCHESTRATION=PASS
FIRST_TOUCH_SETTLEMENT=ACTIVE
24H_FORENSIC_FINALIZATION=ACTIVE
SOURCE_IMMUTABILITY=PRESERVED
OUTCOME_FEEDBACK=NO
ERROR_COUNT=0
SOURCE_REGISTRATIONS_AT_CLOSEOUT=39
DECISIVE_AT_CLOSEOUT=5
TP1_FIRST_AT_CLOSEOUT=2
STOP_FIRST_AT_CLOSEOUT=3
FINALIZED_24H_AT_CLOSEOUT=1
NEXT_STATE=ACCUMULATE_DECISIVE_FORWARD_EVIDENCE
```

No further deployment action is required for this wave.
