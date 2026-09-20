# SOP Analysis Packet V1.2

Status: **IMPLEMENTED / VALIDATED / MERGED SOURCE / DEPLOYMENT CANDIDATE**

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

Latest read-only historical validation over 41 immutable MSP decision snapshots:

```text
packet pairs                       = 41
errors                             = 0
AVAILABLE_CAUSAL_SOURCE_JOIN       = 36
NOT_AVAILABLE_EXACT_CAUSAL_JOIN    = 5
target price/return/kind/source    = PASS
update cannot feed decision        = PASS
packet-to-Telegram render          = 41 / 41
```

No P2 outcome was read and no runtime source was changed.

## Deployment boundary

```text
IMPLEMENTED = YES
REGRESSION = PASS
HISTORICAL_REGRESSION = PASS
DEPLOYED = NO
SOURCE_NATURAL_CONTINUATION_COMPATIBILITY = PASS_N1
A5_3 = PASS_NATURAL_FORWARD_EVIDENCE_N1
```

P2 is closed FAIL. The analysis/presentation/reporting deployment candidate is therefore unblocked while P3 trading promotion remains prohibited.


## Source merge

```text
Source merge SHA = 22f5fafcbb18bad6e5f557fa9e4bfbca6c1c038c
Runtime deployment = NO
```

A natural post-A5.2 CELRUSDT Continuation snapshot was also exercised against the merged V1.2 source in read-only staging:

```text
market availability = AVAILABLE_CAUSAL_SOURCE_JOIN
identity type = generation_id
retrospective_join = false
future_source_read = false
outcome_source_read = false
lifecycle_source_read = false
p2_sources_read = false
targets = 10
```

This is source compatibility evidence, not runtime deployment evidence.
