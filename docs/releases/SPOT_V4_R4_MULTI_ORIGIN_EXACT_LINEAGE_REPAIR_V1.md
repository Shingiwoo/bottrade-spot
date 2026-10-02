# Spot V4 — R4 Multi-Origin Exact-Lineage Repair V1

Date: 2026-10-02

Status: **PRODUCTION ACTIVE / NATURAL R4 ACCEPTANCE PASS**

## Scope

Repair the R4 exact forward-outcome adjudicator after R2/R3 legitimately began
emitting more than one causal origin row for the same immutable canonical signal.

This remains research-only:

```text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT   = NONE

STRATEGY_CHANGE    = NO
PROFILE_CHANGE     = NO
ADMISSION_CHANGE   = NO
READY_CHANGE       = NO
PAPER_CHANGE       = NO
TELEGRAM_CHANGE    = NO
BE_CHANGE          = NO
LIVE_ORDER_CHANGE  = NO
NEW_SCHEDULER      = NO
```

## Incident

R4 cron remained installed and continued firing every five minutes, but every
cycle after the new BICO lineage appeared crashed before writing `latest.json`:

```text
RuntimeError:
R2_DUPLICATE_EXACT_SIGNAL:BSP-69ae1827698f66efc1bc7c2c
```

Evidence Registry therefore marked `R4_FORWARD_OUTCOME` STALE even though the
cron scheduler itself was healthy.

## Root cause

R2 is origin-event based, not signal based.

One immutable canonical signal may legitimately be explained by more than one
causal origin event when the same strategy evidence reappears during the same
opportunity/generation/plan identity.

The affected signal had two R2 exact lineage rows:

```text
signal_id              = BSP-69ae1827698f66efc1bc7c2c
symbol                 = BICOUSDT
owner cell             = FAST_PULLBACK

origin #1
  event                = f9e28d5d2a54608270fb7091
  first seen           = 2026-10-01T21:08:40.155539Z

origin #2
  event                = 023c071c49fc00d1f6141fec
  first seen           = 2026-10-02T01:08:39.129919Z
```

Both rows shared the same immutable identity:

```text
opportunity_id
generation_id
generation_instance_id
market_context_id
entry_plan_id
plan_hash
```

R3 also emitted two owner rows for the same signal, and both resolved to exactly
the same owner semantics:

```text
OWNER_RESOLVED_RESEARCH_ONLY
FAST_PULLBACK
promotion_semantics_eligible=true
```

R4 incorrectly enforced one R2 row per `signal_id` and crashed on the valid
multi-origin topology.

## Repair

R4 now groups exact lineage and owner evidence by signal.

Equivalent multi-origin rows may collapse to one R4 registration **only** when:

1. every R2 exact row has the same immutable plan identity;
2. every resolved R3 owner has the same exact identity;
3. every resolved R3 owner has the same owner semantics;
4. R3 and R2 are paired by the same `origin_event_id`;
5. the R2 plan hash equals canonical READY's immutable plan hash.

When more than one valid origin pair remains, R4 deterministically selects the
earliest `owner_first_seen_at`, then `origin_event_id` as a stable tiebreak.

The repair remains fail-closed for:

```text
R2_CONFLICTING_EXACT_SIGNAL
R2_DUPLICATE_ORIGIN_EVENT
R3_CONFLICTING_EXACT_SIGNAL_IDENTITY
R3_CONFLICTING_OWNER_FOR_SIGNAL
R3_DUPLICATE_OWNER_ORIGIN
R3_R2_ORIGIN_PAIR_MISSING
R3_R2_EXACT_IDENTITY_MISMATCH
R3_R2_ORIGIN_EVENT_MISMATCH
R3_R2_GENERATION_INSTANCE_MISMATCH
R2_READY_PLAN_HASH_MISMATCH
```

Unknown R3 owner states continue to surface as
`R3_OWNER_NOT_RESOLVED`, preserving the existing fail-closed contract.

## Validation

Current-source invariants before deployment:

```text
R2 READY_EXACT_LINEAGE rows = 30
unique canonical signals    = 29
multi-origin signals         = 1
conflicting R2 identities    = 0
conflicting R3 semantics     = 0
resolved R3/R2 pair mismatch = 0
R2 vs READY plan-hash mismatch = 0
```

Targeted/downstream tests:

```text
R4 direct zero-arg tests                = 23/23 PASS
R4.1 target/profile tests               = 18/18 PASS
R5 promotion cohort zero-arg tests      = 13/13 PASS
Evidence Registry tests                 = 3/3 PASS

total executed zero-arg tests           = 57/57 PASS
fixture-dependent pytest-only tests     = 1 NOT RUN
py_compile                              = PASS
git diff --check                        = PASS
```

Pytest itself is not installed in the available VPS Python environments, so
pytest execution is not claimed.

## Live-source isolated replay

A copy of the current R4 production state was replayed with current R2/R3/READY
sources and the patched R4 module.

Result:

```text
created registrations = 1
source errors          = 0
waiting owners         = {WAIT_EXACT_LANE_ORIGIN: 4}

BICO registration     = created
selected origin       = f9e28d5d2a54608270fb7091
owner cell            = FAST_PULLBACK
signal plan hash      = 73889d6df421f1b8d59633656572b9cac74357cdde6e06aa43efd6b35a73b9ed

LIVE_SOURCE_REPLAY=PASS
```

The runtime R4 state was not mutated by this replay.

## Binance compatibility

Official Binance Spot API changelog was checked again before this repair. The
current Spot changelog reports Last Updated 2026-07-27.

This repair does not change:

```text
Binance endpoint
1m kline interval
request weight
request timeout
candle boundary
first-touch policy
same-candle ambiguity policy
market-data source
```

## Deployment acceptance

After exact-SHA deployment require:

1. runtime script SHA parity;
2. existing R4 cron remains unchanged;
3. no service/timer restart;
4. first natural R4 cycle returns `PASS_R4_FORWARD_OUTCOME`;
5. `cycle_error_count=0`;
6. BICO registers exactly once using the deterministic earliest equivalent
   origin pair;
7. Evidence Registry moves R4 back to FRESH;
8. R4.1/R5 continue without integrity errors;
9. documentation closeout records final runtime evidence.


## Production closeout

Implementation PR:

```text
PR          = #596
DEPLOY_SHA  = 589e00996e219c1ee83f399169e31fc9a9d44acb
```

Runtime deployment replaced only:

```text
app/scripts/spot_v4_r4_exact_forward_outcome_adjudicator_v1.py
```

Runtime parity:

```text
old SHA256 = ad484f1b1b3dc87395b866eea9177e0d4e63b617c4ee5177376755965231bae3
new SHA256 = bdb6947e696e456f2c5eca51f0c1c318e803245a9d3c463c15b35a7ee333e661
parity     = PASS
py_compile = PASS
```

No cron, service, timer, or trading owner was restarted or changed.

First natural R4 cron after deployment:

```text
observed_at             = 2026-10-02T01:45:01.620013Z
status                  = PASS_R4_FORWARD_OUTCOME
cycle_error_count       = 0

registration_count      = 25
new_registration_count  = 1
decisive_count          = 23
TP1_FIRST               = 5
STOP_FIRST              = 18

BICO registration       = YES
BICO origin_event_id    = f9e28d5d2a54608270fb7091
BICO owner_cell         = FAST_PULLBACK
```

This confirms the equivalent multi-origin signal was reconciled once and the
deterministic earliest exact origin pair was frozen.

Evidence Registry after the same natural cycle:

```text
total             = 14
fresh             = 14
stale             = 0
broken            = 0
ready_for_review  = 4

R4_FORWARD_OUTCOME
  health          = FRESH
  sample          = 25
  decisive        = 23

R4_1_TARGET_PROFILE
  health          = FRESH
  sample          = 25

R5_FORWARD_PROMOTION_COHORT
  health          = FRESH
  sample          = 23
  decisive        = 22
```

Runtime evidence and rollback:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_R4_MULTI_ORIGIN_EXACT_LINEAGE-589e0099-20261002T014102Z/
  deploy.receipt.txt
  natural-cycle.txt
  rollback.sh
  backups/
```

Final status:

```text
PASS_R4_MULTI_ORIGIN_EXACT_LINEAGE_REPAIR_V1_PRODUCTION
```
