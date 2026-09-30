# Spot V4 Web Performance Foundation V1.1 Cleanup

Date: 2026-09-26
Status: IMPLEMENTATION CANDIDATE

## Scope

Plan 1.1 is presentation-only cleanup after Web Performance Foundation V1 and Attention Sonar production cutover.

Changes:

- `/health` reuses the same validated generation cache as the V2 presentation APIs instead of rebuilding the full canonical snapshot on every health request;
- Observation replaces `setInterval(30s)` with a single bounded `setTimeout` refresh timer;
- Signal Performance uses the same bounded timer pattern;
- Observation and Performance do not poll while the browser tab is hidden;
- visibility return triggers one refresh;
- `pagehide` clears the pending timer;
- immutable JS asset versions are bumped to `10b2`.

## Authority boundary

CHANGE_TYPE = PRESENTATION_ONLY
BS_DECISION_CHANGE = NO
CANONICAL_READY_CHANGE = NO
SIGNAL_DEV_LIFECYCLE_CHANGE = NO
PAPER_EXECUTION_CHANGE = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
NEW_BINANCE_REQUEST = NO

## Validation

Static/runtime contract tests: 6/6 PASS.
Python compile: PASS.
Observation JS syntax: PASS.
Performance JS syntax: PASS.
git diff check: PASS.

Accelerated browser timer soak:

- Observation: 200 visibility hide/show cycles, 201 fetches, max active timer = 1, final timers after pagehide = 0;
- Performance: 200 visibility hide/show cycles, 201 fetches, max active timer = 1, final timers after pagehide = 0.

Staged server benchmark:

- cold readiness: ~700 ms;
- `/health` steady-state p50 2.47 ms, p95 3.77 ms;
- Observation V2 p50 6.91 ms, p95 9.00 ms;
- Performance V2 p50 7.13 ms, p95 9.47 ms;
- Sonar V2 p50 1.65 ms, p95 3.38 ms;
- 1,200 mixed requests: 0 errors, ~88.9 req/s sequential;
- steady-state RSS delta over additional 400 mixed requests: 0 KB.

Occasional Observation/Performance max spikes during the soak corresponded to source-generation refresh; steady-state p95 remained below 10 ms.

## Evidence Control Center E6 extension — 2026-09-30

`/performance` now has an implementation-ready evidence layer above the
existing canonical Signal Dev history.

New endpoint:

```text
/api/v2/performance/evidence
```

It provides Signal Dev lane metrics, persisted macro-regime breakdown, and
a separately-labelled A2 multi-horizon research cohort. PRE_TP1 failures stay
separate from decisive invalidation outcomes.

The page also renders Evidence Registry status for A2, R4, R4.1, and R5.
Browser code does not derive promotion readiness or universal sample thresholds.

Production activation of this E6 extension remains pending.

## Evidence Control Center E6 production closeout — 2026-09-30

E6 is now active in production at exact presentation SHA
`15c9d675171b4e09c20563805f28c91c5669b7a1`.

Runtime acceptance passed for canonical Performance, Performance Evidence,
Evidence Registry, and the existing Observation/Sonar/Research pages.
Presentation parity passed `16/16` before and after cutover.

Signal Dev and A2 remain separate cohorts (`cohort_mixing=false`). The page
does not reinterpret A2 as realized Signal Dev performance or PnL.

Only `fresh-rotation-web.service` restarted. Unified BS and canonical Signal
Dev PAPER timers remained active.

No new Binance request and no BS/READY/PAPER/Telegram/BE/LIVE mutation was
introduced.
