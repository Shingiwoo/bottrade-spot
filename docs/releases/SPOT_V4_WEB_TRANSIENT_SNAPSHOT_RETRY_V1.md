# Spot V4 Web Transient Snapshot Retry V1

Date: 2026-09-25

Status: **IMPLEMENTATION CANDIDATE**

## Problem

The Web presentation reads several producer-owned JSON files that are updated
during the Signal Dev cycle. The adapter intentionally fail-closes if the
Signal Dev summary count and persisted signal cohort are temporarily different:

```text
CONSUMER_SNAPSHOT_IN_PROGRESS
```

This protects the UI from mixing two producer generations.

However, the Web route previously converted this transient condition directly
into HTTP 503. The browser then cleared all canonical data until its next
30-second refresh, which could make a healthy system look down.

## Production evidence

A read-only runtime watch captured the exact producer commit window:

```text
2026-09-24T21:50:39Z  /health = 200 FRESH

2026-09-24T21:50:48Z  = 503 CONSUMER_SNAPSHOT_IN_PROGRESS
...
2026-09-24T21:51:01Z  = 503 CONSUMER_SNAPSHOT_IN_PROGRESS

2026-09-24T21:51:02Z  /health = 200 FRESH
```

Observed transient duration was approximately 14 seconds.

The Web service itself remained active/running. The condition was producer
snapshot replacement, not a Binance outage and not a presentation process
failure.

## V1 behavior

`/api/latest` retries **only** this exact transient reason:

```text
reason   = CONSUMER_SNAPSHOT_IN_PROGRESS
attempts = 10
delay    = 2 seconds
maximum bounded wait ~= 18 seconds before the final attempt fails
```

The route does not serve an older cached payload while retrying. It waits for a
new internally consistent canonical snapshot.

All other failures remain immediate fail-closed responses, including:

- source unavailable;
- source stale;
- identity mismatch;
- plan/target mismatch;
- ownership/boundary failures;
- schema failures.

If the producer remains inconsistent beyond the retry budget, the UI still
receives HTTP 503 with empty canonical arrays.

## Health semantics

`/health` does not block on the retry loop.

During the exact transient producer window it returns:

```json
{
  "ok": true,
  "service": "spot-v4-canonical-presentation",
  "status": "UPDATING",
  "detail": "CONSUMER_SNAPSHOT_IN_PROGRESS",
  "decision_authority": "NONE"
}
```

This distinguishes a healthy presentation process waiting on a producer commit
from a persistent source failure.

Non-transient source failures remain HTTP 503.

## No stale fallback

This release does **not** introduce:

- legacy snapshot fallback;
- persisted Web cache fallback;
- previous API payload replay;
- bypass of adapter identity/count checks.

The authoritative adapter checks remain unchanged.

## Binance boundary

Latest official Binance Spot developer documentation was checked before this
change. The current Spot changelog is dated 2026-07-27. This release introduces
no Binance endpoint, market request, account request, order action, rate-limit
change, or exchange behavior change.

## Safety

```text
CHANGE_TYPE                 = PRESENTATION_ONLY
ADAPTER_CANONICAL_CHECKS    = UNCHANGED
LEGACY_FALLBACK             = NO
STALE_FALLBACK              = NO
BS_DECISION_CHANGE          = NO
CANONICAL_READY_CHANGE      = NO
SIGNAL_DEV_LIFECYCLE_CHANGE = NO
PAPER_EXECUTION_CHANGE      = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
NEW_BINANCE_REQUEST         = NO
```

Deployment requirements:

- exact merged SHA;
- targeted retry tests PASS;
- Python compile PASS;
- production-state replay PASS;
- runtime blob parity PASS;
- natural producer boundary test returns API 200 after bounded wait;
- health reports UPDATING during a transient window if observed;
- receipt + rollback;
- post-deploy Git documentation closeout.


## Production deployment closeout — 2026-09-25

Exact implementation/deployment SHA:

```text
916e8a7c85e0cb7c142cdf608210f2ab604ac4c6
```

Production deployment receipt reported:

```text
FINAL_STATUS=PASS_WEB_TRANSIENT_SNAPSHOT_RETRY
RUNTIME_RETRY_CONTRACT=PASS
RUNTIME_PARITY=PASS
HTTP_ACCEPTANCE=PASS
API_STATUS=FRESH
RETRY_ATTEMPTS=10
RETRY_DELAY_SECONDS=2.0
LEGACY_FALLBACK=NO
STALE_FALLBACK=NO
```

Runtime release:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/
916e8a7c85e0cb7c142cdf608210f2ab604ac4c6
```

Service verification:

```text
fresh-rotation-web.service
  ActiveState = active
  SubState    = running
  Result      = success
  ExecMainStatus = 0
```

HTTP acceptance after deployment:

```text
/            = 200
/observation = 200
/performance = 200
/health      = 200
```

The exact-runtime retry contract was re-run from the deployed release before
cutover and passed:

```text
transient CONSUMER_SNAPSHOT_IN_PROGRESS
  -> retry
  -> consistent snapshot
  -> PASS

non-transient SOURCE_STALE
  -> immediate fail-closed
  -> PASS
```

### Natural post-deploy observation

A 210-second production watch was run after deployment across several Signal Dev
timer cycles.

Observed result:

```text
WATCH_START = 2026-09-24T22:12:14Z
initial health = 200 FRESH
SEEN_UPDATING = False
WATCH_END   = 2026-09-24T22:15:44Z
```

No `CONSUMER_SNAPSHOT_IN_PROGRESS` race occurred during that specific
post-deploy observation window, so the natural retry branch was not triggered
during the watch. This is recorded explicitly rather than claiming a retry that
did not occur.

The important before/after evidence remains:

- before deployment, a real production race was captured for roughly 14 seconds
  and returned repeated HTTP 503
  `CONSUMER_SNAPSHOT_IN_PROGRESS`;
- the deployed exact-runtime contract proves that exact reason is retried while
  all other failures remain fail-closed;
- after deployment, multiple natural cycles were observed without Web
  unavailability.

Final API verification after the natural watch:

```text
served_at_utc       = 2026-09-24T22:16:28.753472+00:00
source_evaluated_at = 2026-09-24T22:15:47.938614Z
API_STATUS          = FRESH
OPEN_POSITIONS      = 12
OBSERVATION_ACTIVE  = 61
ROTATION_COUNT      = 10
```

These counts are lifecycle-driven and are not fixed by this presentation
change.

Safety boundary remains:

```text
CHANGE_TYPE                 = PRESENTATION_ONLY
ADAPTER_CANONICAL_CHECKS    = UNCHANGED
LEGACY_FALLBACK             = NO
STALE_FALLBACK              = NO
BS_DECISION_CHANGE          = NO
CANONICAL_READY_CHANGE      = NO
SIGNAL_DEV_LIFECYCLE_CHANGE = NO
PAPER_EXECUTION_CHANGE      = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
NEW_BINANCE_REQUEST         = NO
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_WEB_TRANSIENT_SNAPSHOT_RETRY-916e8a7c-20260924T220415Z/
deploy.receipt.txt
```

Rollback:

```text
sudo bash /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_WEB_TRANSIENT_SNAPSHOT_RETRY-916e8a7c-20260924T220415Z/
rollback.sh
```

Final status:

```text
PASS_WEB_TRANSIENT_SNAPSHOT_RETRY
```
