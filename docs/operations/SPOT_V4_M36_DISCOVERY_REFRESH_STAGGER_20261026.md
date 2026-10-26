# Spot V4 M36 — Discovery Refresh Stagger

Date: 2026-10-26

Status: PASS_COLLISION_REMOVED_CADENCE_TARGET_PARTIAL

## Objective

Reduce the remaining Unified BS heavy-cycle latency without adding a new service/timer, reducing the universe, weakening causal freshness, changing indicator/timeframe semantics, or increasing scanner concurrency.

## Observed failure mode

Pure Discovery and Fresh Rotation both had a 12-minute freshness threshold and were called serially before M08.

A representative sequence was:

    prior cycle:
      Pure age  11.545m -> fresh
      Fresh age 10.298m -> fresh

    collision cycle:
      Pure age  16.666m -> heavy refresh PASS
      Fresh age 18.779m -> heavy refresh attempt
      Fresh exchangeInfo UDS -> TimeoutError / FAIL_CLOSED

The collision cycle took 6m15.612s.

## Chosen repair

Do not parallelize the heavy scanners.

Instead, use the existing parent scheduler to phase-shift Fresh Rotation:

    Fresh normal max age = 12m

    if Pure PASS
       and Pure refreshed == false
       and 9m <= Pure age <= 12m:
           Fresh requested max age = 8m
    else:
           Fresh requested max age = 12m

A Fresh snapshot already <=8m is reused normally. An older Fresh snapshot refreshes one cycle early. This makes it unlikely that Fresh and Pure both become heavy on the same later cycle.

The temporary 8m threshold is stricter than the original 12m threshold. It never accepts older evidence.

Policy ID:
PURE_NEAR_STALE_REFRESH_FRESH_EARLY_V1

## Unchanged safety boundaries

- Pure workers = 12.
- Fresh workers = 14.
- Public broker MAX_ACTIVE = 16.
- No parallel Pure/Fresh scan.
- No new service, timer, socket or owner.
- No endpoint added.
- No universe reduction.
- No M19/M21/Primary-4/Telegram/PAPER/BE/LIVE mutation.

## Verification

Source QA:
73 PASS.

Controlled bootstrap:
- Fresh heavy refresh through existing wrapper only;
- 77s;
- age 12.641m -> 0.0046m;
- zero 429/418;
- max observed X-MBX-USED-WEIGHT-1M 2478.

First natural heavy Pure cycle after phase shift:
- Pure heavy PASS, age 16.714m -> near zero;
- Fresh PASS/SNAPSHOT_FRESH at age 2.774m;
- no serial Fresh heavy scan and no Fresh timeout;
- zero 429/418;
- max observed X-MBX-USED-WEIGHT-1M 2606;
- full wall 309.242s;
- M21 approximately 303.629s after cycle start.

Compared with the 375.612s collision cycle, wall time improved by 66.370s (~17.67%).

## Acceptance verdict

PASS for removal of the serial Pure+Fresh heavy-refresh collision.

PARTIAL for the business cadence objective because:
- M21 remains approximately 3.629s above the 300s target on the sampled heavy cycle;
- complete service remains approximately 9.242s above target.

Do not claim sub-five-minute heavy cadence yet.

## Next bounded cadence work

If cadence is continued, evaluate the remaining heavy Pure path separately. The current Pure scanner is 12 workers while the existing broker caps upstream active requests at 16. Any worker adjustment requires focused proof for:
- unchanged universe/coverage;
- no 429/418;
- bounded CPU/RAM;
- unchanged closed-candle semantics;
- natural stale-Pure cycle;
- M21 <300s, not merely full-service average.

Do not combine that experiment with M11, 1W or 1m changes.

## Git / runtime

Implementation PR #1693

Merge:
c31b8a8bdf504341c3d296050abce358ef0f744d

Runtime:
/opt/bottrade-spot/releases/c31b8a8bdf504341c3d296050abce358ef0f744d

Receipt:
/mnt/spot/research/ops_audit_receipts/root/m36_discovery_refresh_stagger_session_20261026.json

SHA256:
73b888975161d1cd5e544e644965380980ea9aed3a3a74cad50015db640096a9
