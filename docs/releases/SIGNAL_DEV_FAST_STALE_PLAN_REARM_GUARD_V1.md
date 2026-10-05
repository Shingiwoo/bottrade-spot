# Signal Dev FAST Stale-Plan Rearm Guard V1
**Date:** 2026-10-05
**Status:** ACTIVE_DEPLOYED_VALIDATED
**Scope:** Canonical READY -> Signal Dev PAPER FAST admission only
## Incident
Signal Dev could admit a historical immutable FAST Canonical READY plan when a later, fresh Sonar decision and a newly active FAST-strength episode appeared for the same symbol. The previous binding string contained READY generation + current FAST-strength episode + current Sonar decision, but it did not prove that the current strength episode already existed when the READY plan was frozen.
Observed production-shaped example:
- ACEUSDT READY: 2026-09-28T04:03:56Z
- Signal Dev admitted: 2026-10-05T04:50:48Z
- READY age at admission: ~168.8h
- current FAST-strength episode and Sonar decision were fresh at admission
- old immutable entry/SL/TP geometry was reused
This violates the current-entry contract in SOP-ANALISIS-CRYPTO-v2.1: historical READY is evidence, not automatic current entry authority; a stale plan must be refreshed from current evidence rather than moved/reused.
## Root cause
`evaluate_fast_admission()` verified:
1. fresh Sonar evaluation;
2. current FAST-strength episode ID;
3. matching Sonar/FAST-strength episode ID;
4. current flow and RS;
5. current execution geometry.
It did **not** verify the causal ordering:
```text
FAST-strength episode_started_at <= canonical READY ready_at
```
Therefore a newer market episode could re-arm an older immutable READY generation by symbol.
## Guard V1
For FAST rows in enforced PAPER admission:
```text
current FAST-strength episode exists
        ↓
episode_started_at available
        ↓
episode_started_at <= READY ready_at
        ↓
existing Sonar / flow / RS / stage / geometry gates
        ↓
admission may continue
```
If:
```text
episode_started_at > READY ready_at
```
then admission fails closed with:
```text
FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN
```
If episode-start provenance is missing, it fails closed with:
```text
FAST_STRENGTH_EPISODE_STARTED_AT_MISSING
```
## Why this is not a global timeout
No fixed 1h/24h/72h plan expiry is introduced. A READY plan is rejected when it belongs to an earlier causal episode, not merely because its wall-clock age is large. This preserves persistent-setup semantics while preventing a new episode from resurrecting stale geometry.
## Non-regression boundaries
Unchanged:
- Canonical READY producer and immutable plan contents
- MEDIUM/SWING admission
- entry/SL/TP values
- execution-geometry thresholds
- Signal Dev Telegram presentation
- PAPER lifecycle settlement
- BE
- LIVE orders
## Regression
Added deterministic cases:
1. READY frozen 7 days earlier + new FAST-strength episode + fresh actionable Sonar -> **SUPPRESSED**.
2. Current FAST-strength episode without `episode_started_at` -> **FAIL CLOSED**.
3. Same causal episode (episode started before READY) remains eligible subject to all existing gates.
## Production deployment acceptance

Implementation PR: **#829**

Exact merge SHA:

```text
baa10f0f68f8a381c41dcc38fc3d33660cd174e1
```

Deployment:

```text
deployed_at        = 2026-10-05T07:35:29.306459Z
runtime_hash       = 55300d3156bde44a9dfc48e94d2e2cb6ba57765bded63fa26781a3c56fe1ec92
runtime_hash_parity= PASS
py_compile         = PASS
service_restart    = NO
root_required      = NO
```

Receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_signal_dev_paper_v1/deployments/FAST_STALE_REARM_GUARD_V1-baa10f0f-20261005T073528Z/deploy.receipt.json
```

Pre-deploy validation after rebase to current main:

```text
FAST admission targeted = 25/25 PASS
Signal Dev targeted     = 22/22 PASS
py_compile              = PASS
git diff --check        = PASS
FAST ingress coverage   = 9/9 episode_started_at present
```

First natural scheduler cycle after cutover:

```text
evaluated_at       = 2026-10-05T07:35:46.258206Z
status             = PASS_WITH_BLOCKED_ROWS
admitted_count     = 0
trigger_only_count = 0
lifecycle_errors   = 0
new_guard_rejects  = 18
```

The 18 blocked rows were historical FAST READY generations whose READY timestamp preceded the currently active FAST-strength episode. Examples included ENA, PARTI, MOVR, TST, and LA. Existing independent gate reasons were preserved; the new causal reason is additive and prevents those old plans from becoming admissible later if current Sonar/flow state improves.

Timer enablement remained present through the existing `timers.target.wants` symlink. The post-cutover natural cycle proves the timer fired without a service restart.

Final boundaries remain unchanged: Canonical READY is immutable, MEDIUM/SWING behavior is unchanged, Telegram presentation is unchanged, BE is unchanged, and LIVE-order behavior is unchanged.