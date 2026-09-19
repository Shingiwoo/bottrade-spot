# SOP Analysis Packet V1.2

Status: **IMPLEMENTED / VALIDATED / NOT DEPLOYED / NOT FORWARD VERIFIED**

## Purpose

V1.2 normalizes A5.2 source-neutral causal market context and post-decision lifecycle reporting without expanding SOP authority.

```text
DECISION_PACKET = causal only
UPDATE_PACKET   = post-decision monitoring only
UPDATE -> DECISION feedback = forbidden
```

## Market identity

```text
MACRO_SCALP_V1  -> source_identity_type=detection_id
CONTINUATION_V4 -> source_identity_type=generation_id
```

Normalized Decision Packet fields:

```text
market.source_identity_type
market.source_identity
market.context_model
market.context_schema_version
market.observed_at
market.availability
```

Availability:

```text
AVAILABLE_CAUSAL_SOURCE_JOIN
NOT_AVAILABLE_EXACT_CAUSAL_JOIN
```

Legacy immutable Continuation packets remain fail-closed. They are not repaired with current market data.

## Hard invariants

```text
outcome_sources_read = false
lifecycle_source_read = false
p2_sources_read = false
retrospective_join = false
future_source_read = false
```

## Update Packet

V1.2 normalizes:

```text
current_price
highest_price
lowest_price
mfe_pct
mae_pct
highest_tp_hit
target_hits[level,label,price,return_pct,hit,hit_at]
invalidated
invalid_at
state
```

All packet timestamps remain UTC ISO-8601. WIB conversion belongs only to Telegram presentation.

## Validation

Source regression:

```text
24 / 24 PASS
```

Read-only historical validation over 28 immutable MSP decision snapshots:

```text
packet pairs                       = 28
errors                             = 0
AVAILABLE_CAUSAL_SOURCE_JOIN       = 23
NOT_AVAILABLE_EXACT_CAUSAL_JOIN    = 5
target price/return/kind/source    = PASS
update cannot feed decision        = PASS
packet-to-Telegram render          = 28 / 28
```

No P2 outcome was read and no runtime source was changed.

## Deployment boundary

```text
IMPLEMENTED = YES
REGRESSION = PASS
HISTORICAL_REGRESSION = PASS
DEPLOYED = NO
FORWARD_CONTINUATION_VERIFIED = NO
A5_3 = WAIT_SAMPLE
```

Deployment is intentionally deferred until the P2 evaluation transaction is closed.
