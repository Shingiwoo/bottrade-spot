# Spot V4 — TP1 / Resistance Room Decoupling V1 Deployment Verification

Date: 2026-09-15

Status: `DEPLOYED / CONTROLLED CHAIN PASS / AUTONOMOUS CHAIN PASS`

## Source provenance

- Source PR: `#87`
- Merge SHA / deployed SHA: `c69897c7775f3c4a1716b27ade8b9dc011bc7d48`
- Previous runtime baseline SHA: `42b46a047122bdada784cf960ada283925a6a4a9`
- Runtime: `/home/coin_screener_v4_0_0_rc1_1`
- Execution mode remains PAPER/research only.
- BE is unchanged.
- LIVE execution remains hard-blocked.

## Policy deployed

```text
TP1_MIN_DISTANCE_PCT = 4
RESISTANCE_ROOM_MIN_4PCT = REMOVED
ROOM_DISTANCE_ROLE = OBSERVATIONAL_CONTEXT
INSIDE_ACTIVE_RESISTANCE = HARD_BLOCK
RR / RISK / STRUCTURAL_INVALIDATION / ANTI_CHASE = UNCHANGED
```

The hard 4% requirement applies to TP1 distance from entry. Distance from entry to nearest resistance is no longer a 4% admission gate. A finite resistance before TP1 remains contextual evidence. Being inside an active resistance zone remains a fail-closed structural blocker.

## Regression before deployment

The exact merge source passed:

```text
42 unittest PASS
18 function tests PASS
```

Pinned causal geometry / planner runtime dependencies remained exact:

- `causal_geometry_freezer.py` SHA256 `e88ca4d8c0a29ad7ef2c2165d186149f8213cce9a89d3262aafa047ab5433d17`
- `causal_geometry_freezer_v11.py` SHA256 `a534b193f60f4a9eb7443b82a587e576cc784b08415295196af1632b3c8d630c`
- `entry_planner_shadow.py` SHA256 `13a3b6d857a6833d76980c5720656d7bd98c97464aedb4c5c17f70806a4b8643`
- `entry_planner_shadow_v11.py` SHA256 `7d7c59b4fc83fe22a035a7c8853585fc09ceec65ada9fce0ae3ab80354e84c99`

The existing P4 base Git/runtime blob parity also passed.

## First deployment attempt and rollback audit

The first root deployment attempt stopped while installing the replacement P4 cron entry because the inline cron command was too long for the host crontab parser.

Observed failure:

```text
command too long
errors in crontab file, can't install
```

The rollback hook then attempted to restore the saved crontab by long filename. This host's crontab implementation truncated that pathname, producing a secondary restore error. The failed crontab installation had not changed the active crontab.

Post-failure audit proved the runtime returned to the operational baseline:

- all 7 Git-owned BS owner files matched their pre-deploy backup byte-for-byte;
- active P4 cron remained the original V1 command;
- `observer_v1_2.py` was absent;
- Planner Refresh V1.2 runtime observer was absent.

Failed-attempt evidence directory:

`/mnt/spot/ext/tmp/spot_v4_tp1_room_decoupling_v1_deploy_20260915T071759Z`

## Deployment V2 repair

Deployment V2 replaced the long inline cron command with a short versioned wrapper:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/run_v1_2.sh`

- old inline P4 cron length: `821`
- new wrapper-based P4 cron length: `298`
- `crontab -n -` syntax validation: PASS
- rollback and installation use stdin instead of long crontab backup pathnames.

Deploy V2 script SHA256:

`9252615819c843b5921840bdbf01348dfc1a5b347339b3ffb5dea73d98e070ee`

Deployment V2 evidence directory:

`/mnt/spot/ext/tmp/spot_v4_tp1_room_decoupling_v1_deploy_v2_20260915T074455Z`

## Runtime parity after deployment

All seven Git-owned BS owner files matched the exact merge source SHA256 after installation.

Versioned research runtime files:

- Planner Evidence Refresh V1.2 source SHA256: `023f93019e5bfb5ab1e6b24e697f8d852059350684ff7fa436196faf195c3d43`
- P4 Refresh Bridge V1.2 source SHA256: `ea02dceea94cbfa117f3af6c2b55324cc4aada81d75a201f3ab610ab7af7c2c7`
- active P4 wrapper SHA256: `b68f1d1918a33ef05a496c34e945a03c562952f0138890287fba4f2915208572`

High-Mover Telegram runtime remained untouched and its service stayed disabled/inactive.

## Controlled chain verification

Immediately after deployment the controlled frozen-P3 chain passed:

```text
Planner Refresh V1.2  integrity=PASS
P4 Bridge V1.2        integrity=PASS
P4 Funnel             integrity=PASS
Acceptance            integrity=PASS / WAIT_SAMPLE
P12                    integrity=PASS / WAIT_SAMPLE
P13                    integrity=PASS / WAIT_SAMPLE
CONTROLLED_CHAIN=PASS
```

No READY, PAPER execution, Telegram or LIVE mutation occurred.

Deployment receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/deploy.receipt.tp1-room-v1.latest.txt`

Receipt SHA256:

`c6351cee77c6da89567c939633d4dd7933562c660305f483c5bcc9a31c06ad72`

## Autonomous scheduler verification

The first post-cutover P4 artifact at `07:46:32Z` was still schema `1.0.0`; it was treated as a pre-cutover/in-flight old cycle and was not accepted as proof of V1.2 activation.

The next independent scheduler cycle verified the new path without manual observer execution:

```text
Planner Refresh V1.2 observed_at = 2026-09-15T07:51:31.372129Z
  model      = SPOT_V4_PLANNER_EVIDENCE_REFRESH_V1_2
  schema     = 1.2.0
  integrity  = PASS
  route_count = 0

P4 observed_at = 2026-09-15T07:51:31.980299Z
  model      = SPOT_V4_P3_P4_SHADOW_INTAKE_V1
  schema     = 1.1.0
  integrity  = PASS
  planner_refresh_bridge_model = SPOT_V4_P3_P4_PLANNER_REFRESH_BRIDGE_V1_2
  route_count = 0
  p4_reviewable_count = 0

P12 observed_at = 2026-09-15T07:52:21.303227Z
  integrity = PASS
  status = WAIT_SAMPLE
  canonical_ready_paper_count = 0

P13 observed_at = 2026-09-15T07:52:31.288288Z
  integrity = PASS
  status = WAIT_SAMPLE
  canonical_ready_paper_count = 0
```

Autonomous artifact SHA256 values from that cycle:

- Planner Refresh latest: `2572194708444b9e9b45fb65f4f5022746b5522d6dbba5cc35174044bb1e7a5f`
- P4 latest: `8f4e315078ef7719a550954bf07e01ab359a622333d74b51190e2b8ad1634367`
- P12 latest: `cc38275ebec55dd7b634d602ab9ebd2a298fb9e4de51673ec2090d81c89098b4`
- P13 latest: `9f813f2b9a680125d28c86fb751c8151fbbc9fbdb70f804deaa4745e13f168f4`

Final autonomous verdict:

```text
AUTONOMOUS_REFRESH_P4 = PASS
AUTONOMOUS_P12_P13 = PASS
READY_MUTATION = NO
PAPER_EXECUTION_MUTATION = NO
TELEGRAM_MUTATION = NO
LIVE_ORDER_CHANGE = NO
BE_CHANGE = NO
LIVE_EXECUTION = HARD_BLOCKED
```

## Operational conclusion

TP1 / resistance-room decoupling V1 is deployed and autonomously verified on the PAPER/research chain. The previous false coupling of `TP1 >= 4%` with `nearest resistance room >= 4%` is removed from the active Git-owned BS owners. `INSIDE_ACTIVE_RESISTANCE` remains a hard structural blocker. Planner Evidence Refresh V1.2 and P4 Bridge V1.2 are active through the existing P4 cadence using one wrapper-based cron path; no additional timer was introduced.

Forward evidence should continue naturally. No WR/PF/expectancy claim is made from this deployment verification.