# SPOT V4 — SONAR EARLY EVIDENCE BRIDGE SEB-1 CLOSEOUT

Date: 2026-10-01  
Status: **SEB-1 SOURCE COMPLETE / MERGED / RUNTIME ACTIVATION DEFERRED**  
Repository: `Shingiwoo/bottrade-spot`

## 1. Exact source provenance

```text
SEB-1 implementation PR = #563
implementation merge SHA = 1fa88cdb1bd2eefc09494909769a91ddf24b3721
base main before SEB-1   = 3bb1703ae90e74ffb114c7e8e788200452fd7f5c

RUNTIME_CUTOVER          = NO
SERVICE_RESTART          = NO
NEW_SCHEDULER            = NO
THRESHOLD_CHANGE         = NO
ANTI_CHASE_CHANGE        = NO
CANONICAL_GATE_CHANGE    = NO
READY_CHANGE             = NO
PAPER_CHANGE             = NO
TELEGRAM_CHANGE          = NO
BE_CHANGE                = NO
LIVE_ORDER_CHANGE        = NO
```

Runtime activation remains intentionally deferred to SEB-7 exact-SHA deployment.

## 2. Implemented source

New core model:

```text
screener_v33/spot_v4/early_evidence_bridge_v1.py
MODEL = SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1
SCHEMA_VERSION = 1.0.0
MODE = RESEARCH_PRESENTATION_ONLY
```

New runner:

```text
scripts/spot_v4_early_evidence_bridge_v1.py
```

Existing External Intelligence runner now invokes the bridge fail-open after
persisting its own source state:

```text
scripts/spot_v4_external_intelligence_shadow_v1.py
```

No dedicated timer or service was added.

## 3. Bounded ledger contract

Frozen initial policy:

```text
retention_hours        = 72
episode_gap_seconds    = 1800
fresh_seconds          = 900
max_episodes           = 500
max_events_per_episode = 64
```

The bridge does **not** write an unbounded event history. Runtime artifacts,
when eventually activated, are bounded:

```text
research/spot_v4_early_evidence_bridge_v1/latest.json
research/spot_v4_early_evidence_bridge_v1/state.json
```

## 4. Three-clock provenance

SEB-1 keeps these clocks distinct:

```text
source_observed_at
  -> external_first_seen_at / external_last_seen_at

runtime_ingested_at
  -> external_runtime_first_ingested_at
  -> external_runtime_last_ingested_at

bridge_observed_at
  -> bridge_first_seen_at / bridge_last_seen_at
```

A recently fetched old source event does not become fresh merely because
`fetched_at` is recent. Freshness requires both source and runtime-ingestion
recency.

## 5. Stable episode identity

SEB-1 external episode identity is:

```text
symbol
+ bounded early-evidence episode
+ stable source-event anchor
```

It is explicitly not symbol-only.

If an earlier source event arrives late and overlaps an already known episode:

- `external_first_seen_at` may move earlier to the newly proven source time;
- existing `episode_id` stays stable;
- existing source-event identity anchor stays stable;
- historical source time is not rewritten from current state.

Canonical `opportunity_id/generation_id` linkage is still deferred to SEB-2.

## 6. Internal evidence semantics

SEB-0 proved that retained Micro/Threshold state cannot reconstruct the exact
Oct-1 episode-first internal timestamp for HEMI/MOVR.

SEB-1 therefore freezes:

```text
internal_first_seen_at     = null
internal_first_seen_status = NOT_AVAILABLE_CAUSALLY
```

unless exact causal evidence exists in a future stage.

The bridge may record:

```text
internal_bridge_first_seen_at
internal_current_state
internal_peak_state
internal_peak_at
```

where these represent what the bridge causally observed from current internal
state. A later NORMAL/DECAY/EXTENDED state does not erase a stronger state
previously observed by the bridge.

## 7. BS linkage remains deferred

SEB-1 deliberately does not perform current BS identity joining:

```text
current_opportunity_id = null
current_generation_id  = null
current_bs_present      = null
current_bs_status       = DEFERRED_TO_SEB2
current_plan_available  = null
```

No synthetic plan is created.

## 8. Authority

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false
changes_admission = false
changes_score = false
ready_mutation = false
paper_mutation = false
telegram_mutation = false
be_mutation = false
live_order_change = false
```

## 9. Validation

The VPS system/runtime Python environments do not include `pytest`.
Validation therefore used direct-file/self-contained Python harnesses rather
than installing or mutating the VPS environment.

Results:

```text
SEB-1 ledger + External Intelligence + sidecar = 16 / 16 PASS
Micro Sonar regression                        =  4 /  4 PASS
TOTAL RELEVANT                                = 20 / 20 PASS
Python compile validation                     = PASS
git diff --check                              = PASS
```

A live-data probe was run from the source worktree with output isolated to:

```text
/mnt/spot/ext/tmp/seb1_final_probe
```

It did not modify production runtime state.

Probe result at validation time:

```text
MODEL              = SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1
episodes_retained  = 211
persistent         = 79
multi_hit          = 51
fresh              = 8

probe files:
latest.json
state.json
```

### HEMI fixture

Original HEMI episode was reconstructed from persisted external source data:

```text
external_first_seen_at                = 2026-10-01T10:35:09Z
external_runtime_first_ingested_at    = 2026-10-01T10:39:25.754478Z
external_event_count                  = 3
external_peak_alerts_this_hour        = 3
internal_first_seen_at                = null
current_bs_status                     = DEFERRED_TO_SEB2
```

A later HEMI alert-counter reset is retained as a separate bounded episode
instead of overwriting the earlier episode.

### MOVR fixture

The earliest retained MOVR episode starts at:

```text
external_first_seen_at                = 2026-10-01T04:46:59Z
external_runtime_first_ingested_at    = 2026-10-01T05:10:01.552549Z
internal_first_seen_at                = null
current_bs_status                     = DEFERRED_TO_SEB2
```

The persisted source contains continuing MOVR micro-acceleration after the
initial 11:46–12:04 WIB sequence, so the bounded episode contains more than
the eight originally frozen fixture rows. This is source-derived persistence,
not outcome backfill.

## 10. Operational note

The bridge runner is wired fail-open into the existing External Intelligence
sidecar source path. Its child timeout is bounded to five seconds. The live
probe completed in under one second on the current VPS.

Because SEB-7 owns exact-SHA production activation, this source wiring is
merged but not yet active in production.

## 11. Next exact task

```text
SEB-2 — CURRENT BS CAUSAL JOIN
```

SEB-2 may link a bridge episode to current canonical
`opportunity_id/generation_id` only when the relationship can be proven
causally.

It must not:

- rewrite historical external timestamps;
- use symbol-only final identity;
- bind stale generations;
- use future outcome/MFE;
- change threshold or anti-chase;
- change canonical qualification/READY;
- integrate the Trade Decision Board yet;
- integrate Candidate Detail yet;
- deploy production runtime before SEB-7.
