## 2026-10-25 — Fresh Rotation worker-14 production acceptance

The S8-only bounded worker policy from PR #1624
(`a17aa759be3bd48733fe149a91f225ef84281d39`) is production verified.

The scanner source remains unchanged and the protected S8 wrapper invokes the
existing scanner with:

```text
--workers 14
```

while non-S8/default scanner behavior remains 12 workers.

Controlled full-path benchmark evidence:

```text
worker 12 = 159.557s
worker 14 = 130.647s
reduction = 18.12%
speedup   = 1.221x
```

Natural production validation on a genuinely stale Fresh snapshot completed in
**116.397s** with returncode 0 and refresh status PASS. Core discovery counts
remained aligned with the benchmark:

```text
Stage-1 selected   = 247
Stage-1 qualified  = 214
Stage-2 selected   = 90
final candidates   = 38
Top-10             = 10
```

The exact Fresh window emitted 963 public-market sender receipts: 961 HTTP 200
and two HTTP 400 TICKER responses, with no HTTP 429/418. The same two TICKER
400 responses were present under both benchmark worker settings, so they are not
a worker-14 regression. Public-market broker capacity remains 16 active requests
and shared client pacing remains 18 requests/s.

Scanner/client blobs are unchanged. No discovery threshold, score, ranking,
Market Mover semantic, TTL, candidate authority, READY, PAPER, Telegram,
BE/LIVE or order behavior changed.

The complete controlled Unified BS cycle still required about **541 seconds
(9m01s)**, so this repair closes Fresh Rotation runtime only. End-to-end cadence
and cross-stage market-data reuse remain separate ONE-FIX scopes.

## 2026-10-25 — Fresh Rotation S8 bounded worker candidate

S8 Fresh Rotation may use an explicit **14 scanner workers** while preserving
the scanner's legacy/default **12-worker** behavior outside S8.

This is runtime-only bounded concurrency. It does not change:

```text
crypto-only universe
Stage-1 universe/admission
Stage-2 capacity/admission
Early Expansion rules
score/ranking
Top-10 semantics
Market Mover semantics
refresh TTL
READY / PAPER / Telegram / BE / LIVE authority
Binance request pacing
public-market broker capacity
```

Controlled exact-release full-path evidence:

```text
workers 12 = 159.557s
workers 14 = 130.647s
reduction  = 18.12%
speedup    = 1.221x

Stage-1 selected   247 / 247
Stage-1 qualified  214 / 214
Stage-2 selected    90 / 90
final candidates    38 / 38
Top-10               10 / 10
HTTP 429/418          0 / 0
```

The existing broker remains bounded at 16 active requests and the shared client
remains paced at 18 requests/s. Cross-stage kline reuse/dedup is explicitly
outside this change.

## 2026-10-25 — S8 worker-12 production acceptance

The S8-only 12-worker Pure Discovery policy from PR #1622
(`3ef31a6c6a414966264b17baa3233211632a9f2f`) is production verified.

A natural stale-tracker refresh used the unchanged command contract:

```text
--max-symbols 400
--workers 12
--revalidation-workers 6
```

and completed in **276.850 seconds**. The latest 20 pre-repair production full
scans had median **379.2s**, so the observed production comparison is a
**26.99% reduction** in Pure Discovery wall-clock time.

Coverage remained full for the current lane union: market eligible 417,
union selected/completed **397/397**, `main_core_truncated=0`, and
revalidation **13/13**. Pure Discovery source parity and stage receipt both
passed.

During the exact full-scan window the existing public-market broker emitted
1,852 sender receipts, all HTTP 200; no HTTP 429/418 occurred. The configured
18 request/s client pace, 6 revalidation workers and broker 16-active-request
ceiling remain unchanged.

This acceptance is runtime-only. The complete controlled Unified BS cycle was
still about 9m41s, so the 5-minute end-to-end cadence is **not** considered
repaired by this change. Fresh Rotation and cross-stage market-data work remain
separate ONE-FIX scopes.

## 2026-10-24 — S8 Pure Discovery bounded worker runtime policy

The S8 Unified BS native discovery owner may use **12 symbol workers** for its
existing full-market scan. The legacy/non-S8 discovery default remains **8**.

This is a runtime-only concurrency calibration. It does not change the crypto
universe, the 400-symbol cap, Pump/Main admission, indicator or strategy rules,
candidate ranking, revalidation semantics, or any downstream authority.

Safety boundaries remain unchanged:

```text
S8 discovery workers        = 12
legacy discovery workers    = 8
Binance client request cap  = 18 requests/second
revalidation workers        = 6
public-market broker cap    = 16 active requests
```

The change was selected from a controlled S8 broker benchmark using one fixed
`as_of`: 40 symbols × 1D/4H/1H/15M completed in 30.882s with 8 workers and
23.964s with 12 workers, with zero request errors and no HTTP 429/418. The
worker increase therefore uses existing broker headroom without increasing the
configured request-rate cap.

# Discovery Contract

OWNER: `V4 native discovery`

VERSION: **1.4.0**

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


## Early Spot Expansion V1

Fresh Rotation owns an additional Spot-only discovery path:

```text
EARLY_SPOT_EXPANSION_CANDIDATE
  -> EARLY_HYPER_WATCH
  -> HYPER_ARMED
```

This path detects pre-expansion Spot behavior that can be hidden by the standard
Fresh Rotation D1/7D/absolute-liquidity prefilters. It is a Discovery contract
change only; it does not grant READY or execution authority.

Initial causal requirements:

```text
24H return                     = -8% .. +10%
15M EMA stack                  = EMA13 > EMA21 > EMA50
base/compression               = >=12 closed 15M bars (~3h)
base range                     <=6%
closed 15M local breakout      = required
breakout quote-volume          >=3.0x prior 20-bar 15M mean
RS 1H vs BTC                   >=+1.5 percentage points
room to nearest prior 4H high  >=4%, or no overhead 4H high
```

The early path uses a discovery-only absolute 24H quote-volume floor of
`100,000 USDT`. This is a resource/noise bound, not execution-liquidity
approval. Canonical liquidity/executability remains downstream-owned.

Upgrade to `HYPER_ARMED` requires:

```text
2..4 closed 15M bars since breakout
AND all closes retain breakout resistance
AND post-breakout quote-volume average >=2.0x pre-breakout baseline
AND no closed candle loses its contemporaneous EMA13
AND (
  BTC 1H return >= -1.5%
  OR RS 1H vs BTC >= +3.0pp
)
```

Futures data is explicitly optional:

```text
FUTURES_DATA = UNAVAILABLE
-> DO NOT REJECT
-> confirmation_path = SPOT_ONLY
```

No Futures endpoint is called by this detector. The path uses causal, closed
Binance Spot 15M candles and fetches 4H supply context only after the 15M
precursor qualifies.

Output is persisted separately from standard Fresh Rotation Top-10:

```text
early_spot_expansion_candidates[]
```

Unified Opportunity consumes this array under the existing `FRESH_ROTATION`
source identity. An early-only row may enter the opportunity union without being
marked `fresh_rotation_top10=true`.

The path may change Discovery admission. It may not change Lane, Strategy,
Profile, Entry, Target/Exit, Canonical READY, PAPER execution, Telegram
authority, BE, or live orders.
