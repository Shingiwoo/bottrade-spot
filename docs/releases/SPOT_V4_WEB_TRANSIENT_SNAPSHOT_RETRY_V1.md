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
