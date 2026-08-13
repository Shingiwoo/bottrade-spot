# SPOT V4.0.0 Upgrade Program

## Status

Development branch only.

```text
TARGET_VERSION=4.0.0
CURRENT_DEV_VERSION=4.0.0-dev.3
ARCHITECTURE_VERSION=SPOT_V4_GENERATION_SCOPED_REARM_V2
EXECUTION_EFFECT=NONE
CANONICAL_V3335_CHANGED=NO
FINAL_VERSION_PROMOTION=HOLD
```

`4.0.0` must not be written to the canonical `VERSION` file until the V4 shadow,
cohort, paper-lifecycle and regression gates in this document pass.

## Source-of-truth

V4 development starts from the validated Spot v3.3.35 runtime-sync baseline plus
the V6 continuation research lineage. Futures R3.4.1 is a design/evidence
reference only; Futures-specific leverage, funding, SHORT execution and live-order
behavior are not copied into Spot.

## P0 — Promotion / re-arm architecture

Implemented in `screener_v33/spot_v4/contracts.py` and extended by
`screener_v33/spot_v4/generation_rearm_v2.py`.

Contracts:

- stable macro `lineage_id` independent from raw scanner episode IDs;
- stable `generation_id` for each fresh structural impulse;
- mutable `plan_snapshot_id` separated from generation identity;
- terminal outcome does not blacklist the symbol;
- blocked non-terminal generation does not permanently blacklist the lineage;
- immutable blocker snapshots are scoped by generation and stage;
- post-terminal and post-block fresh-generation recovery paths;
- continuation acceptance proxy using fresh trigger + structural pullback/HL +
  EMA13 hold >=4 closed bars on 5M or 15M + contracting opposing volume;
- fresh room geometry is recomputed for each new generation while the minimum
  room remains 4%;
- current CVD divergence remains a confirmation blocker until current-generation
  recovery or buy-volume acceleration + fresh price acceptance is confirmed;
- room, geometry, stop-safety, SMC, data freshness and late-chase revalidation
  remain mandatory;
- READY is separated from exact paper executability;
- blocker-group attribution;
- one effective active generation per family while preserving historical rows.

A fully qualified recovery result is only `V4_READY_CANDIDATE_SHADOW`. It cannot
create canonical `READY_SIGNAL`.

The following are unchanged during shadow validation:

- Spot risk cap;
- minimum room policy;
- SMC thresholds;
- anti-chase thresholds;
- canonical READY ownership;
- Telegram READY ownership;
- paper executor.

## P0.5 — False-negative denominator / observability

Implemented in `scripts/spot_v4_false_negative_cohort_audit_v1.py`.

The completed v3.3.35 168h forward journal demonstrated that a mutable
`latest_primary_blocker` is not reliable historical attribution. V4 therefore
uses append-only blocker snapshots and measures lifecycle progress against the
first +4% forward milestone using a unique-symbol denominator.

Audit classes:

```text
READY_BEFORE_4
ARMED_BEFORE_4_MISSED_READY
WATCH_BEFORE_4_NO_ARMED
DISCOVERY_BEFORE_4_NO_WATCH
LATE_OR_MISSED_DISCOVERY
```

The auditor is read-only, standard-library only, and does not alter production.

## P0.6 — ARMED-miss generation re-arm replay

Implemented in `scripts/spot_v4_armed_miss_generation_rearm_replay_v1.py`.

This replay consumes the fixed `ARMED_BEFORE_4_MISSED_READY` denominator from the
completed 168h audit. For each symbol it anchors at the already-observed ARMED
timestamp, scans later closed-candle fresh generations point-in-time, requires
persistent continuation acceptance, recomputes unchanged normalized Spot room,
risk, support, SMC and anti-chase geometry, then intersects that result with
`SPOT_V4_GENERATION_REARM_V2`.

Primary comparison policy:

```text
CANDIDATE_SELECTION=EARLIEST_QUALIFIED_GENERATION_PER_SYMBOL
OUTCOME_USED_FOR_SELECTION=NO
EMA13_HOLD_MIN_BARS=4
ROOM_MINIMUM_PCT=4.0
CANONICAL_READY_CREATED=NO
FULL_LIVE_BOOK_EXECUTABILITY_EXACT=NO
```

Only the earliest qualifying candidate per symbol enters the primary historical
precision denominator. `TP1_FIRST` and `STOP_FIRST` are the resolved outcomes;
`NO_FILL` or other unresolved states are not silently counted as losses. At
least 10 resolved candidates are required before the historical precision read
is considered interpretable, and >=60% TP1 is only a historical research floor.
This report can never satisfy the genuinely-forward promotion gate.

The historical S/R engine represents no active resistance as
`room_gate_pass=True` with no numeric resistance-room percentage. The replay
records an explicit compatibility adapter that maps this open-room condition to
the existing 4% minimum boundary for the V2 contract. This does not reduce the
room threshold and is surfaced in report metadata. Exact historical CVD
reconstruction is also not claimed.

## P1 — Recall / movement intelligence

Implemented in `screener_v33/spot_v4/calibration.py`.

Contracts:

- forward-mover denominator with first +4/+8/+12/+20/+50/+100 timestamps;
- DISCOVERED/WATCH/ARMED/READY timing versus first +4%;
- movement classes: small <10%, medium 10–20%, large >20%;
- hierarchical calibration by setup, lane, regime, HTF location, freshness and
  prior-move-consumed bucket;
- prior move consumed and remaining-edge estimates;
- minimum sample states: INSUFFICIENT / PROVISIONAL / SUFFICIENT / STRONG;
- temporal fit-before support to prevent training/evaluation leakage.

Calibration decisions are annotations only until a forward cohort validates them.

## P2 — Adaptive target model

Implemented in `screener_v33/spot_v4/targets.py`.

Contracts:

- ATR-aware structural target clustering;
- cluster threshold = max(0.35% of entry, 0.5 × ATR15M%);
- durable leader evidence required for LEADER/EXTREME target profiles;
- NORMAL / CONTINUATION / LEADER / EXTREME target horizons;
- balanced target selection across the full structural envelope;
- canonical TP1 preserved during research;
- bounded research extensions only after structural/canonical evidence exists;
- post-fill TP1/TP2 RR revalidation;
- +4% remains a separate research partial-milestone, not a canonical TP change.

## P3 — Lifecycle / profit-lock research

Implemented in `screener_v33/spot_v4/lifecycle.py` and `lifecycle_v2.py`.

Contracts:

- only fully-contained price bars between actual paper open and close are scored;
- MFE, MAE, MFE-R, MAE-R, target first-hit times, giveback and stage history;
- same-bar target/stop ambiguity is preserved rather than ordered by hindsight;
- staged lock activates only on the bar after the milestone is confirmed;
- policies: PREVIOUS_MILESTONE_LOCK, HALF_REACHED_R_LOCK,
  QUARTER_REACHED_R_LOCK;
- Spot net-PnL research includes entry/exit fees and excludes Futures funding;
- historical/post-close fixtures are excluded from promotion evidence;
- forward promotion gate defaults to >=50 scored forward trades, >=65% net win
  rate, PF >=2.0 and hypothetical net PnL above actual management.

Passing the P3 gate creates only a candidate for separate paper-shadow promotion.
It never changes the executor automatically.

## P4 — Forward shadow

P4 remains the genuinely forward evidence collector. Dev.3 does not mutate the
existing canonical v3.3.35 READY feed. Generation-recovery candidates must first
be validated by replay and then added to a separate forward-frozen shadow cohort
before any canonical integration is considered.

Existing P4 cutover state, frozen snapshots and settlements must not be reset.

## Acceptance targets

Historical V6/R5 baseline:

```text
HIGH_MOVER_CONTROLS=12
READY_SYMBOL_COVERAGE=4/12
RESOLVED_READY_GENERATIONS=15
TP1_FIRST=8
STOP_FIRST=7
CANONICAL_TP1_RATE=53.33%
```

Completed v3.3.35 168h operational acceptance:

```text
RUN_COUNT=489
VALID_RUN_COUNT=489
CANONICAL_READY=4
OPERATIONAL_ACCEPTANCE=PASS
QUALITY_EVIDENCE=INSUFFICIENT_SAMPLE
```

Completed false-negative denominator:

```text
HIGH_MOVER_SYMBOL_COUNT=66
READY_BEFORE_4=1
ARMED_BEFORE_4_MISSED_READY=42
WATCH_BEFORE_4_NO_ARMED=3
DISCOVERY_BEFORE_4_NO_WATCH=19
LATE_OR_MISSED_DISCOVERY=1
```

Minimum V4 promotion targets remain:

```text
READY_SYMBOL_COVERAGE >= 7/12 on the historical control replay
FORWARD_FINALIZED     >= 50 genuinely forward/scored trades
FORWARD_NET_WIN_RATE  >= 65%
FORWARD_PROFIT_FACTOR >= 2.0
NET_COMPARISON        > current/reference management
RISK_POLICY_CHANGE    NO
ROOM_POLICY_CHANGE    NO
SMC_RELAXATION        NO
ANTI_CHASE_RELAXATION NO
```

Coverage improvement without precision preservation is a rejection.

## Final `4.0.0` gate

The canonical version may be promoted to `4.0.0` only after all of the following:

1. V4 contract checker PASS;
2. all targeted V4 tests PASS with DeprecationWarning treated as error;
3. full repository regression PASS;
4. 12-symbol high-mover replay completed with documented baseline comparison;
5. completed 168h false-negative denominator is reproducibly audited;
6. 42-symbol ARMED-before-4 replay is completed using earliest-candidate,
   no-outcome-selection methodology;
7. zero-READY/fresh-generation candidates receive immutable blocker attribution;
8. blocked-generation re-arm improves coverage without lowering safety gates;
9. fresh room recomputation preserves the 4% minimum;
10. second-impulse re-arm improves coverage without dropping precision below the
    historical research floor;
11. adaptive target model has no canonical target mutation during research;
12. lifecycle/profit-lock evidence is forward-frozen before entry;
13. no historical fixture is counted as forward promotion evidence;
14. >=50 genuinely forward finalized/scored candidate trades satisfy >=65% net
    win rate, PF >=2.0 and positive net comparison;
15. paper executor remains unchanged until a separate executor promotion review;
16. frozen v3.3.35 acceptance/P4 evidence remains preserved;
17. after canonical V4 integration, a new acceptance clock is started because
    core execution semantics have changed.

## Rollback

Until final promotion, rollback is checkout of the validated v3.3.35
source-of-truth commit. V4 files remain additive and have no execution effect.
