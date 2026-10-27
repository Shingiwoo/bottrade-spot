# M37 Sesi 8 — FAST activation preflight and discovery stagger repair (27 October 2026)

Status: **FAST_ACTIVATION_ABORTED_BEFORE_FLAG_CHANGE / DISCOVERY_COLLISION_ROOT_CAUSE_PROVEN / EXISTING_STAGGER_REPAIR**.

## FAST activation attempt

The intended S8 action was controlled DEV activation of FAST closed-1m only, with SWING 1W remaining OFF. G1B production governor is not a DEV observer dependency: the analyzer remains network-isolated and uses the existing public-market UDS broker. Production G1B attestation remains a separate hardening concern.

Before the FAST flag was changed, the currently running baseline Unified BS cycle exceeded the cadence safety envelope while both observer flags were still OFF. The activation transaction was terminated before mutation; its rollback trap restored/confirmed:
- FAST 1m = 0;
- SWING 1W = 0;
- timer active/enabled.

## Proven collision

Baseline cycle:
- start 2026-10-27T02:35:11Z;
- finish 2026-10-27T02:41:55Z;
- wall 404.232s;
- Result=success / exit0;
- FAST/SWING OFF.

The immediately previous cycle showed:
- Pure tracker age 7.198568m, refreshed=false;
- Fresh snapshot age 3.917535m, refreshed=false;
- stagger not requested because old Pure trigger started at 9m.

At the next cycle Pure age was already 12.245125m, so Pure performed a heavy refresh. By the time the serial Fresh check ran after the heavy Pure scan, Fresh age had advanced to 12.528221m and it also performed a heavy refresh. This recreates the exact Pure+Fresh serial collision that M36 intended to prevent.

Historical runtime evidence also contains a 6.983728m Pure age followed by 12.034810m at the next observed cycle, proving a 7m trigger would still be too late.

## Existing-component repair

No new service, timer, scanner, scheduler or owner.

Existing constants in `scripts/spot_v4_strategy_matrix_shadow_v1.py`:
- Pure pre-stagger trigger: 9.0m -> **5.5m**;
- proactive Fresh max age: 8.0m -> **3.0m**;
- policy receipt version: `PURE_PREHEAVY_REFRESH_FRESH_EARLY_V2`.

The normal Fresh max age remains 12m. The proactive threshold is stricter and never accepts older evidence. This shifts a Fresh heavy refresh into an earlier non-Pure-heavy cycle rather than allowing both heavy scans to serialize in the same cycle.

## Activation boundary

FAST 1m remains OFF until the repaired stagger is deployed and a natural cadence sample shows the collision is removed. SWING 1W remains OFF.

G1B production governor/attestation is explicitly **not** a blocker for this DEV public-market observer path; it remains a separate production-hardening HOLD.
