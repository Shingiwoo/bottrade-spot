# Spot V4 Resistance Ladder Clearance Forensic V1

## Status

Research-only forensic. No active runtime, paper execution, live order, room threshold, risk, SMC, anti-chase, or FAIR behavior is changed.

Model: `SPOT_V4_RESISTANCE_LADDER_CLEARANCE_FORENSIC_V1`

Source: validated `SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3_R2` exact cohort.

Active room minimum remains **4.0%**.

## Why this study exists

The preceding resistance-break/retest/rearm forensic established:

- room semantics was not the dominant primary failure;
- lowering the numeric room threshold to 3% or 2% did not recover the primary cohort;
- 12 of 18 accepted primary generations broke their frozen resistance;
- 10 of 18 also produced a valid retest or persistent hold;
- nevertheless **0** generations regained canonical room >=4% after that single-zone rearm attempt.

The repeated pattern was that after one resistance broke, another canonical resistance appeared immediately above price. RED and XAI showed especially clear sequential resistance behavior. Therefore this study asks whether the useful distinction is not simply `nearest resistance < 4%`, but the **structure and clearance behavior of the complete resistance ladder inside the +4% corridor**.

## Frozen cohorts

Primary:

- `TUTUSDT`
- `REDUSDT`
- `LAUSDT`
- `XAIUSDT`

Controls:

- `ACEUSDT`
- `EDENUSDT`
- `GPSUSDT`
- `ONGUSDT`
- `OPNUSDT`

The study consumes accepted generations already present in the exact R2 report. Primary observation identity remains inherited from R2; no historical max-move value is used as identity.

## Canonical and context timeframes

Canonical execution S/R remains:

- 5m
- 15m
- 1h
- 4h

Diagnostic context only:

- 6h
- 8h
- 12h
- 1d
- 1w

Every context timeframe has `gate_effect=NONE`. This study does **not** propose adding 6h/8h/12h/1d/1w to the production room gate.

## Point-in-time initial ladder

At each accepted generation timestamp, canonical S/R is rebuilt using only closed candles available at that timestamp.

The ladder includes actionable active resistance zones that intersect the price corridor:

`entry_reference < zone_top` and `zone_bottom <= entry_reference * 1.04`

Zones below the entry, support zones, broken zones, non-actionable-strength zones, and zones completely above +4% are excluded from the initial ladder.

The raw ladder retains every canonical zone so density and multi-TF confluence remain observable.

## Raw zones versus price clusters

Counting raw zones alone can overstate resistance density when several timeframes describe the same price area. Therefore the forensic reports two views:

1. **raw zones** — every qualifying canonical resistance zone;
2. **price clusters** — price-overlapping zones merged into one non-duplicative resistance area.

For each cluster the report retains:

- member zone IDs;
- member timeframes;
- bottom/top;
- raw zone count;
- whether the cluster is multi-timeframe;
- maximum and median strength;
- distance from entry;
- width as percentage of entry.

No cluster representation changes production S/R logic.

## Initial ladder features

For every accepted generation the report measures:

- `raw_zone_count_within_4pct`
- `cluster_count_within_4pct`
- `overlap_excess_zone_count`
- `multi_timeframe_cluster_count`
- `ltf_zone_count` for 5m/15m
- `htf_zone_count` for 1h/4h
- `role_reversal_zone_count`
- `max_strength`
- `median_strength`
- `total_zone_width_pct`
- `first_resistance_distance_pct`
- `first_resistance_strength`
- `first_resistance_timeframe`
- first resistance with diagnostic strength >=50

Strength 50 is a **descriptive research threshold only**. It is not a new production threshold.

## Fixed post-hoc outcome proxy

To compare primary and controls on one common scale, the study observes price from acceptance until the earliest of:

- +4% from the accepted entry reference;
- point-in-time structural invalidation;
- 24-hour default horizon.

Possible states:

- `TARGET4_FIRST`
- `INVALIDATION_FIRST`
- `BOTH_SAME_BAR`
- `HORIZON`
- `NO_DATA`

This fixed +4% outcome is **not canonical TP1**. The source R2 `ordered_tp1_replay` state is also retained separately.

Outcome labels are used only for post-hoc comparison. They are never used to select initial features, select a candidate, or create READY.

## Frozen-ladder clearance replay

Every initial resistance zone is frozen at acceptance. Its future break is detected with the existing S/R break semantics:

`closed candle > frozen zone top + existing ATR break buffer`

A price cluster is cleared only when **all member frozen zones** in that cluster have broken.

Reported clearance metrics include:

- initial raw zone count;
- initial cluster count;
- broken zone count;
- cleared cluster count;
- zone clearance ratio;
- cluster clearance ratio;
- whether all initial clusters cleared;
- first break timestamp;
- last break timestamp;
- clearance velocity in zones/hour over the observation interval.

This tests whether a high-momentum mover can clear a dense resistance corridor faster than a control even though both begin with room <4%.

## Emergent resistance

A key lesson from the prior forensic is that the next resistance can be created or become available after acceptance. A frozen initial snapshot alone would miss this staircase behavior.

Therefore V1 also rebuilds canonical S/R using data through the bounded outcome/horizon and extracts resistance zones satisfying:

- `available_at > accepted_at`;
- resistance direction;
- price intersects the original entry..entry+4% corridor.

Reported post-hoc metrics include:

- emergent zone count within +4%;
- emergent price-cluster count;
- emergent zones that were later broken;
- emergent role-reversal resistance count.

Emergent resistance is explicitly **post-hoc only** and cannot be used to claim no-lookahead candidate selection.

## Comparison views

The report produces:

1. primary cohort aggregate;
2. control cohort aggregate;
3. aggregate by fixed outcome state;
4. per-symbol aggregate;
5. full generation-level evidence.

Important comparison questions:

- Do `TARGET4_FIRST` generations have more LTF resistance but not more HTF resistance?
- Do winners show higher clearance ratios or clearance velocity than invalidation-first controls?
- Is resistance density mainly overlap/confluence rather than independent clusters?
- Are role-reversal zones disproportionately common in winners?
- Do winners create and clear more emergent resistance before +4%?
- Does 12h/1d context remain relatively open while the canonical ladder is dense?

## Interpretation guardrails

### Evidence that could justify a follow-up classifier experiment

A follow-up is justified only if primary/`TARGET4_FIRST` rows show a reproducible structural difference from controls/`INVALIDATION_FIRST`, such as:

- dense **LTF** stack with materially higher clearance velocity;
- fewer independent HTF clusters despite many raw zones;
- high overlap excess, indicating confluence duplication rather than many independent ceilings;
- repeated role-reversal resistance that is cleared quickly;
- 12h/1d context comparatively open while canonical micro resistance is cleared;
- materially different emergent-resistance formation/clearance behavior.

A classifier experiment would still be shadow/replay only and would require controls broader than this small forensic cohort before production consideration.

### Evidence that rejects the ladder hypothesis

Do not continue this direction if winners and controls have materially similar:

- initial zone/cluster density;
- LTF/HTF mix;
- strength distribution;
- clearance ratio;
- clearance velocity;
- emergent resistance behavior.

If there is no separation, keep the 4% room gate and move the investigation away from resistance geometry rather than tuning it indefinitely.

## Explicit non-goals

This forensic does not:

- lower room from 4%;
- bypass room;
- mutate canonical S/R;
- add 6h/8h/12h/1d/1w as READY gates;
- change support maturity;
- change trigger confirmation;
- change risk geometry or stop safety;
- change SMC;
- change anti-chase;
- create executable READY;
- reset FAIR;
- alter paper or live execution.

## Validation requirements

The VPS validation should require:

- exact branch SHA;
- clean worktree;
- pinned R2 SHA256;
- research-only three-file diff;
- `py_compile` PASS;
- targeted R2 + room sensitivity + room semantics + resistance-break + ladder tests PASS;
- documentation sync PASS;
- full regression PASS with DeprecationWarning treated as error;
- forensic report fetch-error count 0;
- row-error count 0;
- all primary and control symbols present;
- report contract confirms 4% unchanged and execution effect NONE.

Only after those checks should the cohort differences be interpreted.
