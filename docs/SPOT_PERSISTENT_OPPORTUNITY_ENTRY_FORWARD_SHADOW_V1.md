# Spot Persistent Opportunity Entry Forward Shadow V1

Status: **forward-only research shadow / no execution effect**

Model:

`SPOT_V4_PERSISTENT_OPPORTUNITY_ENTRY_FORWARD_SHADOW_V1`

## Purpose

This phase operationalizes the Entry Engine V2 hypothesis without mutating canonical READY.

The previous historical replay established two separate findings:

1. stale-origin geometry can hide valid later structure, so opportunity provenance and current requalification geometry must be separated;
2. on the historical rescue cohort, the strongest Strategy Matrix confluence was the simultaneous match of:
   - `FAST_MOMENTUM`
   - `MEDIUM_MOMENTUM`
   - `MEDIUM_BREAKOUT`

The historical separation is **not** treated as production proof. V1 therefore freezes the policy and tests it prospectively.

## Persistent lineage contract

A new Early Entry detection opens an opportunity lineage after the activation watermark.

After that:

- the lineage persists without a time-only expiry;
- a new detector generation is **not required** for requalification;
- every scheduled cycle rescans the symbol from current closed Binance candles;
- 15M owns primary structure;
- 5M owns execution precision;
- 1H remains context/confidence and cannot independently delay entry;
- future outcomes never feed back into selection.

This is the behavior required for a case like the historical VET episode: an early detection can remain dormant and later requalify when a new structure forms, without requiring a second discovery event.

## Forward-only activation

The first runtime invocation writes an immutable activation watermark and performs no historical backfill.

Only Early Entry registrations strictly newer than that watermark may seed a live forward opportunity.

The output root must report:

- `forward_only = true`
- `historical_backfill = false`
- exact `source_git_sha`
- `selection_uses_outcome = false`

## Dynamic market observation

Each active opportunity is rescanned with closed candles only.

Current observation features include:

- EMA13 5M state and consecutive hold;
- EMA13 15M consecutive hold;
- causal 5M higher-low proxy;
- 15M BOS / reclaim context;
- previous 1H / 4H high proximity;
- 1H and 4H coin return;
- 1H and 4H BTC-relative strength;
- 5M volume acceleration.

The existing Strategy Matrix rule table remains the owner of matrix-cell matching. Thresholds are not changed.

## High-confidence policy

A high-confidence Entry Engine V2 observation requires all three existing Strategy Matrix cells at the same causal observation:

`FAST_MOMENTUM + MEDIUM_MOMENTUM + MEDIUM_BREAKOUT`

Interpretation:

- zero strong cells -> `WATCH_NO_STRONG_MATRIX`
- one strong cell -> `WATCH_SINGLE_STRONG_CELL`
- two strong cells -> `ARMED_STRONG_CONFLUENCE`
- all three -> structural geometry / risk evaluation

This triple-confluence requirement is frozen before prospective outcomes are observed.

## Geometry ownership

`MEDIUM_MOMENTUM` V1.1 remains the structural-invalidation owner.

The forward shadow uses the existing causal geometry freezer with market data bounded to the current requalification timestamp.

The V1.1 pending-support entry reference is **not** reused as the V2 entry price. The V2 shadow entry is the current requalification observation price.

The following canonical pending-support blockers are recomputed under that current-price counterfactual:

- nearest-resistance room below minimum;
- risk exceeds mode maximum;
- TP1 floor exceeds mode cap.

Any other unknown geometry/evidence failure remains blocking.

## Risk remains hard

The existing production configuration remains the risk owner:

`MAIN_MODE_RISK_MAX_PCT[INITIAL_IMPULSE_15M]`

Current runtime value is expected to be 4%, but the runner reads the active configuration instead of hard-coding a production mutation.

For the shadow current-price entry:

`risk_pct = (entry_price - structural_invalid) / entry_price * 100`

If `risk_pct` exceeds the existing mode cap, the state is:

`HIGH_CONFIDENCE_RISK_BLOCKED`

No room or momentum confluence can override that risk gate.

## ROOM semantics in this shadow

Canonical room is **not changed** in production.

For this research shadow only:

`ROOM = SOFT_CONTEXT_ONLY`

This is not a threshold reduction from 4% to 3% or 2%.

The shadow records:

- room state;
- remaining room percent;
- frozen S/R provenance;

but does not allow the canonical binary nearest-resistance room veto to prevent a triple-confluence current-price counterfactual when structural risk remains within the existing cap.

The purpose is to test whether strong initial expansion can validly trade through nearby resistance before a conventional continuation-style room rearm becomes available.

## Candidate state

A forward candidate may be written only when all are true:

1. opportunity is active;
2. current 5M execution structure is valid;
3. all three strong Strategy Matrix cells match;
4. MEDIUM_MOMENTUM structural invalidation is available;
5. no unresolved geometry blocker remains;
6. current-price structural risk is within the existing mode cap.

Then the research-only state is:

`HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW`

It is **not** canonical READY.

## Outcome settlement

Candidate selection is frozen before outcome collection.

After registration, the runner reads only closed Binance 1M candles and evaluates the first event among:

- +4% from frozen shadow entry;
- frozen structural invalidation;
- 24-hour horizon.

Possible states:

- `TARGET4_FIRST`
- `STOP_FIRST`
- `AMBIGUOUS_TARGET_STOP_SAME_1M`
- `HORIZON_24H`
- `OPEN`

The +4% target is a research proxy and is **not canonical TP1**.

To avoid same-minute pre-entry leakage, outcome replay starts from the first full 1M candle after the recorded shadow entry timestamp.

## Promotion criteria

No production promotion is authorized by this document.

Prospective evaluation should track at minimum:

- number of independent opportunities;
- number of high-confidence candidates;
- `TARGET4_FIRST` / `STOP_FIRST` / ambiguous / horizon counts;
- direct structural-stop rate;
- median MFE / MAE;
- time from opportunity origin to candidate;
- move consumed at candidate;
- missed-opportunity recall among forward opportunities that later reach +4/+8/+20;
- distribution of room states at successful and failed candidates.

Historical 7/7 replay is hypothesis evidence only. Forward samples must be evaluated independently before any canonical READY change.

## Mutation contract

Always:

- `READY_MUTATION = NO`
- `STRATEGY_MUTATION = NO`
- `PAPER_MUTATION = NO`
- `TELEGRAM_MUTATION = NO`
- `LIVE_ORDER_CHANGE = NO`
- Futures are untouched.

The shadow may write only its own research state, geometry snapshots, candidate registrations, summaries, scheduler log, and deployment receipt.
