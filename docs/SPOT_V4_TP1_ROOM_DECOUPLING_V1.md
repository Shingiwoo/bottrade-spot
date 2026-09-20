# Spot V4 — TP1 / Resistance Room Decoupling V1

Status: **DEPLOYED / CONTROLLED CHAIN PASS / AUTONOMOUS CHAIN PASS** on PAPER/research. LIVE remains hard-blocked.

## Correct policy

The 4% floor belongs to **TP1 distance from entry**, not to free room before the nearest resistance.

```text
TP1_MIN_DISTANCE_PCT = 4
TP1_MIN_IS_HARD_GATE = YES
RR_MIN = UNCHANGED
RISK_CAP = UNCHANGED
NEAREST_RESISTANCE_ROOM_MIN_4PCT = REMOVED
ROOM_DISTANCE_ROLE = OBSERVATIONAL_CONTEXT
INSIDE_ACTIVE_RESISTANCE = HARD_BLOCK
BE_CHANGE = NO
BINANCE_ORDER_CHANGE = NO
LIVE_EXECUTION = HARD_BLOCKED
```

`structural_trade_reference` continues to construct TP1 as the maximum of the 4% floor and the RR floor. A finite resistance below TP1 is retained as obstacle/context (`nearest_resistance_before_tp1`) but no longer rejects the trade merely because that resistance is less than 4% from entry.

Being **inside an active resistance zone** remains a separate structural blocker. Anti-chase, structural invalidation, RR and risk-cap checks are unchanged.

## Compatibility

Legacy names such as `MAIN_PROMOTION_MIN_ROOM_PCT`, `SNR_MIN_ROOM_TO_RESISTANCE_PCT`, `minimum_room_pct`, and `promotion_room_to_tp1_pct` are retained only where needed for compatibility or historical artifacts. New canonical fields make the semantics explicit (`MAIN_PROMOTION_MIN_TP1_PCT`, `SNR_ROOM_DIAGNOSTIC_THRESHOLD_PCT`, `promotion_tp1_distance_pct`, `room_distance_hard_gate=false`). Historical results are not rewritten.

Macro Scalp V1 is aligned to the same requirement: minimum TP1 edge is 4%; finite resistance room is observational; inside-active-resistance remains blocking.

### Known High-Mover Telegram runtime divergence

`high_mover_telegram.py` is intentionally **not modified** by this repair. The VPS runtime is a previously pinned operational artifact with SHA256 `25e90f74fdbeda2746f145c3f7a5b17623f94ed7e5311839a3e165bb3dbdd2ec`, while Git main has a different blob. The service is disabled/inactive and is not BS authority for this repair. The deployment preserved that runtime byte-for-byte rather than silently normalizing it. A separate reconciliation is required before that sidecar can be re-enabled as an authority-bearing path.

### Pinned planner / geometry dependency and V1.2 refresh

The active causal geometry freezer and Entry Planner V1/V1.1 are runtime-pinned dependencies from source pin `420e2ab3b5a4e8470e60057292f314bc14490d87`, which is not on current-main ancestry. This repair therefore does **not** copy those files into current main. Their runtime SHA256 values are fail-closed guards:

- freezer V1 `e88ca4d8c0a29ad7ef2c2165d186149f8213cce9a89d3262aafa047ab5433d17`;
- freezer V1.1 `a534b193f60f4a9eb7443b82a587e576cc784b08415295196af1632b3c8d630c`;
- planner V1 `13a3b6d857a6833d76980c5720656d7bd98c97464aedb4c5c17f70806a4b8643`;
- planner V1.1 `7d7c59b4fc83fe22a035a7c8853585fc09ceec65ada9fce0ae3ab80354e84c99`.

The freezer delegates S/R and target/risk decisions to the Git-owned owners changed here, so it follows the corrected room semantics without byte modification. A latent Planner V1.1 defect can nevertheless drop geometry blockers and return `WAITING_FOR_FILL` for geometry that is `EVIDENCE_MISSING`. Therefore this change also adds `SPOT_V4_ENTRY_PLANNER_SHADOW_V1_2` and `SPOT_V4_P3_P4_PLANNER_REFRESH_BRIDGE_V1_2`. Every P3 PASS native signal gets signal-time causal geometry at the exact signal decision cutoff; geometry blockers are propagated fail-closed, baseline planner artifacts remain immutable, and P4 accepts the refresh only on exact `detection_id + signal_id + cell + provenance_sha256 + cutoff` identity.

## Historical causal replay

Replay evidence SHA256:
`a58e65b375cee43b48eed07e907f4953492bc13972232cc5b2bbbd30eae4ba43`

The four previously recovered owner-continuity signals were rerun at their historical signal decision timestamps using closed Binance candles:

| Symbol | Resistance room | TP1 distance | Planner result after correction |
|---|---:|---:|---|
| QTUMUSDT | 0.7554% | 4.0000% | planner complete / WAITING_FOR_FILL |
| C98USDT | 0.2054% | 4.257842% | planner complete / WAITING_FOR_FILL |
| CELRUSDT | 0.1140% | 6.071929% | planner complete / WAITING_FOR_FILL |
| ZILUSDT | 0.0000% | 5.263158% | blocked: INSIDE_ACTIVE_RESISTANCE |

Thus three historical false negatives were caused by conflating the TP1 4% floor with resistance-room distance. ZIL remains correctly blocked for a different structural reason.

This replay is diagnostic only: no historical backfill, no READY mutation, no PAPER execution mutation, no Telegram mutation and no LIVE order mutation.

## Deployment and autonomous verification

Source PR `#87` was merged and deployed at exact SHA:

`c69897c7775f3c4a1716b27ade8b9dc011bc7d48`

Deployment V2 used a short wrapper-based P4 cron path after the first attempt exposed a host crontab command-length limit. The failed first attempt was audited and runtime was confirmed back at the pre-deploy baseline before V2.

The successful deployment receipt is:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/deploy.receipt.tp1-room-v1.latest.txt`

Receipt SHA256:

`c6351cee77c6da89567c939633d4dd7933562c660305f483c5bcc9a31c06ad72`

Autonomous scheduler verification:

```text
Planner Refresh V1.2  2026-09-15T07:51:31.372129Z  PASS
P4 Bridge V1.2        2026-09-15T07:51:31.980299Z  PASS  schema=1.1.0
P12                    2026-09-15T07:52:21.303227Z  PASS / WAIT_SAMPLE
P13                    2026-09-15T07:52:31.288288Z  PASS / WAIT_SAMPLE
canonical_ready_paper_count = 0
READY_MUTATION = NO
LIVE_ORDER_CHANGE = NO
BE_CHANGE = NO
```

The active wrapper SHA256 is `b68f1d1918a33ef05a496c34e945a03c562952f0138890287fba4f2915208572`.

Full deployment audit, failed-attempt rollback evidence, runtime hashes and autonomous artifact hashes are recorded in `docs/SPOT_V4_TP1_ROOM_DECOUPLING_V1_DEPLOYMENT_20260915.md`.


## 2026-09-20 — minimum TP1 tick-grid preservation

The 4% TP1 semantics above now also apply through exchange price normalization.

For a LONG minimum target, floor-to-tick can move a valid raw TP1 below its
minimum. Macro Target Tick Ceiling V1 therefore uses:

```text
canonical minimum TP1 = ceil-to-tick
later target ladder   = existing floor-to-tick
```

This changes neither resistance-room semantics nor the 4% minimum itself.
