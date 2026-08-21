# SPOT V4 Incremental Generation State V1 — Phase D

## Status

Phase D starts only after Phase C reached minimum natural acceptance.

Accepted Phase-C evidence at 2026-08-21 10:08 UTC:

- bootstrap completed cleanly;
- 3 completed post-bootstrap natural evidence cycles;
- 139 incremental plans;
- 139 parity passes;
- 0 parity mismatches;
- 0 observer errors;
- 2,291 finalized generations skipped;
- 36 pending tails rechecked;
- 21 new generations observed;
- 15 incremental generations evaluated;
- cumulative parity rate 1.000000;
- mismatch artifact count 0.

This is `MINIMUM_PASS`, not production-owner approval. Phase C must keep running toward the strong gate while Phase D is implemented and validated.

## Phase-D objective

Replace repeated historical generation evaluation with incremental replay as a per-symbol paper owner candidate while preserving the existing full replay as a fail-closed fallback.

Phase D does **not** change:

- strategy version `4.0.0-rc1-paper`;
- room threshold 4%;
- freshness threshold 12 minutes;
- risk policy;
- SMC policy;
- anti-chase policy;
- scheduler / FAIR policy;
- max symbols 60;
- Telegram semantics;
- live-order policy.

## Ownership contract

Per symbol:

```text
checkpoint missing / invalid
prefix mismatch
pending-tail mismatch
identity mismatch
checkpoint digest mismatch
incremental exception
        |
        v
FULL_REPLAY_FALLBACK
        |
        v
refresh checkpoint from canonical full replay
```

Only a validated checkpoint with a matching detection prefix may use:

```text
INCREMENTAL_REPLAY
```

The full replay fallback remains mandatory. No candidate implementation may silently continue after invalid checkpoint state.

## Important freshness correction before ownership

A terminal projection is not timeless.

The live owner uses `candidate_is_fresh(accepted_at, observed_at, max_age)` on every natural cycle. Therefore a checkpointed qualified READY from an earlier cycle must be revalidated against the **current** cycle timestamp.

Required behavior:

```text
checkpoint terminal qualified
        |
        +-- still fresh --> terminal short-circuit, matching full replay break
        |
        +-- now stale ----> latest_feed=None
                            latest_stage=V4_READY_STALE_NOT_FROZEN
                            continue later detections if present
```

Without this rule, a prior READY could remain fresh forever when no generation is replayed, or an incremental tail could run even though current full replay would still break at the earlier fresh READY.

Phase-D tests must cover both cases before any runtime wiring.

## Files introduced in the first Phase-D implementation step

- `screener_v33/spot_v4/incremental_generation_replay.py`
- `screener_v33/spot_v4/incremental_generation_owner.py`
- `tests/test_spot_v4_incremental_generation_owner_v1.py`
- `docs/SPOT_V4_INCREMENTAL_GENERATION_STATE_V1_PHASE_D.md`

This first step deliberately does **not** modify:

- `scripts/spot_v4_paper_rearm_rc1.py`;
- `scripts/spot_v4_paper_rearm_rc1_1.py`;
- `scripts/spot_v4_live_rearm_shadow_v1.py`;
- `screener_v33/spot_v4/live_hot_path.py`;
- active runtime files.

## Candidate modules

### `incremental_generation_replay.py`

Provides the shared tail replay semantics needed by the owner candidate:

- validated incremental plan only;
- terminal freshness normalization;
- pending-tail recheck;
- new-generation evaluation;
- current-cycle freshness test;
- exact stage/feed/prior projection;
- replay counters;
- checkpoint advancement.

### `incremental_generation_owner.py`

Provides per-symbol ownership routing:

```text
valid incremental state
    -> incremental replay
    -> advance checkpoint

invalid / unsafe state
    -> canonical full replay callback
    -> checkpoint refresh
```

Any incremental exception also falls back to full replay.

The module reports:

```text
EXECUTION_EFFECT=PAPER_OWNER_CANDIDATE_NOT_INSTALLED
LIVE_OWNER=False
PRODUCTION_INSTALLED=False
```

until explicit runtime integration is added in a later Phase-D commit.

## Phase-C gate encoded in Phase D

Minimum gate:

- evidence cycles >= 3;
- parity comparisons >= 50;
- parity passes == comparisons;
- parity mismatches == 0;
- observer errors == 0;
- finalized skipped > 0.

Strong gate:

- evidence cycles >= 5;
- parity comparisons >= 100;
- all minimum conditions remain true.

Phase D implementation may begin at minimum pass. Production-owner promotion must not be inferred from minimum pass alone.

## Required validation before wiring

1. exact branch/base SHA verification;
2. exact scoped diff verification;
3. Python compile;
4. Phase-D targeted unit tests;
5. existing Phase A/B/C targeted tests;
6. full repository regression;
7. source contract confirms no wrapper/live-engine mutation in D1;
8. freshness-aging synthetic test passes;
9. full-replay fallback tests pass;
10. active runtime remains untouched.

## Next Phase-D step after D1 validation

Only after D1 tests pass:

- integrate the per-symbol owner candidate into an isolated candidate wrapper;
- keep full replay fallback per symbol;
- add owner telemetry for incremental/fallback counts and fallback reasons;
- run historical/bounded parity against the integrated owner path;
- run controlled paper canary;
- compare actual cycle duration and stage timings;
- do not change strategy thresholds to compensate for throughput.

## Promotion boundary

Phase D is not production owner until all of the following are true:

```text
PHASE_C_STRONG_PASS or equivalent extended evidence
PHASE_D_TARGETED_TESTS=PASS
PHASE_D_FULL_REGRESSION=PASS
PHASE_D_FALLBACK_CONTRACT=PASS
PHASE_D_INTEGRATED_PARITY=PASS
PHASE_D_PAPER_CANARY=PASS
POLICY_DRIFT=0
LIVE_ORDER_CHANGED=NO
```

Even then, throughput acceptance is separate. If frame fetch plus trigger detection still prevents a <=5 minute natural cycle, a later throughput phase must address those components without relaxing freshness or qualification policy.
