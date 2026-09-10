# Spot V4 Research Signal Feed V2

## Purpose

`BOTTRADE-SPOT` is the signal owner. It alone may parse internal durable P4F snapshots. `BOTTRADE-EXECUTE` must consume only this stable published contract and must never scan `paper/frozen/P4F-*.json`.

## Flow

```text
Discovery / Strategy / Entry Planner
  -> READY
  -> durable P4F frozen
  -> SPOT_V4_RESEARCH_SIGNAL_ADAPTER_V2
  -> SPOT_V4_RESEARCH_SIGNAL_FEED_V2
  -> Bottrade-execute read-only research intake
```

## Safety invariants

Every row is pre-outcome and SIMULATE-only:

```text
signal_plane=RESEARCH
signal_eligibility=RESEARCH
execution_mode_eligibility=[SIMULATE]
execution_effect=NONE
canonical_execution_eligible=false
```

The adapter must never publish outcome, highest TP hit, MFE, MAE, future candles, settlement, terminal reason, or other post-entry evidence.

## Stable consumer boundary

Consumers depend only on the V2 envelope, not BS filesystem internals. The feed contains explicit provenance:

- `source_contract_version`
- `adapter_version`
- `producer_git_sha`
- `generated_at`
- `latest_signal_at`
- `source_signal_id`
- `source_generation_id`

The producer writes the feed atomically. A consumer must reject incompatible model/schema and stale source telemetry must fail closed.

## Forward boundary

Initial migration cutover remains immutable:

```text
2026-09-09T05:52:09.803520Z
```

P4F rows before this timestamp are historical-only and excluded from this forward feed. Post-cutover rows are deduplicated by `source_signal_id`.

## Update-resilience rule

Future BS internal updates may change scanner, strategy implementation, READY internals, P4F storage helpers, or runtime code organization without requiring BE changes, provided the published V2 contract remains compatible.

Any incompatible contract change requires a new major feed version and a staged consumer compatibility change before publisher cutover. In-place incompatible mutation of V2 is forbidden.

CI must cover:

1. P4F -> V2 causal whitelist.
2. no post-entry field leakage.
3. immutable cutover behavior.
4. dedupe/idempotency.
5. stable model/schema/provenance fields.
6. canonical READY and order planes remain untouched.

## Non-effects

```text
CANONICAL_READY_MUTATION=NO
STRATEGY_MUTATION=NO
TELEGRAM_MUTATION=NO
BINANCE_ORDER_ACTIVATION=NO
LIVE=HARD_BLOCKED
FUTURES_CHANGE=NO
```
