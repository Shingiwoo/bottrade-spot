# Spot V4 PAPER Stall + Symbol Owner Invariant V2

Date: 2026-09-24

Status: **IMPLEMENTATION CANDIDATE**

## Scope

This release addresses two PAPER execution issues:

1. positions that made modest progress but then stalled/gave back for hours
   before TP1;
2. historical duplicate economic OPEN records for the same symbol that predate
   the current same-symbol trigger-only admission guard.

It does not modify immutable Canonical BS plans or live orders.

## PRE_TP1_FAILURE_V2

V2 supersedes the PAPER V1 management metadata while preserving the V1
no-follow-through rules:

```text
30m:
  MFE < 0.30%
  -> close PAPER exposure

60m+:
  MFE < 1.00%
  -> close PAPER exposure
```

V2 adds:

```text
STALL_AFTER_PROGRESS

elapsed >= 180m
TP1 not hit
structural invalidation not hit
1.00% <= cumulative MFE < 2.00%
current move <= +0.50%
giveback = MFE - current move >= 0.75 percentage points
-> close PAPER exposure
```

This is not a hard 180-minute timeout. A position with MFE >=2%, or current
progress above +0.50%, or insufficient giveback remains open.

The resulting economic close remains:

```text
position_state = CLOSED_PRE_TP1_FAILURE
pre_tp1_failure_exit_mode = STALL_AFTER_PROGRESS
```

Observation continues after the economic close.

## Existing open-position migration

Unlike V1, V2 may attach the new PAPER management metadata to currently
**economically OPEN, pre-TP1** records.

Migration scope:

```text
OPEN economic exposure only
highest_tp_hit = 0
not structurally invalidated
```

It does not rewrite:

- plan_hash;
- targets / targets_sha256;
- entry reference;
- structural invalidation;
- Lane / Strategy / Profile;
- Canonical READY identity.

Closed history is not reopened.

## Historical duplicate owner reconciliation

The current admission guard already prevents a new same-symbol READY from
opening an additional position:

```text
TRIGGER_ONLY_NO_NEW_POSITION
additional_capital = 0
```

However, historical records admitted before that guard can still leave duplicate
OPEN PAPER exposures.

V2 reconstructs the historical economic interval for earlier filled records.
A currently OPEN record is a violation only when its original admission time
falls inside an earlier filled owner's active interval for the same symbol.

Such a record is closed as:

```text
position_state = CLOSED_DUPLICATE_OWNER_RECONCILIATION
duplicate_owner_reconciliation_reason =
  HISTORICAL_ADMISSION_WHILE_SYMBOL_OWNER_ACTIVE
```

The record remains in observation/history and its immutable BS plan is
preserved.

After reconciliation, any remaining duplicate economic OPEN symbol is a hard
runtime invariant failure.

## Production evidence before implementation

Read-only runtime audit before implementation:

```text
UI observation-active >60m              = 42
economic OPEN + filled >60m             = 15 signals
economic OPEN unique symbols >60m       = 14
duplicate OPEN symbol                   = DOLOUSDT (2 OPEN records)

pre-policy OPEN >60m                    = 10
PRE_TP1_FAILURE_V1 OPEN >60m            = 5
```

The two current DOLO OPEN records were both historically admitted while an
earlier filled DOLO owner was still economically active. That earlier owner
later closed at TP1 at 2026-09-24T05:44:00Z.

Current strict stall examples matching the intended V2 shape included low
retained-progress positions such as PORTO / EPIC / ALLO, while higher-MFE or
better-retained-progress positions such as RUNE / ZKC / FLUX / ZAMA remained
outside the stall gate.

This is PAPER operational evidence, not proof of live profitability.

## Binance boundary

Latest official Binance Spot documentation was checked before implementation.
This release adds no Spot order, account, market-data, exchangeInfo, or filter
request. It therefore does not change request weight or exchange execution
behavior.

## Validation requirements

- targeted Signal Dev tests PASS;
- Python compile PASS;
- exact branch/runtime dry-run identifies the expected duplicate-owner records;
- canonical plan/target immutability remains enforced;
- exact merged SHA deploy;
- natural Signal Dev cycle PASS;
- duplicate economic OPEN symbols = 0 after reconciliation;
- deployment receipt written;
- Git documentation closeout after deployment.

## Safety

```text
BS plan mutation             = NO
Canonical READY mutation     = NO
target mutation              = NO
entry mutation               = NO
live order change            = NO
additional position          = FORBIDDEN
observation after close      = YES
PAPER execution mutation     = YES
```


## Production deployment closeout — 2026-09-24

Exact implementation/deployment SHA:

```text
e8c28add7f2b9aa4458fc56ecdca2801917168e3
```

Pre-deploy validation:

```text
targeted Signal Dev tests = 18/18 PASS
Python compile            = PASS
production-state dry-run  = PASS
full settle dry-run       = PASS
dry-run lifecycle errors  = 0
```

Runtime parity:

```text
module Git/runtime blob = a62d707d47909385c37b57b26a4d396f7ccfe5c5
runner Git/runtime blob = 8f859e6257b776583911bf7d3bbf073776a3bced
runtime parity          = PASS
```

First natural post-deploy Signal Dev cycle:

```text
status                              = PASS
policy                              = PRE_TP1_FAILURE_V2
policy scope                        = OPEN_POSITION_MIGRATION_PLUS_NEW_SIGNAL
position policy migrated            = 16
duplicate owner reconciled          = 2
stall-after-progress closed         = 2
duplicate OPEN symbol count         = 0
lifecycle error count               = 0
active position count after cycle   = 14
```

Historical DOLO violations reconciled:

```text
BSP-12127022e9f0357bdcca0a4b
  -> CLOSED_DUPLICATE_OWNER_RECONCILIATION
  earlier owner = BSP-5c1bd1131e88f9d94e986de4

BSP-6fcdc53d0af62e0106650ac6
  -> CLOSED_DUPLICATE_OWNER_RECONCILIATION
  earlier owners =
     BSP-5c1bd1131e88f9d94e986de4
     BSP-12127022e9f0357bdcca0a4b
```

The actual causal stall decisions in the first production cycle were:

```text
ALLOUSDT
  reason   = PRE_TP1_STALL_AFTER_PROGRESS_180M
  MFE      = 1.3342456380%
  current  = -0.7526513856%
  giveback = 2.0868970236pp

KITEUSDT
  reason   = PRE_TP1_STALL_AFTER_PROGRESS_180M
  MFE      = 1.9726858877%
  current  = 0.3793626707%
  giveback = 1.5933232170pp
```

PORTO had matched an earlier read-only snapshot but did not meet the strict
causal rule by the production evaluation point, so it was not closed. The
policy therefore acted on current point-in-time state rather than replaying a
stale audit snapshot.

Runtime service remained:

```text
spot-v4-canonical-signal-dev-paper-v1.timer = active
service Result                              = success
ExecMainStatus                              = 0
service restart                             = NO
live order change                           = NO
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PAPER_STALL_OWNER_V2-e8c28add/deploy.receipt.txt
```

Backup:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/backups/
paper_stall_owner_v2_e8c28add
```

Final runtime status:

```text
FINAL_STATUS=PASS_PAPER_STALL_OWNER_V2_DEPLOY
```
