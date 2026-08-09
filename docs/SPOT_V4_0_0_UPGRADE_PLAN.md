# SPOT V4.0.0 Upgrade Program

## Status

Development branch only.

```text
TARGET_VERSION=4.0.0
CURRENT_DEV_VERSION=4.0.0-dev.1
EXECUTION_EFFECT=NONE
CANONICAL_V3335_CHANGED=NO
FINAL_VERSION_PROMOTION=HOLD
```

`4.0.0` must not be written to the canonical `VERSION` file until the V4 shadow,
cohort, paper-lifecycle and regression gates in this document pass.

## Source-of-truth

V4 development starts from the validated Spot v3.3.35 runtime-sync baseline plus
the V6 continuation research lineage.  Futures R3.4.1 is a design/evidence
reference only; Futures-specific leverage, funding, SHORT execution and live-order
behavior are not copied into Spot.

## P0 — Promotion / re-arm architecture

Implemented in `screener_v33/spot_v4/contracts.py`.

Contracts:

- stable macro `lineage_id` independent from raw scanner episode IDs;
- stable `generation_id` for each fresh structural impulse;
- mutable `plan_snapshot_id` separated from generation identity;
- terminal outcome does not blacklist the symbol;
- post-terminal second-impulse state machine;
- continuation acceptance proxy using fresh trigger + structural pullback/HL +
  EMA13 hold >=4 closed bars on 5M or 15M + contracting opposing volume;
- room, geometry, stop-safety and late-chase revalidation remain mandatory;
- READY is separated from exact paper executability;
- blocker-group attribution;
- one effective active generation per family while preserving historical rows.

The following are unchanged during shadow validation:

- Spot risk cap;
- minimum room policy;
- SMC thresholds;
- anti-chase thresholds;
- canonical READY ownership;
- Telegram READY ownership;
- paper executor.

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

Implemented in `screener_v33/spot_v4/lifecycle.py`.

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

## Acceptance targets

Current V6/R5 baseline:

```text
HIGH_MOVER_CONTROLS=12
READY_SYMBOL_COVERAGE=4/12
RESOLVED_READY_GENERATIONS=15
TP1_FIRST=8
STOP_FIRST=7
CANONICAL_TP1_RATE=53.33%
```

Minimum V4 promotion targets:

```text
READY_SYMBOL_COVERAGE >= 7/12
CANONICAL_TP1_RATE   >= 60%
TARGET_QUALITY_GOAL   65-70%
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
5. zero-READY generations receive blocker attribution;
6. second-impulse re-arm improves coverage without dropping canonical TP1 rate
   below the promotion floor;
7. adaptive target model has no canonical target mutation during research;
8. lifecycle/profit-lock evidence is forward-frozen before entry;
9. no historical fixture is counted as forward promotion evidence;
10. paper executor remains unchanged until a separate executor promotion review;
11. current 168h v3.3.35 acceptance evidence is preserved while V4 remains
    shadow-only;
12. after canonical V4 integration, a new acceptance clock is started because
    core execution semantics have changed.

## Rollback

Until final promotion, rollback is simply checkout of the validated v3.3.35
source-of-truth commit.  V4 files are additive and have no execution effect.
