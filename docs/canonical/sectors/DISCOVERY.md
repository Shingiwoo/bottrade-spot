# Discovery Contract

OWNER: `V4 native discovery`

VERSION: **1.1.0**

INPUT: Binance Spot public market data + crypto-only universe eligibility.

OUTPUT: candidate/opportunity observations with causal timestamp and price provenance.

MAY CHANGE: detection logic within an explicitly promoted Discovery contract.

MAY NOT CHANGE: lane, strategy, profile, entry, targets, READY, Telegram authority, BE execution.

Research discovery variants may collect evidence but cannot become canonical inputs without promotion.

## Fresh Rotation funnel evidence

Fresh Rotation emits reject evidence for each cycle without changing admission.

```text
PREFILTER
D1_4H_QUALIFICATION
1H_FLOW_QUALIFICATION
```

Reject reason telemetry is observational only:

```text
decision_authority = NONE
execution_effect   = NONE
changes_admission  = false
```

The current hard rules remain unchanged by this telemetry release. In
particular, `room_to_30d_high` is not a reject reason and cannot inherit the
canonical TP1 4% floor.

Low coverage never triggers threshold relaxation.

## Pure BS recency semantics

The legacy field `active_hours=8` means maximum age since
`last_observed_at/checkpoint_at`, not maximum age since
`first_discovered_at`.

Canonical interpretation:

```text
max_last_seen_age_hours = 8
setup_age_timeout       = false
```

A multi-day setup may remain eligible while it continues to be observed.

The native tracker freshness threshold is distinct from this candidate recency
rule. Registry source acceptance may include an explicit post-refresh tolerance;
that tolerance is not a setup-age timeout.
