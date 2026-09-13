# Spot V4 Forward Latency Fast-Path V1.2 — Post-Deploy Evidence

Date: 2026-09-13 UTC

## Scope

This document records the controlled deployment and first post-deploy evidence for the Spot V4 Forward Latency Fast-Path V1.2 shared-lock hotfix.

This is **research/shadow only**. It does not grant canonical READY authority and does not alter paper or live order execution.

## Exact deployment provenance

- Hotfix merge/deploy SHA: `6a3729ead1c68c8941e7ae75e009e30981d1cda6`
- Runtime root: `/home/coin_screener_v4_0_0_rc1_1`
- Runtime runner: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_forward_latency_fastpath_v1_1/runner.py`
- Activation watermark preserved: `2026-09-12T22:25:50Z`
- Deployment receipt: `/mnt/spot/research/deployments/SPOT-V4-FORWARD-LATENCY-FASTPATH-V1_2-LOCK-HOTFIX-20260913T065046Z/deploy.receipt.txt`

Verified runtime parity:

- source SHA-256: `920e85396cae643dc796bbb75122cd4c244492aa4f46c19c06961a6640dce1ff`
- runtime SHA-256: `920e85396cae643dc796bbb75122cd4c244492aa4f46c19c06961a6640dce1ff`
- self-test SHA-256: `10c9828323f244062135239e1bf7b62efe7e9944f34d5a20ec6732d05925cf87`
- source/runtime parity: `PASS`
- self-test: `15/15 PASS`
- real-host lock probe: `PASS`
- controlled service cycle: `PASS_FASTPATH_CHAIN`
- timer: `active` and `enabled`
- one-shot service after completion: `inactive` (expected)

## Shared lock repair result

The V1.2 repair successfully coordinated with the pre-existing host lock inodes:

- `/tmp/spot-v4-strategy-matrix-promotion-arbitrator-v2.lock` → `EXISTING_READ_ONLY`
- `/tmp/spot-v4-strategy-owner-native-provenance-v1-1.lock` → `EXISTING_READ_ONLY`
- `/tmp/spot-v4-causal-provenance-gate-v1-1.lock` → `EXISTING_READ_ONLY`

The prior root-vs-`sentinelx` sticky-`/tmp` `fs.protected_regular=2` open failure is therefore resolved without changing the canonical lock paths.

## Controlled retry cohort

The deployment installer cleared retry markers only for the known prior Fast-Path `FAIL_P2` lock-open failure. Fourteen post-watermark detection IDs were eligible for one controlled retry attempt.

Thirteen obtained or already had canonical Early Entry registrations and were marked processed by the successful chain. One detection, `DET-97ee7d027d493bbcf6d47fa6` (`IOTXUSDT`), did not have a canonical Early Entry registration and therefore was not marked processed.

This was **not historical backfill**: the Fast-Path activation watermark remained unchanged and all retried detections were post-watermark detections that had previously been held by the operational lock failure.

## Current active P2/P3 routes after the controlled cycle

At `2026-09-13T06:50:59Z`, Strategy Matrix/P2 had three active routes:

### MANAUSDT

- detection: `DET-61b84cf6e9010eccb36ef4c1`
- first discovered: `2026-09-13T06:32:32.794516Z`
- primary cell: `MEDIUM_MOMENTUM`
- P2 promotable: `true`
- P3 state: `WAIT_NATIVE_PROVENANCE`
- native owner state: `WAIT_15M_CHOCH`

### ZILUSDT

- detection: `DET-3e9718604d9615eaec47d5be`
- first discovered: `2026-09-13T04:17:27.509708Z`
- primary cell: `FAST_MOMENTUM`
- P2 promotable: `true`
- P3 state: `WAIT_NATIVE_PROVENANCE`
- native owner state: `WAIT_15M_CHOCH`

### LAZIOUSDT

- detection: `DET-502ed89a5eabce8755ad133f`
- first discovered: `2026-09-13T04:02:28.283449Z`
- matched cell: `MEDIUM_PULLBACK`
- registry status for `MEDIUM_PULLBACK`: `VALIDATION`
- P2 promotable: `false`
- P3 state: `BLOCKED_BY_P2_ARBITRATION`
- P2 reason: `NO_PROMOTION_CANDIDATE_CELL_MATCHED`

These states confirm the lock hotfix restored transport through P2/Owner/P3 without relaxing the promotion registry or causal gates.

## P4 / MTF status

After the controlled cycle:

- P3/P4 intake route count: `3`
- P4 intake accepted: `0`
- P4 reviewable: `0`
- MANA and ZIL remain upstream blocked by `WAIT_NATIVE_PROVENANCE`
- LAZIO remains upstream blocked by P2 arbitration

The older entry-timing paired cohort independently progressed to:

- pair total: `14`
- pair complete: `9`
- pair pending: `5`
- factual +4% rate on complete pairs: `55.5556%`
- alternative +4% rate on complete pairs: `66.6667%`
- uplift: `+11.1111 pp`
- median long-entry improvement: `1.415142%`
- median timing lead: `3000.001 s`
- acceptance status: `WAIT_SAMPLE`
- descriptive minimum complete pairs: `10`
- reviewable count: `0`

Therefore this evidence is not sufficient for promotion.

## Publication-lag telemetry caveat discovered during retry validation

The Fast-Path state currently stores `source_publication_lag_seconds` as:

`current scheduler snapshot observed_at - first_discovered_at`.

For a retry batch, that value represents **retry age**, not first-publication latency. It must not be interpreted as the producer's original publication delay.

The append-only scheduler ledger gives the actual first scheduler publication delay for the currently relevant samples:

- ASTRUSDT: `164.747591 s`
- LAZIOUSDT: `164.631424 s`
- ZILUSDT: `168.551375 s`
- MANAUSDT: `163.574339 s`

Across the thirteen canonically processed retry detections, first-publication delay was approximately `155–183 s`.

This is a telemetry semantics issue only. No strategy, causal, room, anti-chase, READY, paper execution, Telegram, or live-order rule is changed by this observation.

## Safety invariants verified

- activation watermark changed: `NO`
- historical backfill: `NO`
- promotion registry mutation: `NO`
- P3 causal rule change: `NO`
- READY mutation: `NO`
- paper execution mutation: `NO`
- Telegram mutation: `NO`
- LIVE order change: `NO`
- execution effect: `NONE`

## Operational conclusion

The V1.2 shared-lock hotfix is operationally successful. The next evidence bottleneck is no longer the `/tmp` shared-lock failure; it is native causal completion for promotable routes, currently represented by MANAUSDT and ZILUSDT waiting for a post-registration closed 15M CHoCH/BOS sequence and native refinement.

The retry telemetry field `source_publication_lag_seconds` should be treated as non-authoritative for retry cycles until first-publication semantics are explicitly preserved in a future telemetry-only correction.