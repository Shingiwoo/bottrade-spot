# M37 Sesi 8 — FAST activation preflight and discovery stagger repair (27 October 2026)

Status: **STAGGER_V2_DEPLOYED / FIRST_NATURAL_PHASE_SHIFT_PASS / FAST_NOT_ACTIVATED / WAIT_NATURAL_HEAVY_PURE_EVIDENCE**.

## FAST activation preflight

The intended action was controlled DEV activation of FAST closed-1m while SWING 1W remained OFF. G1B production governor is not a DEV observer dependency: the analyzer remains network-isolated and uses the existing public-market UDS broker. Production G1B attestation remains a separate hardening concern.

Before the FAST flag changed, a baseline Unified BS cycle with both observer flags OFF exceeded the prior cadence envelope:
- start 2026-10-27T02:35:11Z;
- finish 2026-10-27T02:41:55Z;
- wall **404.232s**;
- Result=success / exit0.

The activation transaction was terminated before mutation. Its rollback confirmed FAST=0, SWING=0 and timer active/enabled.

## Root cause

The immediately previous cycle had:
- Pure tracker age 7.198568m, refreshed=false;
- Fresh snapshot age 3.917535m, refreshed=false;
- old stagger not requested because its Pure trigger began at 9m.

At the next cycle Pure was already 12.245125m and refreshed heavy. By the time serial Fresh ran after Pure, Fresh age had grown to 12.528221m and also refreshed heavy. Historical evidence also showed 6.983728m -> 12.034810m across adjacent cycles, proving a 7m trigger can be skipped.

## Existing-component repair

PR #1709 merged as `8e5ad3e782005fdac351fb6912be377aabf8eb12`.

Inside the existing Unified BS parent only:
- pre-stagger trigger: 9.0m -> **5.5m**;
- proactive Fresh max-age: 8.0m -> **3.0m**;
- normal Fresh max-age stays 12m;
- policy receipt: `PURE_PREHEAVY_REFRESH_FRESH_EARLY_V2`.

No new service, timer, scanner, scheduler, state owner or trading authority. Freshness becomes stricter, never looser.

Source acceptance:
- **120/120 PASS**;
- canonical governance PASS;
- documentation-sync PASS;
- exact merged SHA QA PASS.

Deployment:
- active BS release: `8e5ad3e782005fdac351fb6912be377aabf8eb12`;
- rollback target: `0fbe6f5e19e4ea983833e40c9e4504fa4413578c`;
- rollback receipt: `/opt/bottrade-spot/rollback/m37-s8-stagger-8e5ad3e7-20261027T024911Z`;
- FAST=0, SWING=0.

## First natural V2 phase-shift evidence

Natural exact-release cycle:
- process seen 2026-10-27T02:50:02Z;
- finish 2026-10-27T02:53:10Z;
- Result=success / ExecMainStatus=0;
- wall about **188s**.

Pure:
- age before 11.244274m;
- refreshed=false / TRACKER_FRESH.

Fresh:
- policy `PURE_PREHEAVY_REFRESH_FRESH_EARLY_V2`;
- proactive_refresh_requested=true;
- requested_max_age_minutes=3.0;
- snapshot age 10.081040m -> 0.005121m;
- refresh PASS.

Canonical safety:
- M19 70 contexts, no conditional observer field because flags OFF;
- M21 3 canonical READY, live_order_change=false;
- Web FRESH / decision_authority NONE;
- PAPER continued naturally at the sampled post-cycle state: 5 active signals, 2 active positions, 104 terminal; no reset.

This proves the pre-heavy phase shift executed as designed.

## Remaining acceptance

Do not enable FAST yet. One natural cycle where Pure actually becomes heavy must confirm that the just-refreshed Fresh snapshot remains fresh and does not perform another heavy refresh in the same cycle.

Current status:
`WAIT_NATURAL_EVIDENCE_HEAVY_PURE`.

Once that passes, FAST 1m controlled DEV activation can resume. SWING 1W remains OFF until FAST acceptance passes.

G1B production attestation/governor is explicitly not a blocker for this DEV observer path.
