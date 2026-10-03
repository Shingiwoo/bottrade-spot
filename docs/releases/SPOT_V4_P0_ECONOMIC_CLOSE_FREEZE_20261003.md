# Spot V4 P0 Economic Close Freeze — 2026-10-03

Status: **P0 REPAIR / DEPLOY CANDIDATE**

## Incident

Signal Dev PAPER correctly kept observing the market after economic exit, but
`position_state()` gave later structural invalidation higher priority than an
earlier `FULL_TP1_V1` close. As a result, records that had economically closed
100% at TP1 could later be rewritten from `CLOSED_TP1` to `CLOSED_INVALID`.

Pre-deploy audit on the current 652-signal PAPER history found:

```text
persisted rows with overwritten economic state = 91
transition                                   = CLOSED_INVALID -> CLOSED_TP1
observation history                          = preserved
canonical plan mutation                      = no
```

Examples included ZKUSDT, ALICEUSDT, STXUSDT, QNTUSDT, INITUSDT and
BIGTIMEUSDT.

## Root cause

The prior derived-state ordering was effectively:

```text
invalid_at
before
FULL_TP1_V1 first_hit_at
```

regardless of event chronology. This conflicted with the existing
`FULL_TP1_V1` contract: allocation is 100% at TP1, runner/trailing are
disabled, and observation continues after economic exposure is closed.

## Repair

The PAPER consumer now derives one first causal economic-close event from:

```text
execution rejection
duplicate-owner reconciliation
PRE_TP1_FAILURE exit
structural invalidation
FULL_TP1_V1 TP1
generic CLOSED/WINDOW_COMPLETE
```

Timestamp is the primary ordering key. Priority is only a deterministic
same-timestamp tie-breaker. Structural invalidation precedes TP1 on an exact
tie, preserving the existing conservative same-bar invalid-first rule.

For a normal `FULL_TP1_V1` sequence:

```text
fill
TP1 at T1 -> CLOSED_TP1, position_closed_at=T1
later TP2/TP3/...
later invalidation at T2>T1
observation_state may become INVALID
position_state remains CLOSED_TP1
position_closed_at remains T1
```

If invalidation occurs before TP1, the position remains `CLOSED_INVALID`.

## Historical reconciliation

At the start of each natural Signal Dev cycle, producer rows that already have
a persisted `position_state` are checked against the first causal economic
close event. Only inconsistent derived fields are repaired:

- `position_state`
- `position_closed_at`
- reconciliation metadata

Immutable plan geometry, target hashes, fill data, TP/SL observation timestamps,
MFE/MAE, and canonical READY are untouched.

Legacy rows created before `position_state` existed are intentionally left
unchanged by this emergency migration.

## Tests

Focused tests cover:

- TP1 followed later by structural invalidation remains `CLOSED_TP1`;
- invalidation before TP1 remains `CLOSED_INVALID`;
- exact timestamp tie remains conservative `CLOSED_INVALID`;
- historical overwritten state is reconciled without changing observation
  state or canonical plan.

Targeted Signal Dev suite: **22/22 PASS** before deployment.

## External source check

Binance Spot Developer documentation was rechecked on 2026-10-03. Binance
continues to distinguish execution/order state from original order intent via
fields such as `executedQty`, `cummulativeQuoteQty`, order `status`, and
`updateTime`. This repair remains PAPER-only and does not change Binance order
handling or BE.

Reference:
https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-api/account

## Safety boundary

```text
CANONICAL READY MUTATION = NO
PLAN/TARGET MUTATION     = NO
ENTRY/FILL MUTATION      = NO
OBSERVATION HISTORY      = PRESERVED
PAPER POSITION STATE     = FIXED
BE MUTATION              = NO
LIVE ORDER CHANGE        = NO
SERVICE RESTART REQUIRED = NO
```


## Production closeout — 2026-10-03

Production deployment completed from exact merged Git SHA:

```text
PR                         = #714
DEPLOY_SHA                 = cdcd1725946304fcb70f86a169fc56d614d94fd4
RUNTIME_HASH_PARITY        = PASS
PY_COMPILE                 = PASS
TARGETED_SIGNAL_DEV_TESTS  = 22/22 PASS
SERVICE_RESTART            = NO
TIMER_RESTART              = NO
CANONICAL_READY_MUTATION   = NO
PLAN/TARGET MUTATION       = NO
BE_MUTATION                = NO
LIVE_ORDER_CHANGE          = NO
```

The first natural Signal Dev cycle after deployment evaluated at
`2026-10-03T07:56:46.774395Z` and returned:

```text
status                         = PASS_WITH_BLOCKED_ROWS
economic_close_reconciled_count= 91
lifecycle_error_count          = 0
duplicate_open_symbol_count    = 0
active_position_count          = 1
```

All 91 targeted rows now persist:

```text
position_state = CLOSED_TP1
observation state = INVALID
```

where TP1 was the first economic close event and invalidation occurred later.
The observation invalidation timestamps remain present.

Post-reconciliation integrity audit:

```text
reconciled_tagged               = 91
CLOSED_TP1                      = 91
observation INVALID preserved   = 91
canonical plan hash mismatch    = 0
target hash mismatch            = 0
```

Verified examples include ZK `BS#900000751`, ALICE `BS#900000740`, and
BIGTIME `BS#900000769`. BIGTIME remains correctly excluded from
execution-qualified TP1 performance because its actual fill-to-TP1 geometry
was below the P0 execution threshold; its economic PAPER position state is
nevertheless correctly frozen as `CLOSED_TP1` because the historical PAPER
position actually closed at that old TP1 before later observation invalidation.

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
P0_ECONOMIC_CLOSE_FREEZE_cdcd1725_20261003T075557Z/deploy.receipt.txt
```
