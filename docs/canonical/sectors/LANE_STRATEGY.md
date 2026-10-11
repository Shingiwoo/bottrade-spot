# Lane + Strategy Contract

VERSION: **1.2.0**

PRE-CUTOVER LEGACY OWNER: `current V4 RC1 paper strategy/routing path`
UNIFIED BS LANE OWNER: `SPOT_V4_CANONICAL_BS_PLAN_READY_V1` adopting exact Phase-6 generation Lane evidence
UNIFIED BS STRATEGY VALUE: **UNPROMOTED / explicit null**

INPUT: opportunity + market context + causal structural evidence.

OUTPUT:
- canonical Lane: one of `FAST|MEDIUM|SWING` for the exact generation;
- Strategy: explicit `null` until a separate Strategy promotion.

MAY NOT: invent profile identity, choose exchange sizing, or let Telegram override the decision.

## Canonical Lane promotion — 2026-09-24

Lane is promoted independently from Strategy/Profile.

The source is the exact-generation Phase-6 evidence chain:

```text
opportunity_id + generation_id + market_context_id
→ closed-candle Strategy Matrix recompute
→ frozen Arbitrator-V2 owner policy
→ lane = FAST | MEDIUM | SWING
→ Final Qualification
→ Phase 7 Target/Exit
→ Canonical READY
```

The existing Arbitrator V2 ownership policy remains unchanged. Compatible
overlaps may resolve through the frozen static priority; this release does not
invent a new lane-ranking rule.

Canonical qualification now fails closed when current exact Lane evidence is
missing, stale, from the future, unverified, or invalid:

```text
WAIT_LANE_EVIDENCE
```

Symbol-only Lane joins remain forbidden.

Strategy and Profile remain research annotations:

```text
canonical lane     = FAST | MEDIUM | SWING
canonical strategy = null
canonical profile  = null
```

Already-emitted Canonical READY plans remain immutable and are never rewritten
by this promotion.


## A1 Analytical Horizon semantics — 2026-09-25

This section freezes **semantic meaning only**. It does not change the current
Lane owner, lane-selection algorithm, Final Qualification, Target/Exit,
Canonical READY, PAPER, BE, or exchange execution.

Lane represents the **capture horizon / expected price-path tempo** of an
opportunity. Lane is not defined by the number of target milestones and is not
a fixed-profit bucket.

Research calibration bands are:

| Lane | Primary capture horizon | Research objective band |
|---|---:|---:|
| FAST | 0–6 hours after qualified entry | approximately +20% to +50% |
| MEDIUM | approximately 1–2 days | approximately +80% to +150% |
| SWING | up to approximately 7 days | approximately +300% to +500% |

These percentages are **research objectives, not guarantees or hard
qualification thresholds**. A valid FAST opportunity may realize less than
+20% or more than +50%; a valid SWING opportunity may fail long before +300%.
The future realized move may never be used to retroactively select the lane.

The intended future analytical relation is:

```text
causal structural horizon
+ expected velocity
+ setup/strategy character
+ movement profile
+ causal expected-move estimate
-> lane
```

Strategy and Profile remain unpromoted today, so this A1 contract does not
authorize them to change canonical Lane.

Timeframe roles also remain distinct from Lane identity. A 15M or 5M trigger
does not automatically make an opportunity FAST; lower timeframes may refine
execution for a MEDIUM or SWING thesis whose structural authority is higher.

The existing default milestone capacities:

```text
FAST   -> TP1..TP3
MEDIUM -> TP1..TP5
SWING  -> TP1..TP10
```

remain current compatibility behavior. They are **milestone capacity**, not the
definition of FAST/MEDIUM/SWING and not evidence that the full move objective
ends at the last default milestone.

Authority impact:

```text
LANE_DECISION_CHANGE   = NO
STRATEGY_CHANGE        = NO
PROFILE_CHANGE         = NO
ENTRY_CHANGE           = NO
TARGET_EXIT_CHANGE     = NO
READY_CHANGE           = NO
PAPER_CHANGE           = NO
BE_CHANGE              = NO
LIVE_ORDER_CHANGE      = NO
```


## Lane Capture Objectives V2 target semantic freeze — 2026-09-29

For all **new repair/design/calibration work after this date**, use:

```text
FAST   = about 2–12h | primary capture objective about +4% to +10%
MEDIUM = about 1–2d  | primary capture objective about +20% to +40%
SWING  = up to ~7d   | primary capture objective about +50% to +100%+
```

Detailed mandatory reference:

`docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md`

This V2 contract supersedes the older A1 percentage objective bands **for future design only**. Historical A1 datasets and conclusions remain frozen under their original semantics and must not be rewritten or retroactively relabelled.

BTC-regime dependence is asymmetric:

```text
FAST   -> BTC context/strictness modifier; bearish allowed only for strong relative leaders/recovery
MEDIUM -> bullish strongly preferred; bearish exceptional only
SWING  -> bullish normally required; bearish continuation default disabled
```

Market Mover 1H/4H/24H evidence may be used by a future explicit repair as bounded FAST candidate-priority/context, but this documentation change does not promote current mover telemetry into READY/PAPER authority.

Past price appreciation is not itself CHASE. For FAST, a coin that already moved on 4H may remain valid when current location, 1H setup, 15M structure, 5M execution, flow/RS, anti-chase state, and causal remaining room still support a 4–10% capture.

Authority remains unchanged:

```text
RUNTIME_SOURCE_CHANGE = NO
LANE_DECISION_CHANGE  = NO
TARGET_EXIT_CHANGE    = NO
READY_CHANGE          = NO
PAPER_CHANGE          = NO
BE_CHANGE             = NO
LIVE_ORDER_CHANGE     = NO
```


## FAST Strength-First production-PAPER admission — 2026-09-28

Canonical Lane selection remains owned by Unified BS. This change does not
relabel a READY generation.

For new Signal Dev PAPER admissions, FAST now has an additional execution
meaning: it is the current-leader / quick-scalping lane. A technically valid
FAST READY plan is not by itself sufficient to create a new PAPER signal.
Current strength discovery must also be present through either:

~~~text
normal FAST:
  Sonar actionable
  + FRESH decision lane
  + Micro Sonar EARLY_ARMED
  + immediate flow PASS
  + RS STRONG

major-mover FAST:
  Sonar actionable
  + eligible Major-Mover precursor provenance
  + immediate flow PASS
  + RS STRONG
~~~

This gate works while BTC is rising, sideways, or correcting; BTC-downside
resilience is useful evidence but is not a mandatory regime.

Major movers are not blocked because their 24H return is already large.
Location still controls execution: valid fresh/retest/reacceleration/second-leg
locations may pass; VERTICAL/CHASE and failed reclaim may not.

~~~text
CANONICAL_LANE_OWNER_CHANGE = NO
READY_PLAN_MUTATION          = NO
FAST_PAPER_ADMISSION_CHANGE  = YES
MEDIUM_CHANGE                = NO
SWING_CHANGE                 = NO
BE_CHANGE                    = NO
LIVE_ORDER_CHANGE            = NO
~~~


## FAST current-strength ingress isolation — 2026-09-28

`FAST_STRENGTH` is an additive discovery/rearm provenance source for the FAST
lane. It does not relabel an existing MEDIUM/SWING generation and it cannot
become a MEDIUM/SWING owner during Phase-6 qualification.

The bounded Sonar Fast Qualification scheduler remains six symbols per cycle
with four hot slots and two fairness slots. Active FAST-strength episodes are
used as priority evidence so current leaders are not starved behind unrelated
legacy candidates; the bound and fairness slots remain intact.

FAST resistance execution authority is classified locally as:

~~~text
NO_ACTIVE_RESISTANCE
SOFT_BLOCK_FRESH_ZONE
BREAKOUT_ACCEPTED
HARD_BLOCK_MATURE_RESISTANCE
~~~

`BREAKOUT_ACCEPTED` is not an anti-chase bypass. It requires accepted
structure + execution + RS + immediate flow and is unavailable after failed
reclaim or CHASE.

~~~text
FAST_DISCOVERY_REARM_CHANGE = YES
FAST_QUAL_PRIORITY_CHANGE   = YES
MEDIUM_CHANGE               = NO
SWING_CHANGE                = NO
BE_CHANGE                   = NO
LIVE_ORDER_CHANGE           = NO
~~~


### FAST Strength ingress confirmation paths — 2026-09-28

Allowed ingress paths are:

~~~text
MAJOR_MOVER_PRECURSOR
MARKET_MOVER_CONFIRMED
MICRO_SONAR_CONFIRMED
~~~

`MARKET_MOVER_CONFIRMED` requires Top-10 current mover status plus Micro,
Sonar, or 5M persistence confirmation. `MICRO_SONAR_CONFIRMED` requires
Micro EARLY_ARMED and Sonar current-strength simultaneously. No single broad
observer flag is sufficient.

## Chat C mixed-source lane ingress (source-only, 2026-10-11)

In PR #1069's research Evidence producer, a FAST_STRENGTH-only
opportunity remains restricted to reviewable FAST Strategy Matrix cells.
When the same exact opportunity has trusted independent PURE_BS or
FRESH_ROTATION co-source, the unchanged 14-cell Strategy Matrix is
evaluated without the FAST-only exclusion. Frozen arbitration priority,
incompatible-family WAIT and MEDIUM/SWING causal HTF gates still select
**at most one** exact-generation Lane. Research Strategy/Profile values
are not canonically promoted. Negative MEDIUM/SWING matrix reasons
are frozen as `lane_conversion_diagnostics` for post-cutover audit,
not for changing the canonical owner.
