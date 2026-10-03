# Spot V4 — SONAR Evidence Lineage R1 Forward Boundary Repair

Status: **DEPLOYED / RUNTIME PASS / BOUNDARY REPAIR VERIFIED / S2 COLLECTING**  
Date: **2026-10-03**

## Problem

S2 V1 activated at:

```text
2026-10-03T01:42:42.887100Z
```

The first post-activation review returned:

```text
LINEAGE_COUNT = 0
```

A causal boundary review found a real forward-evidence blind spot.

Observed example:

```text
symbol                        = DYDXUSDT
episode_id                    = EE-af212173965f89c47bfe
bridge_first_seen_at          = 2026-10-03T01:42:40.431283Z
S2 activation                 = 2026-10-03T01:42:42.887100Z
internal_bridge_first_seen_at = 2026-10-03T01:44:45.093781Z
internal_peak_state           = BUILDING
```

The external/bridge episode began approximately 2.46 seconds before S2 activation, but internal SONAR detection occurred after activation.

S2 V1 admitted only episodes satisfying:

```text
bridge_first_seen_at >= activation_watermark
```

Therefore it incorrectly discarded valid post-activation internal SONAR evidence attached to a pre-existing external episode.

## Root cause

The S2 registration boundary used the episode creation clock as the only forward-evidence clock.

The Early Evidence Bridge already exposes a causal internal detection clock:

```text
internal_bridge_first_seen_at
```

This field is set when the bridge first observes `internal_detected_now` and is persisted thereafter.

Therefore the valid forward registration boundary is:

```text
BRIDGE_FIRST_SEEN_POST_ACTIVATION
OR
INTERNAL_BRIDGE_FIRST_SEEN_POST_ACTIVATION
```

while still rejecting purely historical episodes.

## Repair

S2 R1 registers a lineage when a qualifying SONAR state exists and either:

```text
A. bridge_first_seen_at >= activation_watermark

OR

B. internal_bridge_first_seen_at >= activation_watermark
```

The selected causal registration source is persisted as:

```text
registration_basis
registration_evidence_at
internal_bridge_first_seen_at
```

Possible registration bases:

```text
BRIDGE_FIRST_SEEN_POST_ACTIVATION
INTERNAL_BRIDGE_FIRST_SEEN_POST_ACTIVATION
```

If `registration_evidence_at > evaluated_at`, the episode is rejected as future evidence.

## Invariants preserved

```text
historical backfill              = FALSE
symbol-only join                 = FALSE
future evidence                  = REJECT
outcome evidence                 = REJECT
SONAR threshold mutation         = FALSE
Opportunity creation             = FALSE
Generation creation              = FALSE
Entry mutation                   = FALSE
Qualification mutation           = FALSE
READY mutation                   = FALSE
PAPER mutation                   = FALSE
Telegram mutation                = FALSE
BE mutation                      = FALSE
LIVE mutation                    = FALSE
automatic promotion              = FALSE
```

S3 is not implemented by this repair.

## Validation

Focused regression:

```text
53 / 53 PASS
py_compile PASS
git diff --check PASS
```

New tests prove:

1. a pre-activation external episode with post-activation internal SONAR detection is admitted;
2. an episode whose bridge and internal detection are both pre-activation remains rejected;
3. future internal registration evidence is rejected;
4. existing exact episode+symbol identity and binding tests remain green;
5. P1.5, Early Evidence Bridge, Forward Validation, and External Intelligence regressions remain green.

## Runtime acceptance

After exact merged-SHA deployment:

```text
runtime hash parity = PASS
runtime compile     = PASS
existing activation watermark preserved
DYDX forward-causal boundary episode becomes eligible if still present
no historical cohort reset
no scheduler change
no service restart
S2 sidecar smoke = PASS
```

The repair must not reset the S2 activation watermark.


## Runtime cutover closeout

Exact merged deployment:

```text
PR               = 690
DEPLOY_SHA       = 2983638a004c7f0b9d5ad2574643d0a93e98cc2d
RUNTIME_HASH     = fe75a38ab92d7def6ae9cda9ccca83aa4fc641dd068c46c2f7bc26af97038c5a
RUNTIME_HASH_PARITY = PASS
RUNTIME_OWNER    = root:root
RUNTIME_MODE     = 0644
SERVICE_RESTART  = NO
NEW_SCHEDULER    = NO
```

The original S2 activation watermark was preserved exactly:

```text
2026-10-03T01:42:42.887100Z
```

Post-deploy manual sidecar smoke:

```text
Early Evidence Bridge             = PASS
Early Evidence Forward Validation = PASS
P1.5 Conversion Attribution       = PASS
S2 Evidence Lineage               = PASS
```

The previously missed DYDX boundary episode is now admitted:

```text
symbol                        = DYDXUSDT
episode_id                    = EE-af212173965f89c47bfe
registration_basis            = INTERNAL_BRIDGE_FIRST_SEEN_POST_ACTIVATION
registration_evidence_at      = 2026-10-03T01:44:45.093781Z
bridge_first_seen_at          = 2026-10-03T01:42:40.431283Z
internal_bridge_first_seen_at = 2026-10-03T01:44:45.093781Z
current_sonar_state           = NORMAL
current_opportunity_id        = null
current_generation_id         = null
```

The lineage registered because the internal SONAR evidence is post-activation, not because historical bridge evidence was backfilled.

Current S2 state after R1:

```text
LINEAGE_COUNT              = 1
CURRENT_OPPORTUNITY_BOUND  = 0
CURRENT_GENERATION_BOUND   = 0
OPPORTUNITY_REBINDS        = 0
GENERATION_REBINDS         = 0
VERDICT                    = COLLECT_FORWARD_LINEAGE_EVIDENCE
```

Runtime safeguards remained unchanged:

```text
MARKET_REQUEST       = FALSE
AUTOMATIC_PROMOTION  = FALSE
READY_MUTATION       = FALSE
PAPER_MUTATION       = FALSE
TELEGRAM_MUTATION    = FALSE
BE_MUTATION          = FALSE
LIVE_ORDER_CHANGE    = FALSE
```

Canonical receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_S2_R1_FORWARD_BOUNDARY-2983638a-20261003T020333Z/deploy.receipt.txt
```

Final R1 status:

```text
S2_R1_FORWARD_BOUNDARY = PASS
S2_STATUS              = DEPLOYED_COLLECTING
S3_STATUS              = NOT_STARTED
```
