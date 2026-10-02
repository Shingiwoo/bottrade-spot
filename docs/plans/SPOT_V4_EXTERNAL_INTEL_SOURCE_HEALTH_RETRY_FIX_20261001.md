# SPOT V4 — EXTERNAL INTELLIGENCE SOURCE HEALTH RETRY FIX

Date: 2026-10-01
Status: SOURCE FIX PREPARED / VALIDATED

## Incident

SonarV2 Source Health briefly displayed:

```text
CoinTrendz Whale Hunter
WHALE_FLOW
ERROR
```

The same runtime source later recovered without intervention:

```text
source_key=COINTRENDZ_WHALE
status=FRESH
message_count=20
parsed_event_count=17
error=null
```

This was therefore not a permanent parser or channel failure.

## Root cause

The existing collector used:

```text
DEFAULT_TIMEOUT_SECONDS=12
fetch_attempts=1
```

A direct VPS probe against:

```text
https://t.me/s/cointrendz_whalehunter
```

returned HTTP 200 on all five requests, but two requests completed at approximately:

```text
12.17s
12.33s
```

This sits directly on the old 12-second timeout boundary and can produce a
transient false `ERROR` health state even though the source is reachable.

The weakness is therefore partly in our collector resilience: a single slow
Telegram public-page fetch could mark a source ERROR for the whole cycle.

## Repair

Collector source hardening:

```text
DEFAULT_TIMEOUT_SECONDS=15
DEFAULT_FETCH_ATTEMPTS=2
```

Each source health row now records:

```text
fetch_attempts
recovered_after_retry
last_fetch_error
error
```

Semantics:

```text
first fetch succeeds
-> normal status

first fetch fails, retry succeeds
-> source parsed normally
-> recovered_after_retry=true
-> status is based on the recovered payload
-> last_fetch_error retains the transient failure

both attempts fail
-> status=ERROR
-> exact final fetch error retained
```

No trading decision uses these fields.

## SonarV2 presentation improvement

The source-health card source now exposes retry/error detail through the card
and status tooltip.

A recovered source remains `FRESH` but can show:

```text
retry x2
```

and the tooltip preserves the transient fetch error.

A final `ERROR` tooltip exposes the actual collector error rather than leaving
the operator with an unexplained red badge.

Asset source version:

```text
live-v2.js?v=2
```

Presentation runtime cutover is separate from collector runtime hardening.

## Validation

```text
external-intel regression = 13/13 PASS
isolated live-feed probe   = PASS
sources_error              = 0
COINTRENDZ_WHALE           = FRESH
fetch_attempts             = 1 in validation cycle
decision_authority         = NONE
execution_effect           = NONE
```

The live probe used temporary output paths under:

```text
/mnt/spot/ext/tmp/ext_intel_retry_probe
```

and did not mutate production research state.

## Authority boundary

Unchanged:

```text
decision_authority=NONE
execution_effect=NONE
automatic promotion=NO
READY change=NO
PAPER change=NO
Telegram trading signal change=NO
BE change=NO
LIVE order change=NO
```

This fix changes source acquisition resilience and observability only.


## Runtime deployment closeout

Collector hardening is active in production.

```text
DEPLOY_SHA=a838f253652f7b9a7878296fdc09e66f4bbff2fc
RUNTIME_HASH_PARITY=PASS

deployment receipt:
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_EXTERNAL_INTEL_RETRY-a838f253-20261001T165943Z/deploy.receipt.txt

first production cycle:
SOURCES_ERROR=0
COINTRENDZ_WHALE_STATUS=FRESH
COINTRENDZ_WHALE_FETCH_ATTEMPTS=1
COINTRENDZ_WHALE_RECOVERED_AFTER_RETRY=False
COINTRENDZ_WHALE_ERROR=None

API validation:
status=FRESH
source age ~=27s
```

Safety after cutover:

```text
spot-v4-unified-bs-v1.timer = active
spot-v4-canonical-signal-dev-paper-v1.timer = active
BE_TIMERS_ENABLED=0

service restart=NO
READY change=NO
PAPER change=NO
BE change=NO
LIVE order change=NO
```

The SonarV2 tooltip/source asset change is merged in Git but is not separately
cut over in this repair because the presentation release is root-owned. The
operational collector fix does not depend on that UI enhancement.
