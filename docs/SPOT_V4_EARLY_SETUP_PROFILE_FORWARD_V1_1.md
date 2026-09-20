# Spot V4 — Early Setup/Profile Forward V1.1

Status: **FORWARD RESEARCH / STRICT CAUSAL PREFIX / CLEAN COHORT**

Date: 2026-09-20

## Purpose

V1.1 repairs the candidate-time causality contract before any V1 registration
was admitted.

The V1 implementation could build its 5m alternating swing chain from the
whole frame available at `observed_at` and then select an earlier break.
Although every retained pivot was individually confirmed, later confirmed
pivots could still change which same-side pivot survived the alternating
filter. That creates a backdated structure-selection risk.

V1.1 removes that ambiguity.

## Causal candidate search

Every possible 5m break candle is evaluated independently using only the frame
prefix ending at that candle:

```text
for each closed 5M candle after first detection:
    prefix = candles closed <= this candle
    causal alternating swing chain(prefix, 2/2)
    require latest retained HIGH = HH
    require latest retained LOW  = HL
    require break close > HH
    truncate 15M to candles closed <= same break
    causal alternating swing chain(15M prefix, 3/2)
    require latest 15M HIGH = HH
    require latest 15M LOW  = HL
```

No later candle may rewrite the structure used by an earlier candidate.

Frozen registrations expose:

```text
candidate_structure_cutoff_at
causal_prefix_bars_5m
causal_prefix_bars_15m
candidate_break_at
entry_at
entry_latency_seconds
```

## Operational entry freshness

The standardized research entry remains the next 5m open after the confirmed
break, but V1.1 refuses to backdate that fill when the observer missed it.

```text
MAX_ENTRY_OPEN_LATENCY_SECONDS = 90
```

If the next-open reference is older than the latency bound, the setup is not
registered as a candidate:

```text
WAIT / MISSED_ENTRY_OPEN_LATENCY
```

The observer waits for a later fresh causal setup instead of inventing an
unavailable fill.

## Runtime integration

V1 initially ran synchronously from the RC1.1/canary owner path. Runtime
inspection showed the paper owner already has occasional long cycles and lock
skips. A research observer must not add work to that critical path.

V1.1 therefore runs from the already-existing detached MTF lifecycle cadence:

```text
spot_v4_mtf_early_w3_telegram_cadence_v1.py
```

The cadence already runs bounded one-minute loops under its own flock.

No additional service or timer is created.

Default V1.1 research budget:

```text
cadence                   = 60 seconds
max symbols / cycle       = 3
5M kline limit            = 300
15M kline limit           = 180
REST timeout / request    = bounded
```

The observer is independently fail-open. Its failure cannot fail MTF lifecycle
delivery, canonical READY, or the paper owner.

## Clean cohort namespace

V1 produced zero registrations before this repair.

V1 state is retained only as deployment evidence:

```text
research/spot_v4_early_setup_profile_forward_v1/
registration_count = 0
```

V1.1 starts a new no-backfill namespace:

```text
research/spot_v4_early_setup_profile_forward_v1_1/
  state.json
  latest_summary.json
  registrations/
```

First natural invocation must produce:

```text
ACTIVATED_NO_BACKFILL
registration_count = 0
```

Only episodes whose `first_discovered_at > cutover_at` may enter the V1.1
cohort.

## Full-plan contract

The candidate remains research-only and recomputes its own plan:

```text
entry       = fresh next 5M open after break
invalid     = confirmed 5M HL - 0.10% research buffer
risk        = distance(entry, invalid)
TP1 distance= max(4%, 2R)
research risk cap diagnostic = 3%
```

A stale target from an earlier plan is never reused.

## Classification axes

At the candidate break timestamp V1.1 freezes existing research axes:

```text
Strategy Matrix matched cells / lane / family
Initial Detection Elliott stage / structure profile
EMA13 hold
5M/15M return
relative strength vs BTC
volume acceleration
point-in-time 5M/15M S/R
support maturity
resistance room
```

These are research annotations only.

## Authority boundary

```text
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PROFILE_AUTHORITY_MUTATION=NO
TARGET_AUTHORITY_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
NEW_SERVICE=NO
NEW_TIMER=NO
```

## Promotion boundary

The legal sequence remains:

```text
V1.1 forward feature freeze
→ independent outcome settlement
→ profile/strategy stratification
→ chronological holdout / natural forward evidence
→ promotion review
```

No historical threshold is promoted by this implementation.


## Research artifact readability — 2026-09-20

The first natural V1.1 activation exposed an operational audit defect:
`mkstemp()` created state/summary files with mode `0600`, so the root paper
runtime could write them but SentinelX/Frix could not read them.

V1.1 keeps the same trading/research semantics and now normalizes every atomic
JSON artifact to:

```text
0644
```

after `os.replace()`.

The files contain research metadata only; no credentials or secrets are
written. This change exists solely so deployment evidence, summaries and frozen
registrations remain inspectable through the project ops tooling.
