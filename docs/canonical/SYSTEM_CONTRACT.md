> **2026-10-31 Runner V2 active core supersession:** the 60/20/20 allocation remains unchanged, but the prior rule “Runner exits only on the original structural invalidation” is superseded for active M22 management. After TP2, the entry-era invalidation is retired for Runner; TP2 becomes the initial protection floor; only fresh causal structure available after activation may ratchet LONG protection upward. FAST=5m structure/4h max hold; MEDIUM=1h/same-WIB-day no overnight; SWING=4h structure + 1D guard/30d max hold. Max-hold or Runner structural/guard invalidation closes only the residual 20%. M21 historical plan hashes are never rewritten; legacy V1 plans receive a forward-only M22 management overlay. Exact core runtime release `7c84e05c132cfeb35cf2680918d16299f86ae20c`. Web/Telegram presentation parity is separately OPEN and must not be confused with core authority.

> **2026-10-30 P5-B active contract supersession:** for new plans, Target/Exit now uses structural TP selection from P5-A plus `STANDARD_60_20_20_REFERENCE_V1`: TP1 realizes 60% of original fill, TP2 20%, and 20% remains runner. Runner activates after TP2 and exits only on existing structural invalidation; auto trailing/BE are disabled and stop widening remains forbidden. Historical immutable `FULL_TP1_V1` plans retain their original semantics. Older 4%/2R/default-ladder/FULL_TP1 text below is historical and is superseded for new plans by P5-A/P5-B.

# BOTTRADE-SPOT System Contract

Status: **CANONICAL_ACTIVE**
Version: **2.5.12**

## Final architectural boundary — frozen 2026-10-09

The permitted **complete end-to-end system structure** is frozen in
[FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md](FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md).
This document continues to govern detailed sector semantics; the freeze prevents
creation of new logical components, independent decision paths/READY owners,
permanent parallel research collectors or redundant schedulers. Future changes
must **complete, repair, integrate, consolidate or optimize existing components**.
No Trading/READY/PAPER/BE authority or current Binance execution behavior
changes merely from the freeze. Strategy/Profile remain UNPROMOTED until
their normal explicit promotion gates pass.


## Primary system objective

The current first program objective is defined by
`docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md`.

BS is intended to convert market evidence into an increasingly measurable
decision loop:

```text
early useful opportunity
→ market/window decision
→ coin selection
→ ENTRY NOW / WAIT / SKIP
→ expected remaining move
→ realistic capture
→ complete immutable trade plan
→ outcome/capture measurement
→ promote / repair / declared-gate collection / retire
```

Signal count is not the primary success criterion. Research is valuable only
when it improves a defined BS/business decision while preserving the authority
and causal boundaries below.

## Boundary

```text
DISCOVERY
→ OPPORTUNITY
→ MARKET CONTEXT
→ LANE
→ STRATEGY FAMILY
→ PROFILE
→ CAUSAL STRUCTURE
→ ENTRY PLAN
→ FINAL QUALIFICATION
→ TARGET / EXIT PROFILE
→ CANONICAL READY
→ IMMUTABLE BS PLAN
→ BOTTRADE-EXECUTE
```

BS decides **what may be traded and the complete immutable trade plan**.
BE decides **how an already-approved BS plan is executed at the exchange**.

### Unified discovery ownership

Discovery is one BS-owned stage. Its internal candidate sources are currently:

- **Pure BS native discovery**;
- **Fresh Rotation Top-10 / pre-expansion discovery**.

These are internal discovery modules, not separate trading systems. They may run
different algorithms/cadences, but they feed the same
`SPOT_V4_UNIFIED_OPPORTUNITY_V1` registry and have no independent READY,
Paper, Telegram, BE, or live-order authority.

Operationally, Fresh Rotation refresh is invoked by the Unified BS scheduler.
Its scanner source is owned inside the `bottrade-spot` repository/runtime;
there is no runtime dependency on a separate Market Intelligence worktree.
The former standalone Fresh Rotation Top-10 timer is retired after cutover.

### Unified Opportunity episode identity boundary

Unified Opportunity owns discovery-episode identity, not trading decisions.

```text
opportunity = discovery/thesis episode
generation  = entry attempt inside opportunity
plan        = immutable executable snapshot of a generation
```

Current source-class transitions preserve identity. A symbol that leaves the
current union and reappears within the 24h identity-continuity window preserves
its exact `opportunity_id` unless Pure BS exposes a changed native
`first_discovered_at`. A re-entry after more than 24h mints a new episode and
increments `episode_index`.

This 24h value is not a setup timeout and does not alter the no-global-timeout
policy of downstream setup/requalification lifecycle.

For multi-source `BOTH` opportunities, the registry preserves both
`pure_bs_first_seen_at` and `fresh_rotation_first_seen_at`. Downstream
consumers must use the timestamp corresponding to the evidence they are
evaluating.

### Fresh Rotation room / TP1 semantic boundary

Fresh Rotation may observe and rank distance to the prior 30D high or other
resistance context, but this distance is **not** a TP1 gate and is never a hard
discovery rejection by itself.

Canonical semantics are:

```text
room_to_30d_high         = discovery observation / ranking context
room_distance_hard_gate  = false
S/R hard gate            = INSIDE_ACTIVE_RESISTANCE_ONLY
TP1 minimum              = target/exit policy, currently max(4%, 2R)
```

The numeric TP1 floor must not be reused as a minimum distance-to-resistance
threshold. A candidate near a prior high may remain valid discovery evidence
for breakout, reclaim, pullback, or continuation analysis.

Low discovery coverage is surfaced explicitly. Fresh Rotation must not relax
thresholds merely to force the visible Top-N to be full.

### Multi-window market mover boundary

Unified Discovery may observe 1h / 4h / 24h Binance Spot mover rankings without
using those rankings as a trading gate.

```text
MARKET MOVER TELEMETRY
!=
DISCOVERY ADMISSION
!=
CANONICAL READY
```

The 1h/4h rolling windows are fetched in bounded public-data batches and the 24h
window reuses the existing canonical ticker snapshot. If short-window telemetry
fails, only that telemetry is incomplete; canonical BS processing remains
unchanged.

The Web UI is a read-only consumer of the persisted mover namespace and cannot
create a Unified Opportunity, READY plan, Paper position, BE handoff, or order.

### Market-context required-vs-telemetry completeness

Unified BS market context must distinguish required decision evidence from
optional telemetry.

```text
required:
  BTC
  coin closed-bar context
  relative strength

telemetry-only while policy=NOT_APPLIED_TELEMETRY_ONLY_V1:
  USDT.D
```

A stale/unavailable telemetry-only USDT.D sample does not set
`context_complete=false`. BTC/coin/relative-strength incompleteness still
fails closed.

### Discovery observability and source-union semantics

Fresh Rotation records per-cycle reject evidence without changing any admission
threshold. Pure BS `active_hours` is explicitly a last-seen recency window,
not setup age.

Unified Opportunity combines Pure BS and Fresh Rotation using source-preserving
union semantics:

```text
BOTH = provenance agreement
score fusion = none
overlap bonus = none
rank telemetry = observational only
```

A valid empty opportunity set requires both discovery sources to be fresh with
zero eligible candidates. Source failure/staleness is `FAIL_CLOSED`; it must
not overwrite the previous latest opportunity state with a fabricated empty
set, and downstream processing skips that cycle.

### Market-mover observational boundary

Unified Discovery may preserve Binance Spot 24h gainer/loser rank telemetry
through Fresh Rotation and Unified Opportunity.

```text
MARKET MOVER
!=
BUY / READY authority
```

`SPOT_V4_MARKET_MOVER_ROTATION_V1` observes the liquid crypto-only USDT
universe before Fresh Rotation anti-chase admission. This allows BS to know that
a symbol has suddenly entered or left the gainer/loser ranks even when the
symbol is not admissible as a Fresh Rotation candidate.

The mover board has no score-fusion or overlap bonus and may not change
admission, Strategy, Entry, Qualification, READY, Paper, Telegram, BE, or live
orders. Rank velocity remains causal observational telemetry until a separate
promotion explicitly changes that authority.

### Market Mover V2 forward-evidence boundary

`SPOT_V4_MARKET_MOVER_FORWARD_EVIDENCE_V1` is a forward-only research
observer invoked by the existing Unified BS cycle. It does not add a timer,
scanner, or trading authority.

The observer freezes Market Mover V2 evidence before outcome inspection:

```text
Unified Opportunity Fresh Rotation provenance
  -> causal mover observation
  -> frozen category tags
  -> future Canonical READY exact opportunity/generation
  -> exact Signal Dev signal_id outcome
  -> category-vs-baseline evidence
```

The first activation is a no-backfill watermark. Existing Canonical READY
signals are baseline exclusions. A later READY generation may join only to the
latest frozen observation for the same exact `opportunity_id` whose
`observed_at <= ready_at`. The final lifecycle join additionally requires the
exact `signal_id + opportunity_id + generation_id`. Symbol-only joining is
forbidden.

Pre-registered non-exclusive tags are:

```text
EARLY_RANK_ACCELERATION
MATURE_GAINER
LOSER_RECOVERY
WINDOW_ALIGNED_UP
WINDOW_ALIGNED_DOWN
WINDOW_MIXED
WINDOW_PARTIAL
NO_PRIMARY_MOVER_TAG
```

Outcome classification is observational:

```text
highest_tp_hit >= 1 -> TP1_FIRST
invalid_at present and no TP1 -> SL_FIRST
otherwise -> WAIT
```

Each category is compared with `ALL_CAUSAL_MOVER_READY` and may report TP1
rate uplift, SL-rate delta, median MFE/MAE, and median time-to-TP1.

First evidence review requires at least 30 decisive outcomes per category.
Review eligibility does not perform promotion.

```text
decision_authority       = NONE
execution_effect         = NONE
changes_admission        = false
changes_score            = false
ranking_hint_applied     = false
automatic_promotion      = false
ready_mutation           = false
paper_mutation           = false
telegram_mutation        = false
be_mutation              = false
live_order_change        = false
```

### Canonical Lane ownership and default target ladder

For newly qualified Unified BS generations, Lane is canonical and required:

```text
FAST   -> max TP3
MEDIUM -> max TP5
SWING  -> max TP10
```

Lane is adopted only from exact-generation causal evidence. Missing or invalid
Lane evidence fails closed at Final Qualification as `WAIT_LANE_EVIDENCE`.

The legacy/null FAST fallback remains a defensive Target/Exit compatibility
guard for non-canonical or historical inputs; it is not the intended path for
new Canonical READY generations after Lane promotion.

TP1 remains `max(4%, 2R)`. For later default milestones:

```text
TPn = max(previous * 1.04, entry + (n+1)R)
```

Strategy/Profile null values do not block this default ladder. Exit allocation
remains 100% TP1, with runner/trailing disabled. Existing Canonical READY plans
remain immutable and are never rewritten by a later target-policy release.



### A1 analytical-horizon contract — semantic freeze

A1 establishes the semantic boundary required for the next analytical research
without changing current trading authority.

```text
LANE
= capture horizon / expected price-path tempo

EXPECTED MOVE
= causal estimate of move capacity inside that horizon

TARGET
= structural milestones along the possible move

EXIT
= thesis/capture completion policy
```

Research calibration objectives are:

```text
FAST   : 0–6h, approximately +20% to +50%
MEDIUM : ~1–2d, approximately +80% to +150%
SWING  : <=7d, approximately +300% to +500%
```

The percentage bands are research objectives only: no guarantee, no fixed TP,
no hard acceptance gate, and no retroactive lane label from realized future
returns.

The canonical +4%/2R TP1 rule remains a minimum first edge, not the complete
trade objective.

Existing milestone capacity (FAST TP3 / MEDIUM TP5 / SWING TP10) and
`FULL_TP1_V1` remain current runtime behavior until a separately validated and
explicitly promoted Target/Exit contract supersedes them.

A1 changes documentation semantics only:

```text
runtime source mutation = false
scheduler change        = false
service restart         = false
READY mutation          = false
PAPER mutation          = false
BE mutation             = false
live-order change       = false
```

A2 may now build causal multi-horizon outcomes against this frozen meaning; A3
may build Expected Move research; A4 may integrate Strategy/Profile only as
research until their own promotion gates pass.


### Lane Capture Objectives V2 — target semantics for subsequent repairs

The mandatory forward-design reference is:

`docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md`

For new work after 2026-09-29, intended capture semantics are:

```text
FAST   : ~2–12h, ~+4% to +10%
MEDIUM : ~1–2d,  ~+20% to +40%
SWING  : <=~7d,  ~+50% to +100%+
```

This supersedes the older A1 percentage objective bands for **future design and calibration only**. Historical A1 evidence remains frozen and must not be relabelled.

Longer lanes have stronger BTC-regime dependence: FAST may operate on strong relative leaders across regimes; MEDIUM strongly prefers bullish BTC; standard SWING LONG normally requires bullish BTC and is default-disabled in bearish/risk-off conditions except for separately confirmed reversal-transition candidates.

A prior 1H/4H gain is not automatically CHASE and not automatically an entry. Future FAST repairs must evaluate causal remaining move from the proposed entry using current structure/location, RS/flow, anti-chase, and execution evidence.

Market Mover data remains non-authoritative until a separate explicit promotion. This semantic freeze itself changes no runtime decision or execution authority.



### Signal Dev paper consumer

Signal Dev is the PAPER representation of a post-activation immutable Canonical
BS READY plan. It has no independent decision authority and may not recompute
entry, invalidation, target, exit, strategy, lane, or profile.

The consumer is non-retroactive and Telegram delivery requires an explicit
Signal Dev forum topic/thread. Generic chat/General fallback is forbidden.

#### FAST Strength-First PAPER admission — 2026-09-28

For lane=FAST only, Signal Dev may suppress creation of a new PAPER signal
unless the current strength-discovery chain also authorizes the entry. This is
an admission filter over an immutable READY plan, not a recomputation of READY
geometry and not a change to Lane ownership.

Production-PAPER enforcement requires:

~~~text
fresh SPOT_V4_SONAR_ENTRY_DECISION_V1 snapshot
AND action in {DIRECT_ENTRY, BREAKOUT_CONFIRMATION}
AND actionable_entry_shadow = true
AND immediate flow pass = true
AND RS verdict = STRONG
AND (
      FRESH decision + MICRO EARLY_ARMED
      OR eligible Major-Mover precursor provenance
    )
AND exact READY generation bound to the current Sonar decision episode
AND one-symbol-one-position guard still passes
~~~

WAIT_RETEST, WAIT_PULLBACK, WAIT_RECLAIM, CHASE, INVALID, missing decision
data, or stale decision evaluation do not create a new FAST PAPER signal. They
remain observable. Stable decision episodes may remain older than the freshness
window while evaluated_at is freshly revalidated; the episode id is identity,
not a freshness clock.

MEDIUM and SWING are not subject to this gate. Canonical READY is not deleted
or rewritten. BE and LIVE-order authority remain unchanged. Major-Mover
classification is provenance, never an override: a detected mover that is
VERTICAL/CHASE or failed-reclaim remains non-entryable.

#### FAST Sonar-derived READY exact-lineage admission — PR #942 S5

A FAST Canonical READY created from
`SONAR_ACTIONABLE_CANONICAL_BRIDGE` carries immutable admission lineage:

~~~text
opportunity_id
generation_id
sonar_request_id
sonar_decision_id
fast_strength_episode_id
sonar_action
~~~

This lineage is provenance only while the plan is assembled:

~~~text
decision_authority = NONE
used_for_ready_decision = false
~~~

At Signal Dev PAPER admission, the current Sonar/strength state must still
validate the frozen READY lineage. Symbol equality alone is insufficient.

~~~text
same current FAST episode + same decision id
-> EXACT_DECISION

same current FAST episode + newer current actionable decision
-> SAME_EPISODE_SUPERSEDING_DECISION

current Sonar WAIT / non-actionable
-> SONAR_CURRENTLY_NOT_ACTIONABLE
-> suppress PAPER

stale current decision
-> SONAR_DECISION_STALE
-> suppress PAPER

current FAST episode differs from frozen READY lineage
-> SONAR_EPISODE_MISMATCH
-> FAST_PLAN_REQUIRES_FRESH_GENERATION
-> suppress PAPER

Sonar-derived READY missing exact lineage
-> SONAR_LINEAGE_MISSING
-> suppress PAPER
~~~

A newer decision may supersede the frozen decision id only inside the **same
frozen FAST Strength episode** and only when all existing current admission
gates pass. A later strength episode can never rebind an older READY plan.

Legacy/non-Sonar FAST plans retain their pre-PR-#942 V2 admission semantics.
MEDIUM/SWING are unchanged. Signal Dev remains the only PAPER writer; this
contract grants no READY, Telegram, BE, or LIVE-order authority to Sonar.


### PAPER execution ownership — PRE_TP1_FAILURE_V1

Canonical BS READY remains immutable. BS still owns symbol eligibility, Lane,
entry, structural invalidation, target ladder, and the BS exit-profile contract.
The Signal Dev PAPER consumer may apply a PAPER execution-management policy
after fill without mutating any immutable BS plan field.

For new PAPER signals admitted after this release:

```text
policy = PRE_TP1_FAILURE_V1

30m after fill:
  if TP1 not hit
  and structural invalidation not hit
  and cumulative MFE < 0.30%
  -> close PAPER exposure

60m or later:
  if TP1 not hit
  and structural invalidation not hit
  and cumulative MFE < 1.00%
  -> close PAPER exposure
```

The policy is forward-only. Historical/existing signals without the policy
metadata are not retroactively closed.

Economic PAPER exposure and observation are separate:

```text
position_state = CLOSED_PRE_TP1_FAILURE
observation_state continues
```

Post-exit observation may later record TP1 or structural invalidation for
counterfactual audit, but it must not reopen the closed PAPER position.

Same-symbol Canonical READY while a position is active remains:

```text
TRIGGER_ONLY_NO_NEW_POSITION
additional_capital = 0
1 symbol = 1 active position
```

An x2/x3/x4 trigger is supporting evidence captured with the owner state. It is
not an independent reason to close the owner and it never creates an additional
position. After the owner is closed, only a subsequently admissible fresh BS
plan may acquire the symbol slot.

This release changes PAPER execution only:

```text
BS plan mutation  = false
live order change = false
additional position = forbidden
```

### PAPER execution ownership — PRE_TP1_FAILURE_V2

V2 supersedes V1 for PAPER position management. Immutable Canonical BS plans
remain unchanged.

The V1 no-follow-through checkpoints remain:

```text
30m: MFE < 0.30% -> close PAPER exposure
60m+: MFE < 1.00% -> close PAPER exposure
```

V2 adds a conservative stall-after-progress checkpoint:

```text
180m+ after fill
AND TP1 not hit
AND structural invalidation not hit
AND 1.00% <= cumulative MFE < 2.00%
AND current move <= +0.50%
AND giveback from cumulative MFE >= 0.75 percentage points
-> close PAPER exposure
```

This is not a fixed three-hour timeout. Positions with stronger MFE or retained
progress remain open.

V2 may migrate **currently economically OPEN pre-TP1 PAPER positions** from V1
or pre-policy metadata into V2 so stale capital slots already present at
activation can be revalidated. This migration changes PAPER management metadata
only; it does not mutate plan hash, targets, entry, invalidation, Lane,
Strategy, Profile, or Canonical READY.

The one-symbol-one-position invariant is also reconciled for historical PAPER
records. A still-open record that can be proven to have been admitted while an
earlier filled owner for the same symbol was economically active is closed as:

```text
CLOSED_DUPLICATE_OWNER_RECONCILIATION
```

Observation may continue after reconciliation. The historical record is not
deleted and the immutable BS plan is not rewritten.

Future same-symbol READY remains:

```text
TRIGGER_ONLY_NO_NEW_POSITION
additional_capital = 0
1 symbol = 1 active position
```

After reconciliation, any remaining duplicate economic OPEN symbol is a hard
runtime invariant failure.

```text
BS plan mutation  = false
live order change = false
additional position = forbidden
```

### Telegram public-surface ownership

Phase 9E.0 retires the legacy `Deteksi Awal` and `Pemantauan Awal`
Telegram topics and their sender routes. They remain historical research
evidence only and have no active public-delivery authority.

The only Spot V4 Signal Dev public route is the explicit canonical Signal Dev
topic consumed from post-activation Canonical READY. Topic cleanup/presentation
must not change BS decisions, Canonical READY, BE connectivity, or live-order
behavior.

## Dependency graph

```text
DISCOVERY
   ↓
OPPORTUNITY
   ├──────────────┐
   ↓              ↓
MARKET_CONTEXT  CAUSAL_STRUCTURE
   └──────┬───────┘
          ↓
         LANE
          ↓
       STRATEGY
          ↓
        PROFILE
          ↓
         ENTRY
          ↓
    QUALIFICATION
       ├────┴────┐
       ↓         ↓
     TARGET     EXIT
       └────┬────┘
            ↓
          READY
            ↓
        BS_PLAN
       ├────┴────┐
       ↓         ↓
   TELEGRAM    BE_HANDOFF
```

## Authority

One sector has one active decision authority. A module may implement more than one sector during migration, but two active modules may not make the same sector decision.

Research/shadow output is evidence, not authority.

## Promotion

A rule becomes canonical only after evidence, explicit promotion, contract update, replacement/supersession of the old rule, compatibility regression, reviewed exact SHA and—when runtime-affecting—runtime parity plus deployment receipt.

Software PASS is not evidence of trading profitability.


## Phase 10A blocker taxonomy / research continuation boundary

Blocked opportunities may remain visible for forward research without being
promoted to Canonical READY.

Blocker classes:

```text
HARD
  canonical_block       = true
  research_continuation = FIX_REQUIRED

RESEARCH
  canonical_block       = true
  research_continuation = CONTINUE

INFO
  canonical_block       = false
  research_continuation = NOT_APPLICABLE
```

The taxonomy is non-authoritative:

```text
decision_authority       = NONE
execution_effect         = NONE
canonical_gate_bypassed  = false
```

Canonical root-blocker selection uses actual gate propagation from P5 through
P8. P3/P4 may identify the origin of a P5 blocker, but a research-observer error
must not be treated as a canonical root blocker unless a canonical gate reason
references that evidence.

Propagation-only codes such as:

```text
PHASE5_NOT_ENTRYABLE
PHASE6_NOT_QUALIFIED
PHASE7_NOT_COMPLETE
```

must not replace an upstream root cause when one exists.

Unknown taxonomy codes fail closed as `HARD / FIX_REQUIRED`.

A current exact-generation Lane that has valid causal evidence but no
reviewable Strategy Matrix/Arbitrator owner is not an integrity defect:

```text
CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE
  blocker_class         = RESEARCH
  canonical_block       = true
  research_continuation = CONTINUE
```

The canonical Lane gate remains closed until a later exact-generation
requalification produces a reviewable owner. By contrast, genuinely
unverified/invalid Lane evidence remains `HARD / FIX_REQUIRED`.

Phase 10A runs after Canonical READY as a fail-open research sidecar. Failure of
the observer may reduce explainability but may not mutate, revoke, create, or
promote Canonical READY, Signal Dev, BE, or live orders.


## Phase 10B research continuation lane

Phase 10B persists non-authoritative research continuity across Unified BS
cycles using exact `opportunity_id`.

It may observe:

```text
RESEARCH_ACTIVE
HARD_BLOCKED
CANONICAL_READY
OBSERVATION_INACTIVE
```

and meaningful transitions:

```text
OPENED
BLOCKER_CHANGED
CONVERTED_CANONICAL_READY
BECAME_HARD_BLOCKED
LEFT_CURRENT_SET
REAPPEARED
```

The lane has no global timeout and no market fetch. An opportunity that leaves
the current taxonomy set may later reappear with the same exact identity.

Baseline rows already READY when the lane activates are not counted as
research-to-READY conversions.

The Phase 10B lane is a fail-open observer after Phase 10A:

```text
decision_authority       = NONE
execution_effect         = NONE
canonical_gate_bypassed  = false
market_fetch             = false
fixed_timeout            = false
symbol_only_join         = false
ready_mutation           = false
paper_mutation           = false
telegram_mutation        = false
be_mutation              = false
live_order_change        = false
```

No additional timer or competing scheduler is permitted for Phase 10B.


## Phase 10C research conversion evidence

Phase 10C runs after Phase 10B and turns longitudinal continuation history into
non-authoritative forward evidence.

It may measure:

```text
research cohort size by initial root blocker
blocker-change transitions
research -> CANONICAL_READY conversions
cycles/time before conversion
research -> HARD transitions
leave/reappear behavior
last blocker before CANONICAL_READY
```

Baseline rows already READY when Phase 10B activated remain observations only
and are excluded from research-to-READY conversion denominators.

Phase 10C is stateful only to preserve research measurement provenance. It may
record the exact Phase 10B cycle count when a conversion is first observed after
Phase 10C activation. It must not invent a conversion cycle for an event that
predates Phase 10C activation.

Phase 10C has no promotion authority:

```text
promotion_decision       = NOT_PERFORMED
automatic_promotion      = false
decision_authority       = NONE
execution_effect         = NONE
canonical_gate_bypassed  = false
market_fetch             = false
fixed_timeout            = false
symbol_only_join         = false
ready_mutation           = false
paper_mutation           = false
telegram_mutation        = false
be_mutation              = false
live_order_change        = false
```

No additional timer or competing scheduler is permitted. Phase 10C is invoked
from the existing Unified BS cycle only after Phase 10B succeeds. A Phase 10C
failure is fail-open with respect to the already-completed canonical pipeline.


## Market-context producer ownership — System Contract 2.3

USDT.D external context is produced inside the Unified Market Context stage.
The canonical pipeline no longer relies on the retired legacy Macro Context
timer for freshness.

```text
UNIFIED BS
  → UNIFIED MARKET CONTEXT
      ├ BTC
      ├ USDT.D refresh owner
      │   └ 5M / 15M / 1H / 4H / 1D local derivation
      ├ coin context
      └ relative strength
```

This ownership repair does not promote USDT.D into READY authority. Shadow
quality evidence is collected in PROD PAPER with automatic promotion forbidden.


#### FAST current-strength ingress and resistance authority — 2026-09-28

FAST Strength-First admission is preceded by an additive current-strength
ingress. The ingress may create or rearm a Unified Opportunity episode from
fresh Market Movers, Micro Sonar, Unified Attention Sonar, or Major-Mover
evidence, but it has no direct READY, PAPER, BE, Telegram, or LIVE authority.

~~~text
current-strength evidence
-> SPOT_V4_FAST_STRENGTH_INGRESS_V1
-> fresh/rearmed Unified Opportunity episode
-> existing generation/entry/qualification/target/READY chain
-> Sonar Entry Decision
-> FAST Strength-First PAPER gate
~~~

A FAST-strength source is lane-isolated: downstream qualification may consider
only reviewable FAST strategy cells. It cannot promote MEDIUM or SWING.

For FAST Sonar qualification, a just-created resistance pivot is not
automatically a hard blocker. A fresh zero-touch zone can be classified
`BREAKOUT_ACCEPTED` only when accepted 15M structure, 5M execution, RS STRONG,
immediate-flow PASS, non-chase state and no failed reclaim are already present.
Mature/retested resistance remains a hard `WAIT_RECLAIM` blocker. Global
support/resistance and anti-chase contracts are unchanged.


#### FAST bounded ingress confirmation — 2026-09-28

FAST current-strength observation is broader than FAST canonical ingress.
A single observer family must not mint/rearm a canonical opportunity episode.

~~~text
entry to FAST_STRENGTH ingress =
    active Major-Mover precursor
 OR Top-10 Market Mover + at least one current-strength confirmation
 OR Micro EARLY_ARMED + Sonar current-strength confirmation
~~~

Plain Sonar-only, plain Micro-only, and plain Top-Gainer-only states remain
observable and may continue through their research observers, but they do not
create `FAST_STRENGTH` opportunity episodes. This is a confirmation rule, not
a hard symbol quota. The downstream Sonar Fast six-symbol bound remains
unchanged.


## Weekly Macro M9A automation control-plane sidecar — System Contract 2.5.6

M9A adds a local, fail-open Macro Automation control-plane tick at the start of
the existing Unified BS five-minute cycle.

~~~text
Unified BS timer
→ M9A local automation tick
→ canonical BS pipeline
~~~

M9A is network-free. It may only schedule/control future macro work, maintain
automation run ledgers, bounded locks, retry/dead-letter state, and operational
health state. It does not call M1-M8 publishers and does not fetch market or
macro sources.

All M9 feature flags default disabled. When
SPOT_V4_MACRO_AUTOMATION_ENABLED=0, the tick is side-effect free and returns
DISABLED without creating automation state files.

M9A failures are fail-open to BS core. The following remain fixed:

~~~text
decision_authority = NONE
ready_effect       = NONE
execution_effect   = NONE

READY_MUTATION              = NO
PAPER_MUTATION              = NO
CANONICAL_TELEGRAM_MUTATION = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
~~~

No new timer, daemon, worker, collector, candidate engine, READY owner or alert
engine is introduced by M9A.


## Weekly Macro M9B source-evidence plane — System Contract 2.5.7

M9B adds a data-only Weekly Macro source packet between M9A scheduling and M9C
reasoning. It verifies source evidence and may return READY_FOR_REASONING,
PARTIAL_READY_FOR_REASONING, WAIT_SOURCE or FAIL_CLOSED.

M9B may not create a baseline, revision, READY plan, Paper action, Telegram
signal, BE instruction or LIVE order. BTC evidence reuses the existing
SOP_ANALYSIS_DATA_PACKET_V2 collector; no second Binance collector is created.

Reasoning-only fields remain REQUIRES_REASONING. Authority stays NONE.


## Weekly Macro M9C reasoning bridge — System Contract 2.5.8

M9C adds a restricted reasoning bridge between M9B source evidence and future
M9D publication.

The bridge may persist a reasoning request, import a provider result, validate
hash/cutoff/source provenance and create an M1-valid baseline candidate.

The candidate is never active in M9C:

~~~text
publish_status = NOT_PUBLISHED
publication_authority = NONE
auto_publish_enabled = false
~~~

Provider-network execution is not implemented in M9C. External ChatGPT/operator
transport uses the restricted bridge; an API-native provider requires a
separate approval/security implementation.

M9C may not modify BS decision, READY, Paper, canonical Telegram, BE or LIVE.


## Weekly Macro M9D activation verifier — System Contract 2.5.9

M9D is the sole M9 automation layer permitted to invoke the existing M1
publish_baseline() function.

The first publication is canary-gated by exact candidate authorization.
Broad auto-publish remains locked until a real canary has propagated through a
post-activation natural UMC cycle and passed M4/M5 authority verification.

M9D may restore the previous active pointer on hard verification failure while
retaining immutable baseline/audit artifacts.

Default SPOT_V4_MACRO_AUTO_PUBLISH remains false. M9D has no trading authority.


## Live UI glossary sectorization — 2026-10-05

Arti Istilah V2 may group and search existing canonical terminology by sector
owner. This is a presentation-only projection.

Glossary text cannot create or alter Discovery, Opportunity identity, Lane,
Strategy/Profile, Entry, Qualification, Target/Exit, READY, Telegram, BE or
LIVE execution state.


## Weekly Macro M9E automatic M2 — 2026-10-05

The M9 orchestrator may schedule and execute M2 T0 official-actual jobs only
when master automation and EVENT_AUTO are explicitly enabled. M9E writes Macro
Event State evidence only and has no BS/READY/BE execution authority.
Unsupported publishers remain fail-closed until a reviewed adapter exists.
