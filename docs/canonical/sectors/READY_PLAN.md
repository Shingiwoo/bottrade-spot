# READY + Immutable BS Plan Contract

OWNER SELECTION: `SPOT_V4_READY_AUTHORITY_CUTOVER_V1`

## Authority states

Before a valid cutover activation, or before its timestamp:

```text
READY OWNER = V4_RC1_PAPER_READY_OWNER
```

At/after a valid Phase-8D cutover timestamp:

```text
READY OWNER = SPOT_V4_CANONICAL_BS_PLAN_READY_V1
SCHEMA      = 2.0.0
```

Duplicate READY ownership is forbidden.

## Input

The Unified BS owner consumes the exact-generation Phase 1–7 evidence spine and
performs the final immutable-plan integrity check.

Unpromoted research sectors are not decision dependencies.

## Output

One immutable canonical BS trade plan carrying:

```text
signal_id
opportunity_id
generation_id
symbol
side
lane / strategy / profile keys
sector_authority
entry_plan
invalidation
targets
exit_profile
qualification
market_context
contract_versions
decision_at
plan_hash
canonical_ready = true
immutable = true
```

When lane/strategy/profile are not yet backed by promoted canonical sector
authority, their values remain explicit `null` and
`sector_authority.<sector>.authority=UNPROMOTED`.

Research annotations may not fill those canonical fields.

## Non-retroactive cutover

A Phase-8B candidate created before the READY cutover remains
`CANONICAL_PLAN_CANDIDATE`.

Only a complete plan first assembled at/after `cutover_at` may become
`CANONICAL_READY`.

Pre-cutover legacy READY artifacts remain historical and are not rewritten.

## Immutability

Once `CANONICAL_READY` is emitted:

- its exact plan hash is append-only in the READY registry;
- later WAIT/upstream changes cannot rewrite or delete the emitted READY plan;
- a later generation receives a different generation/plan identity;
- Telegram, Paper and BE may not rewrite BS decision fields.

## Consumer boundary

Phase 8D grants READY authority only.

At the initial Phase-8D cutover:

```text
Paper consumer    = NOT CONNECTED
Telegram consumer = NOT CONNECTED
BE consumer       = NOT CONNECTED
Live order change = NO
```

The new READY feed is isolated until separately reviewed consumer cutovers.

READY is a trade signal, not a screening/watch state.
