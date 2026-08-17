# SPOT V4 Fair Admission Scheduler Shadow V1

## Status

```text
MODEL                  = SPOT_V4_FAIR_ADMISSION_SCHEDULER_SHADOW_V1
STATUS                 = ACTIVE SHADOW / RESEARCH
EXECUTION_EFFECT       = NONE
STRATEGY_CHANGE        = NO
COHORT_RESET           = NO
LIVE_ORDER_CHANGE      = NO
PRODUCTION_GATE_CHANGE = NO
MARKET_DATA_REQUESTS   = 0 additional
READY_CREATED          = 0
PAPER_STATE_MUTATED    = false
```

This research step addresses admission latency observed in the active V4 RC1 paper funnel. It does not change canonical READY, room, risk, RR, SMC, support, trigger, anti-chase, Telegram, paper settlement, or live-order safety.

## Why this exists

RC1 deliberately removed legacy WATCH/ARMED as a hard admission requirement for V4 evaluation. However the bounded `max_symbols` ranking still sorts legacy stage rank before movement priority:

```text
ARMED rank
  > WATCH rank
    > no legacy stage
then
movement priority
then
recency
```

With a hard budget of 60 symbols per cycle, a sufficiently large set of WATCH/ARMED symbols can therefore starve recently discovered symbols that have not yet acquired legacy WATCH. Under load this creates a de-facto dependency even though the formal universe contract says WATCH/ARMED is not required.

## Admission-latency evidence

`SPOT_V4_ADMISSION_LATENCY_FORENSIC_V1` audited 6,869 resolved discovery episodes after the V4 cohort cutover.

Primary descriptive results:

```text
MOVERS >= +4%
  episodes                     = 2000
  V4 evaluated before +4%      = 682
  V4 evaluated after +4%       = 447
  no V4 event                  = 871
  V4 READY before +4%          = 62
  no V4 READY                  = 1810
  event latency p50            = 212.93 min
  event latency p90            = 949.24 min

LARGE MOVERS >= +12%
  episodes                     = 491
  V4 evaluated before +4%      = 227
  V4 evaluated after +4%       = 173
  no V4 event                  = 91
  V4 READY before +4%          = 12
  no V4 READY                  = 412
  event latency p50            = 175.40 min

LARGE MOVERS >= +20%
  episodes                     = 229
  V4 evaluated before +4%      = 122
  V4 evaluated after +4%       = 94
  no V4 event                  = 13
  V4 READY before +4%          = 6
  no V4 READY                  = 186
  event latency p50            = 134.59 min
  time to +4% p25              = 75.11 min
  time to +4% p50              = 181.17 min
```

These are episode-level diagnostics, not independent trade opportunities. Overlapping tracker episodes can represent the same symbol move, so the counts must not be interpreted as independent performance samples. The admission-delay signal is nevertheless material and is also visible in specific controls such as ACE and EDEN.

## Controls

Observed missed-mover examples:

```text
ACE
  discovery -> +4%             about 240 min
  first V4 event               about 149 min after +4%
  no READY during the original opportunity

EDEN
  discovery -> +4%             about 216 min
  first V4 event               about 330 min after +4%
  no READY during the original opportunity
```

GPS is a useful positive lifecycle control because it eventually progressed through V4 stages to READY. ONG is a separate maturation control: it was evaluated before +4% but still spent substantial time in WATCH/BLOCKED states, proving admission latency is not the only false-negative mechanism.

## Shadow policy

The shadow uses exactly the same total symbol budget as active RC1:

```text
MAX_SYMBOLS = 60
CADENCE     = 5 minutes
```

It divides the same budget into:

```text
fairness slots
+
remaining current-priority slots
=
60 total
```

The fair-slot count is adaptive rather than a fixed percentage:

```text
fair_slots = ceil(active_pool_count * cadence / target_coverage_horizon)
```

bounded to the existing total budget.

The initial forward-shadow coverage target is 75 minutes because the admission forensic observed `75.1056` minutes as the +20% mover episode p25 time from discovery to +4%. This value is a scheduler research target only. It is not a trading threshold and cannot create READY.

For the observed pressure case:

```text
active unique symbols ≈ 474
budget                = 60
cadence               = 5 min
target coverage       = 75 min

required fairness slots = 32
remaining priority slots = 28
```

The fair lane selects:

1. symbols never selected by the fair shadow;
2. then least-recently selected symbols;
3. then older discoveries for deterministic tie breaking.

The priority lane preserves current RC1 ordering for all remaining slots.

## What the shadow writes

Default research-only paths:

```text
/mnt/spot/ext/replay/spot_v4_fair_admission_scheduler_shadow_v1_state.json
/mnt/spot/ext/replay/spot_v4_fair_admission_scheduler_shadow_v1.jsonl
```

No files under the active runtime `paper/` directory are modified.

Each cycle records:

```text
eligible_pool_count
current_selected_symbols
fair_selected_symbols
selection_overlap_count
fair_only_symbols
current_only_symbols
fairness_slots
priority_slots
projected_fair_full_coverage_minutes
```

## Forward acceptance questions

The shadow is useful only if it answers these questions on new data:

1. Does the fair lane materially reduce time-to-first-selection for recently discovered symbols?
2. Are later >=+4%, >=+12%, and >=+20% movers selected earlier than under the current priority simulation?
3. Does the current priority lane still retain enough repeated attention for already-near-READY candidates?
4. Is the 75-minute coverage target feasible under changing universe pressure without raising `max_symbols`?
5. Can a later paper successor use the fair selector without changing room/risk/SMC/trigger/anti-chase safety?

## Non-goals

The shadow does not:

- promote a discovery directly to WATCH/ARMED/READY;
- lower minimum room below 4%;
- relax structural stop or risk caps;
- relax SMC/direction/freshness/anti-chase;
- resurrect 1m/3m direct READY timing;
- widen stops;
- change TP1;
- change the active RC1 cohort;
- send Telegram messages;
- place paper or live orders;
- make additional Binance market-data requests.

## Promotion boundary

A successor scheduler may only be considered after forward evidence demonstrates improved mover coverage/lead time without reducing priority coverage of near-READY controls. Any actual paper-owner scheduler change would be a versioned strategy change with a new reviewed cohort; this V1 shadow itself is not that change.
