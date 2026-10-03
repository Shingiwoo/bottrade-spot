# Spot V4 — SONAR Evidence Lineage R1 Forward Boundary Repair

Status: **SOURCE COMPLETE / PREDEPLOY VALIDATION PASS / RUNTIME CUTOVER PENDING**  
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
