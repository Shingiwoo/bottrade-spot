# Spot V4 FAST WAIT_RETEST Requalification Priority V1

Status: **DEPLOYED / NATURAL RUNTIME PASS / R1 INTEGRATION PASS**

Date: 2026-09-30

## Purpose

Reduce requalification latency for current-strength FAST candidates that already
received a valid Sonar decision of `WAIT_RETEST`.

This repair does **not** convert WAIT_RETEST into entry. It only guarantees that
an overdue WAIT_RETEST candidate is sampled again so the existing 15m/5m
qualification logic can detect when the retest has actually completed.

## Evidence

FAST false-negative evidence at the 6h boundary had matured to:

```text
ALL suppressed Market Movers
resolved 6h = 244
+4%  = 19.67%
+6%  =  9.84%
+8%  =  6.15%
+10% =  4.92%

WAIT_RETEST
resolved 6h = 53
+4%  = 24.53%
+6%  = 15.09%
+8%  =  9.43%
+10% =  5.66%
```

This does not justify auto-promoting WAIT_RETEST. It does justify checking
whether WAIT_RETEST is being re-evaluated promptly.

Read-only runtime inspection found a concrete current case:

```text
symbol                    = MUBARAKUSDT
FAST-strength             = active
qualification status      = WAIT_RETEST
last qualified            = 2026-09-29T22:16:04Z
observed requal age       = ~606s, later ~768s
selected in latest cycle  = NO
```

The qualification formula itself already includes the desired structural inputs:

```text
15m EMA13 hold 4-of-6
15m EMA13 rising / accepted
5m EMA13 hold or reclaim or breakout
5m micro higher-low
RS
immediate flow
BTC intraday context
resistance authority
structural risk
```

The defect is therefore scheduling latency, not missing retest logic.

## Repair

The bounded Sonar allocation remains six symbols per cycle.

Reserved layout when all classes are present:

```text
2 FAST_READY_PENDING_DECISION
1 overdue WAIT_RETEST requalification
2 hot/current-strength
1 fairness
-----------------------------
6 total
```

Unused pending-decision or WAIT_RETEST requalification capacity returns to the
normal hot pool.

A WAIT_RETEST candidate is requalification-due only when:

```text
current FAST-strength is active
prior qualification status = WAIT_RETEST
last qualification exists
age since last qualification >= 120 seconds
```

The 120-second threshold intentionally matches the current fresh-decision
contract.

This is a **selection-priority** rule only. The selected symbol is rerun through
the unchanged Sonar Fast Qualification and Sonar Entry Decision logic.

## Safety invariants

```text
MAX_SYMBOLS_PER_CYCLE         = 6
WAIT_RETEST_AUTO_ENTRY        = NO
SONAR_ACTIONABLE_CHANGE       = NO
RS_THRESHOLD_CHANGE           = NO
FLOW_THRESHOLD_CHANGE         = NO
ANTI_CHASE_CHANGE             = NO
RESISTANCE_CHANGE             = NO
ROOM_RULE_CHANGE              = NO
FAST_STRENGTH_TTL_CHANGE      = NO
READY_CHANGE                  = NO
PAPER_AUTHORITY_CHANGE        = NO
TELEGRAM_CHANGE               = NO
MEDIUM_CHANGE                 = NO
SWING_CHANGE                  = NO
BE_CHANGE                     = NO
LIVE_ORDER_CHANGE             = NO
```

## Dry-run acceptance

Against current VPS state, the branch selected:

```text
MUBARAKUSDT, RAREUSDT, AGPUBUSDT, ALICEUSDT, METUSDT, WBETHUSDT
```

and explicitly marked:

```text
MUBARAKUSDT
state       = WAIT_RETEST_REQUALIFICATION_DUE
age         = ~768s
selection   = priority only
admission   = unchanged
```

## Binance scope

The current official Binance documentation was rechecked before this repair.
This change does not alter Binance endpoints, kline semantics, request signing,
orders, or execution behavior. It only changes which existing detected symbol
receives one of the already-bounded qualification slots.

## Runtime acceptance

After exact-SHA deploy verify natural cycles for:

```text
selected_count <= 6
overdue WAIT_RETEST receives requalification slot when present
qualification telemetry exposes the requalification symbol
WAIT_RETEST may remain WAIT if conditions are still incomplete
any transition to actionable must come from existing qualification predicates
lifecycle_error_count = 0
no policy threshold or execution mutation
```


## R1 runtime integration fix

The first natural acceptance attempt after V1 deployment exposed a runner-only integration defect:

```text
qualification latest remained schema 1.4.0
new telemetry was absent
primary PAPER service remained success
lifecycle_error_count remained 0
```

Root cause: the runner used `_map(...)` while persisting
`fast_strength_episode_id` into qualification state but had not defined the
local helper.

The defect affected the new qualification sidecar completion path, not the
primary PAPER authority. It was detected before claiming runtime acceptance.

R1 adds the missing mapping helper and adds a regression assertion.

R1 validation is stronger than V1 validation:

```text
py_compile                  = PASS
targeted direct tests       = 82/82 PASS
isolated runner execution   = PASS
isolated schema             = 1.5.0
isolated selected_count     = 6
allocation policy           = new WAIT_RETEST layout
```

The isolated run used an empty temporary state-root, so it correctly reported
zero overdue requalification rows. The earlier production-state dry-run remains
the direct evidence that MUBARAKUSDT is selected when overdue context exists.


## Final runtime closeout

V1 scheduler merge:

```text
V1_SHA                        = 07aa74802bcfad5f2e6f0c53fce6da11868961b0
runtime parity                = 2/2 PASS
initial natural acceptance    = NOT PASS
reason                        = runner-local _map helper missing
primary PAPER                 = success
lifecycle_error_count         = 0
```

R1 runner integration fix:

```text
R1_SHA                        = e7707cbb0f0a889054542becc146a5fc12558487
runtime parity                = 1/1 PASS
targeted tests                = 82/82 PASS
isolated runner execution     = PASS
```

Natural R1 acceptance:

```text
qualification_at              = 2026-09-29T22:36:05.761544Z
qualification schema          = 1.5.0
selected_count                = 6
allocation                    = 2 pending + 1 WAIT_RETEST requal + 2 hot + 1 fairness

requalification symbols       = MUBARAKUSDT, ZROUSDT

MUBARAKUSDT:
  qualification               = WAIT_RETEST
  15m EMA13 acceptance        = PASS
  5m execution                = PASS
  RS                          = STRONG
  immediate flow              = FAIL
  fresh Entry Decision        = WAIT_RETEST

ZROUSDT:
  qualification               = REACCEL_WATCH
  fresh Entry Decision        = WAIT_RETEST

entry_decision_at             = 2026-09-29T22:36:06.288657Z
lifecycle_error_count         = 0
service result                = success
```

This is the intended behavior: overdue WAIT_RETEST candidates are now revisited
promptly, but a requalification slot does not weaken the entry rules.

MUBARAK is an especially useful runtime proof: the scheduler found it again,
15m/5m structure and RS were already valid, but insufficient immediate flow
kept it in WAIT_RETEST. The repair therefore improves timing without converting
WAIT into automatic PAPER admission.

The 6h false-negative evidence remains the motivation for this scheduler repair,
while the unchanged gates continue to decide whether the retest is actually
complete.
