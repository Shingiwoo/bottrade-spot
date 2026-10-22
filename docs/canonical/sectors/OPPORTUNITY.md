# Opportunity Contract

OWNER: `V4 tracker/admission/generation/rearm`

VERSION: **1.3.0**

INPUT: eligible discovery observations.

OUTPUT: `opportunity_id`, episode lineage, source-specific first-seen timestamps,
generation identity, lifecycle state, freshness/requalification state.

MAY NOT CHANGE: strategy family, profile, entry geometry, targets, exchange execution.

## Identity model

```text
DISCOVERY EPISODE
  -> opportunity_id
       -> generation_id(s)
            -> immutable plan(s)
```

An opportunity is a discovery/thesis episode. A generation is an entry attempt
inside that opportunity. Generation invalidation does not automatically mint a
new opportunity.

The registry must never use symbol alone as long-term identity.

### Current continuity

If a symbol remains in the current Unified Opportunity union, its exact
`opportunity_id` is preserved even when source class changes:

```text
PURE_BS_ONLY -> BOTH -> FRESH_ROTATION_ONLY
```

Source-class changes do not mint a new opportunity.

### Re-entry continuity

When a symbol leaves the current union and later reappears, identity is decided
by persisted episode lineage.

```text
re-entry gap <= 24h
AND no explicit Pure-BS native episode change
-> preserve opportunity_id
-> emit OPPORTUNITY_REAPPEARED

re-entry gap > 24h
-> mint new episode
-> increment episode_index
-> emit OPPORTUNITY_CREATED

Pure-BS native first_discovered_at changed
-> mint new episode immediately
-> increment episode_index
```

The 24h value is an **identity continuity boundary only**. It is not a trading
timeout, setup expiry, READY expiry, or market-thesis timeout.

Historical state before activation is not reconstructed from hindsight. On
first activation, currently active IDs are adopted into lineage exactly as they
exist.

## Source-specific timestamps

The registry preserves distinct clocks:

```text
opportunity_id_created_at
episode_anchor_at
pure_bs_first_seen_at
fresh_rotation_first_seen_at
last_seen_at
```

`first_seen_at` remains a backward-compatible alias for the episode anchor.
Consumers that need source freshness must use the source-specific timestamp and
must not infer Fresh Rotation freshness from the older Pure-BS timestamp.

For `source_class=BOTH`, both source timestamps are required when both sources
expose valid timestamps.

## Persisted lineage

The current registry state carries a bounded lineage ledger keyed by symbol.
Inactive records remain available for re-entry identity decisions.

Each lineage record contains at least:

```text
symbol
opportunity_id
episode_index
opportunity_id_created_at
episode_anchor_at
last_seen_at
pure_bs_first_seen_at
fresh_rotation_first_seen_at
last_source_class
active_last_cycle
```

This state is identity provenance only and has no READY or execution authority.

## Safety

```text
decision_authority = NONE
strategy_mutation  = false
ready_mutation     = false
paper_mutation     = false
telegram_mutation  = false
live_order_change  = false
```

A signal generation may terminal while the opportunity remains eligible for
later requalification under a fresh immutable generation identity.


## Source combination and ranking observability

`source_class=BOTH` means that two independent discovery sources currently
reference the same opportunity. It does **not** create an implicit score fusion.

```text
mode = SOURCE_PRESERVING_UNION_NO_SCORE_FUSION
unified_priority_score_authority = NONE
overlap_bonus = false
```

Pure BS and Fresh Rotation native ranks remain source-specific observational
fields. Rank deltas may be logged for diagnostics:

```text
rank_delta = old_rank - new_rank
positive   = source rank strengthened
negative   = source rank degraded
```

Rank-change telemetry has `decision_authority=NONE` and cannot promote,
reject, reprioritize, or create Canonical READY.

## Empty-cycle semantics

A valid empty union and upstream source failure are different states.

```text
both sources fresh + zero eligible
-> valid empty union

source stale / source refresh failure
-> FAIL_CLOSED
-> do not overwrite latest opportunity state with fabricated empty union
-> downstream skips that cycle
```


## Early Spot Expansion continuity

`SPOT_V4_EARLY_SPOT_EXPANSION_V1` is transported through the existing
`FRESH_ROTATION` source identity rather than creating a third source class.

```text
Fresh Rotation Top-10
        \
         -> source = FRESH_ROTATION -> opportunity_id
        /
Early Spot Expansion
```

Opportunity fields distinguish the two semantics:

```text
fresh_rotation_top10
early_spot_expansion
early_spot_expansion_state
futures_data_state
confirmation_path
```

An early-only candidate may therefore create or continue an opportunity while
`fresh_rotation_top10=false`. A transition between early-only and Top-10 does
not mint a new opportunity while the existing identity-continuity rules
otherwise remain satisfied.

## Chat C C2 candidate: mixed PURE_BS + FAST_STRENGTH continuity (source-only, 2026-10-11)

**Not production-active until a separate Chat B release.** In the PR #1069
source candidate, a FAST_STRENGTH episode refresh preserves the current
Unified Opportunity ID **only when** PURE_BS was an active source in the
preceding opportunity and remains active with its unchanged native
first-discovered anchor. A genuinely changed Pure anchor, source dropout,
FAST-only discovery or a Fresh Rotation-only co-source retains the existing
opportunity episode reset behavior. FAST episode ID and first-seen timestamp
must still advance, never inheriting stale FAST identity.

Phase-4 keeps its exact-generation Sonar request episode binding. A FAST
refresh does not itself promote an existing MEDIUM/SWING parent or READY.
Requests from a previous FAST episode and old READY plan lineage remain
invalid. Pure/Fresh snapshot timestamps from materially *after* the
evaluation time are rejected, not normalized using future candles.

Pending-source telemetry: `FAST_STRENGTH_EPISODE_REFRESHED` on the same
OID and `OPPORTUNITY_EPISODE_RESET` on genuine identity change; both
have no READY/PAPER/BE/live authority.


## Unified Attention Sonar observer subprocess budget (2026-10-22)

Unified BS invokes the existing Unified Attention Sonar as an **observer** of
pre-READY opportunity pulses. This observer has `decision_authority=NONE`
and `execution_effect=NONE`; it does not send orders or replace the
independent BE execution boundary.

A production-size, isolated no-live-write replay completed its entire Sonar
v1/v2 output cycle in 17.993 seconds. The previously fixed 15-second subprocess
timeout repeatedly killed otherwise processing observer jobs. The existing
sidecar now permits **up to 45 seconds** per bounded subprocess invocation
to finish full v1/v2 state and latest output. On subprocess timeout or failure,
the same `FAIL_OPEN` status is returned without promotion or any change to
READY, PAPER, Telegram, BE or live-order authority.

The period of the existing Unified BS timer and service timeout remain
unchanged. This is an observer performance repair, not a change to
opportunity identity, registration retention, scoring, source admission or
outcome semantics. Evidence and rollback:
`docs/operations/SPOT_V4_S8_SONAR_MEASURED_45S_TIMEOUT_20261022.md`.

## Capital Rotation rolling data observation (2026-10-22)

An isolated, read-only hourly observer measures 120-day closed 1H/D1 continuity for BTC/ETH, broader manifest lag, checkpoint catch-up proposals and storage headroom. It has NO historical writer, network, retention deletion, READY/PAPER/BE authority or override of sector breadth/source freshness. The guarded writer remains separate and subject to its own authorization. See docs/operations/SPOT_V4_CAPITAL_ROTATION_ROLLING_HEALTH_20261022.md.

## Capital Rotation exact-pair Spot delisting preflight (2026-10-22)

Before a source-authorized 1H/D1 history download, filter exact USDT spot pairs through current exchangeInfo status and Binance scheduled delist endpoint. Nontrading or scheduled exact symbols are excluded; unverifiable source fails closed before any writer action. Other quote pairs do not affect the selected USDT symbol. No historical deletion, trading decision, BE, PAPER or READY authority, or bypass of the protected writer denial. See docs/operations/SPOT_V4_CR_PRE_DOWNLOAD_DELIST_GUARD_20261022.md.
