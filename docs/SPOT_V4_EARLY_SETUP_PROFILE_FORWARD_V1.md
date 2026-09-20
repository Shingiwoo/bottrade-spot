# Spot V4 — Early Setup/Profile Forward V1

Status: **FORWARD RESEARCH FEATURE FREEZE / NO CANONICAL PROMOTION**

Date: 2026-09-20

## 1. Purpose

This wave implements the next evidence step after:

- `SPOT_V4_ZIGZAG_FULL_PLAN_REPLAY_V1`;
- `SPOT_V4_CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3`.

The historical evidence established two constraints:

1. causal alternating HH/HL structure has useful early-entry timing value;
2. BOS ordering, generic retest, RSI/relative-strength style momentum context,
   and other universal confirmations are not sufficient as a standalone READY
   selector.

The missing artifact was an immutable feature snapshot **at the early structural
candidate itself**, before outcomes are known.

V1 therefore freezes:

```text
initial detection episode
→ causal 5M alternating HH → HL
→ later closed 5M break/reclaim above that HH
→ causal 15M HH + HL still supportive
→ next 5M open = research candidate entry
→ candidate-time Strategy Matrix hypotheses
→ candidate-time Initial Detection Elliott profile axis
→ candidate-time S/R diagnostics
→ structural invalidation + risk + new TP1
```

V1 does not emit READY.

## 2. Ownership

```text
Discovery / Opportunity
  existing owners remain unchanged

Early Setup/Profile Forward V1
  research observer only
  consumes current tracker observations
  freezes point-in-time evidence

Entry / Qualification / READY
  existing canonical owners remain unchanged

Telegram
  unchanged

Bottrade-execute
  unchanged
```

The observer is invoked fail-open from the existing RC1.1 paper wrapper. It
does not add a service or timer.

## 3. Candidate contract

### 3.1 5M execution refinement

The existing core SMC primitive is used:

```text
smc.alternating_swing_chain(left=2, right=2)
```

The candidate requires:

```text
confirmed 5M HH
→ confirmed 5M HL
→ first later CLOSED 5M candle close > prior HH
```

Both pivots carry `confirmed_at`; an unconfirmed tail pivot is unavailable.

### 3.2 15M primary structure

At the 5M break timestamp, the 15M frame is truncated to already-closed
candles and evaluated with:

```text
smc.alternating_swing_chain(left=3, right=2)
```

The latest confirmed 15M high and low must be:

```text
HH + HL
```

This preserves the research contract:

```text
15M = primary structure
5M  = execution refinement
```

for the early FAST/MEDIUM candidate path.

### 3.3 Candidate entry

After the break candle is closed:

```text
candidate entry = next 5M bar open
```

The observer may read the open of the current 5M bar after that bar has opened,
but all classification features remain cut at the already-closed break candle.

## 4. Full-plan research geometry

The candidate is not scored against the old plan.

```text
entry = next 5M open after break
invalid = confirmed 5M HL - 0.10% research buffer
risk = (entry - invalid) / entry
TP1 distance = max(4%, 2R)
TP1 = entry * (1 + TP1 distance)
```

The prior replay found structural-risk control directionally useful, so V1 also
freezes:

```text
research_risk_cap_pct = 3.0%
research_risk_cap_pass
```

This field is research evidence only; it does not gate canonical READY.

## 5. Candidate-time classification axes

V1 does not invent a new promoted Profile taxonomy.

It freezes existing classifiers/facts:

### Strategy hypothesis

```text
SPOT_V4_STRATEGY_MATRIX_SHADOW_V1
```

Output:

```text
matched_cells
matched_lanes
matched_strategy_families
```

These remain research hypotheses, not Strategy authority.

### Early structural profile

```text
SPOT_V4_INITIAL_DETECTION_ELLIOTT_WAVE_PROFILE_V1
```

Output includes:

```text
stage
structure_profile
reason
raw point-in-time geometry
```

This keeps the existing stages such as:

```text
EW_PRE_RECLAIM
EW_W1_RECLAIM
EW_W2_FIB_0383
EW_W2_FIB_0500
EW_W2_DEEP
EW_W3_CANDIDATE
EW_INVALID
EW_NO_SETUP
```

and the existing structural profiles such as `BULLISH_FLIP_HH_HL` without
promoting them to Profile authority.

## 6. Fresh S/R evidence

The candidate-time closed 5M and 15M frames are passed through the existing
point-in-time zone engine.

Frozen diagnostics include:

```text
nearest support
support maturity
nearest resistance
inside active resistance
nearest resistance room
room gate
```

The observer does not reuse a stale PQR room snapshot.

## 7. Binance contract verification

Before implementation, the current Binance Spot REST documentation was
reviewed for:

```text
GET /api/v3/klines
```

The current documentation confirms:

- 5m and 15m are supported intervals;
- `endTime` is interpreted in UTC;
- `limit` supports up to 1000 rows;
- response field [0] is open time;
- response field [6] is close time;
- response field [7] is quote-asset volume;
- request weight is currently 2.

V1 sends `endTime=observed_at_ms-1` and additionally enforces local causal
cutoffs. Classification uses only candles already closed by the relevant
decision timestamp.

Official reference reviewed:

```text
https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
Kline/Candlestick data
```

## 8. Forward-only state contract

Output root:

```text
<runtime>/research/spot_v4_early_setup_profile_forward_v1/
  state.json
  latest_summary.json
  registrations/
    ESP-*.json
```

First invocation:

```text
ACTIVATED_NO_BACKFILL
cutover_at = activation timestamp
```

Only initial-detection episodes with:

```text
first_discovered_at > cutover_at
```

are eligible.

Once a candidate is frozen, its registration is immutable and is not rewritten.

At freeze time:

```text
selection_uses_outcome = false
outcome_fields_frozen = false
outcome key = absent
```

Outcome settlement is deliberately deferred to a later independent step.

## 9. Runtime budget

No new service/timer is introduced.

The observer is called fail-open by the existing RC1.1 paper wrapper and has
an internal cadence guard.

Defaults:

```text
minimum cadence = 240 seconds
max symbols scanned per cycle = 6
5M limit = 300
15M limit = 180
```

A failure in this observer must never block the paper owner.

## 10. Validation

Branch implementation was validated with the runtime Python environment using:

```text
python -m py_compile
deterministic assertion harness
git diff --check
```

The assertion harness covered:

- full-plan target recomputation from the candidate entry;
- current/open 5M bar availability vs closed-candle classification;
- 5M HH→HL→break;
- required 15M HH+HL support;
- no-backfill activation;
- mutation contract.

Result:

```text
ASSERTION_HARNESS=PASS
GIT_DIFF_CHECK=PASS
```

The host test environment does not currently include `pytest`, so no package
was installed merely to run the test suite. The repository includes the pytest
unit test for normal CI.

## 11. Change-control declaration

```text
CHANGE_ID=SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1
PLAN=FORWARD_CAUSAL_EARLY_SETUP_FEATURE_FREEZE
SECTOR_OWNER=PROFILE_RESEARCH + ENTRY_RESEARCH
CHANGE_TYPE=MINOR_RESEARCH_CAPABILITY
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=research observer + RC1.1 fail-open orchestration
INDIRECTLY_AFFECTED=none
EXPLICITLY_UNCHANGED=Discovery, Opportunity, Lane, Strategy authority, Profile authority, Entry authority, Qualification, READY, Target, Exit, Telegram, BE
INPUT_CONTRACT_CHANGE=NO_CANONICAL_CHANGE
OUTPUT_CONTRACT_CHANGE=NEW_RESEARCH_REGISTRATION_SCHEMA
SCHEMA_VERSION_BEFORE=NONE
SCHEMA_VERSION_AFTER=1.0.0
RESEARCH_EVIDENCE=ZIGZAG_FULL_PLAN_V1 + CONTINUATION_CHARACTER_V3
HOLDOUT=PENDING
FORWARD_VALIDATION=STARTED_ONLY_AFTER_DEPLOYMENT
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=PRE_DEPLOY_RUNTIME_HASHES
DEPLOY_SHA=PENDING
RUNTIME_PARITY=PENDING
DOCUMENTATION_UPDATED=YES
```

## 12. Promotion boundary

No historical result from prior ZigZag tuning is a promotion gate for this new
forward cohort.

The next legal sequence is:

```text
forward registrations
→ independent outcome settlement
→ profile/strategy stratification
→ chronological holdout / natural forward evidence
→ only then promotion review
```

Until that sequence completes:

```text
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PROFILE_AUTHORITY_MUTATION=NO
TARGET_AUTHORITY_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
NEW_SERVICE=NO
NEW_TIMER=NO
```


## 13. Active canary entrypoint wiring correction — 2026-09-20

Post-merge runtime inspection showed that the active five-minute paper cron
enters through:

```text
scripts/spot_v4_paper_rearm_rc1_1_canary_v1.py
```

rather than calling `RC11.main()` directly.

The initial V1 wiring in `spot_v4_paper_rearm_rc1_1.py` therefore had correct
fail-open semantics but was not on the active cron path.

The active canary wrapper is now also wired to call:

```text
RC11.EARLY_SETUP_PROFILE.observe_from_tracker(...)
```

before the existing initial-detection observer, under an independent
`try/except` fail-open boundary.

This correction does not alter:

```text
strategy math
qualification math
READY
Telegram delivery
BE
live orders
service/timer count
```

Runtime deployment must include the canary file in addition to the observer
module and RC1.1 wrapper, followed by exact SHA/hash parity and natural
activation evidence.


## 14. Superseded before cohort admission — 2026-09-20

V1 is superseded by `SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1_1` before any
candidate registration was admitted.

Reason:

```text
V1 could select an earlier break from a ZigZag chain built at a later
observed_at timestamp.
```

Individual pivots were confirmed, but later same-side pivot filtering could
still alter the retained chain. V1.1 reconstructs the chain on the exact frame
prefix ending at each candidate break and rejects stale next-open fills.

V1 registration count at supersession:

```text
0
```

The V1 state directory is retained as audit evidence only. Forward evidence
must use the clean V1.1 namespace.
