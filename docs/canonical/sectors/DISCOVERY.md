# Discovery Contract

OWNER: `V4 native discovery`

VERSION: **1.3.0**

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


## Market Mover Rotation V1

Fresh Rotation may emit an observational market-mover board from the same
canonical Binance Spot public ticker snapshot used by BS Discovery.

```text
SPOT_V4_MARKET_MOVER_ROTATION_V1

24h gainer rank
24h loser rank
prior rank
rank delta
gainer / loser state
```

The mover board is computed across the eligible liquid crypto-only USDT universe
**before** the Fresh Rotation anti-chase admission gates are applied. Therefore a
symbol may remain visible as a market mover even when it is correctly rejected
from Fresh Rotation candidate admission, for example by
`CHANGE24_GT_10PCT`.

Rank-delta semantics are:

```text
OLD_RANK - NEW_RANK

positive = strengthened
negative = weakened
```

State labels are observational:

```text
NEW_GAINER / GAINER_ACCELERATING / GAINER_STABLE / GAINER_DECELERATING
NEW_LOSER  / LOSER_ACCELERATING  / LOSER_STABLE  / LOSER_DECELERATING
```

The telemetry contract is strict:

```text
decision_authority = NONE
execution_effect   = NONE
changes_admission  = false
changes_score      = false
ready_mutation     = false
strategy_mutation  = false
be_mutation        = false
```

Mover rank must not be fused into canonical discovery score, Lane, Strategy,
Profile, Entry, Qualification, READY, or BE execution without a separate
evidence/promotion change.


## Market Mover Rotation V2 — multi-window telemetry

V2 extends the observational mover board from 24h-only to independent rolling
windows:

```text
SPOT_V4_MARKET_MOVER_ROTATION_V2
schema_version = 2.0.0

1h
4h
24h
```

The 24h board continues to reuse the canonical Spot ticker snapshot already
consumed by Fresh Rotation. The 1h and 4h boards use Binance Spot public rolling
ticker statistics through bounded symbol batches.

Operational request shape:

```text
GET /api/v3/ticker
symbols = <=100 symbols/request
windowSize = 1h | 4h
type = FULL

~281 eligible symbols
=> 3 batches per short window
=> 6 rolling-window requests per refresh
```

Symbols are JSON-encoded with UTF-8 characters preserved. This is required for
valid Binance Spot symbols containing non-ASCII characters.

Each window has independent:

```text
gainer_rank_<window>
loser_rank_<window>
prior_gainer_rank_<window>
prior_loser_rank_<window>
gainer_rank_delta_<window>
loser_rank_delta_<window>
gainer_state_<window>
loser_state_<window>
```

V1 unqualified aliases such as `gainer_rank` remain mapped to the 24h window
for backward compatibility.

Short-window fetch failure is telemetry fail-open:

```text
1h/4h unavailable
-> record rolling_fetch_errors
-> expose incomplete mover window
-> keep 24h mover telemetry
-> do NOT change Fresh Rotation admission or score
-> do NOT block Unified BS / READY
```

The refresh owner pins both the Fresh Rotation scanner blob and the canonical
Binance public client blob. Source drift fails the refresh closed before a new
snapshot is accepted.

The authority boundary is unchanged:

```text
decision_authority = NONE
execution_effect   = NONE
changes_admission  = false
changes_score      = false
ready_mutation     = false
strategy_mutation  = false
be_mutation        = false
```


## Market Mover V2 forward evidence V1

Discovery Market Mover telemetry remains observational. A separate forward-only
research observer may freeze the exact Fresh Rotation Market Mover V2
provenance already attached to Unified Opportunity and compare later Canonical
BS outcomes.

The classification is made before any outcome source is read. The observer may
not change candidate admission, Fresh Rotation score, source union membership,
or opportunity identity.

Current pre-registered tags:

```text
EARLY_RANK_ACCELERATION:
  gainer_rank_1h <= 20
  AND gainer_state_1h in {NEW_GAINER, GAINER_ACCELERATING}
  AND change_1h_pct > 0

MATURE_GAINER:
  gainer_rank_24h <= 20
  AND gainer_state_24h = GAINER_STABLE

LOSER_RECOVERY:
  change_24h_pct < 0
  AND change_1h_pct > 0
  AND loser_rank_24h <= 50
  AND loser_rank_delta_24h < 0

WINDOW_ALIGNMENT:
  direct mapping from the frozen V2 window_alignment value
```

These tags are non-exclusive. They are research cohorts, not strategies,
profiles, entry rules, or READY gates.
