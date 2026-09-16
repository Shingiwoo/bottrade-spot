# Spot V4 — Planner Causal Geometry Audit V1 Deployment — 2026-09-16

Status: **DEPLOYED / CONTROLLED PASS / AUTONOMOUS PASS / FAIL-CLOSED**. This is research/observability only. Planner policy, READY/PAPER/LIVE authority, Telegram behavior, and BE execution authority are unchanged.

## 1. Source provenance

Source implementation was merged by PR `#100`:

```text
PR                     = #100
source branch          = fix/planner-causal-geometry-audit-v1
base main before PR    = eb8283236837a3ba8a788f451347c4ab764ad1a0
source head            = 3638f401e0bd7b25bc783453813468b78f5ce210
merge SHA              = a97e341872efba276579699c7e19d947adfc22b4
```

The implementation adds only:

- `research/spot_v4_planner_causal_geometry_audit_v1.py`;
- `research/spot_v4_p3_p4_shadow_intake_run_v1_4.sh`;
- regression tests for the audit contract;
- the implementation documentation.

The underlying Planner Evidence Refresh V1.2, timing policy, P4 validator, Strategy Matrix, S/R policy, READY contract, and BE execution path were not changed.

## 2. Runtime deployment parity

Runtime root:

```text
/home/coin_screener_v4_0_0_rc1_1
```

Backup created before cutover:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/deploy_backups/planner_causal_geometry_audit_v1_20260916T032747Z
```

Exact deployed source parity:

```text
Audit observer Git blob
cfa8547e2d7708e30335a54b698528fd18329bd3

Audit observer SHA256
ca2f56177238832137b50c2595ebd1e5efeeafbf71e9650c5401d36b41eeaa62

run_v1_4.sh Git blob
23bbeaaee28314f646044c1484f869609285f043

run_v1_4.sh SHA256
d4f2f48dd74dfba96da0736d9531dd2d664485b7317c54c54a4150b7a6f7ac64

run_v1_4.sh mode
0755

RUNTIME_SOURCE_PARITY = PASS
```

## 3. Scheduler cutover

The existing cadence and lock were preserved. Only the wrapper version changed.

Before:

```cron
*/5 * * * * /bin/sleep 90; /usr/bin/flock -n /tmp/spot-v4-p3-p4-shadow-intake-v1.lock /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/run_v1_3.sh >> /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/scheduler.log 2>&1 # SPOT_V4_P3_P4_SHADOW_INTAKE_V1
```

Cutover UTC:

```text
2026-09-16T03:30:11Z
```

After:

```cron
*/5 * * * * /bin/sleep 90; /usr/bin/flock -n /tmp/spot-v4-p3-p4-shadow-intake-v1.lock /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/run_v1_4.sh >> /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/scheduler.log 2>&1 # SPOT_V4_P3_P4_SHADOW_INTAKE_V1
```

No cadence, lock, service, or BE scheduler authority changed.

## 4. Controlled-chain acceptance

Before changing cron, `run_v1_4.sh` was executed under the same P4 lock. The controlled chain passed.

```text
controlled chain UTC      = 2026-09-16T03:29:51Z
P4 integrity              = PASS
SYN P4 state              = P4_SHADOW_INTAKE_WAIT_PLANNER_EVIDENCE
planner source            = SIGNAL_TIME_REFRESH_V1_2
planner blocker           = TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE
P4 reviewable             = false
READY allowed             = false
Audit integrity           = PASS
SYN audit state           = CAUSAL_BLOCK_CONFIRMED
Audit contradiction count = 0
```

The controlled run therefore demonstrated that the new observer adds provenance only; it does not convert the Planner blocker into a reviewable or READY route.

## 5. First autonomous V1.4 acceptance

A cron process already spawned from V1.3 at `03:30:00Z` before the cutover was explicitly excluded from acceptance. The first accepted autonomous cycle had timestamps strictly after the `03:30:11Z` cutover:

```text
P4 observed_at   = 2026-09-16T03:36:33.671618Z
Audit observed_at= 2026-09-16T03:36:33.743690Z

AUTONOMOUS_V1_4       = PASS
Audit integrity       = PASS
confirmed_count       = 1
contradiction_count   = 0
SYN state             = CAUSAL_BLOCK_CONFIRMED
P4 reviewable count   = 0
READY allowed         = false
```

The audit runs after P4 persists its decision, so the audit cannot alter the P4 state. A contradiction fails scheduler health rather than promoting a trade.

## 6. SYN causal evidence

The deployed audit confirmed the same causal geometry used by the immutable Planner attempt:

```text
symbol            = SYNUSDT
signal_id         = MSP-SO-b096cf78e3954de159ed1a37
detection_id      = DET-6f8a4d6a7c9d89bf199dab01
entry             = 0.08099
blocking TF       = 15m
blocking zone     = 15m:RESISTANCE:PIVOT+ROLE_REVERSAL:75:0.0813362962963
geometry SHA256   = 13feec2d517263e35c3942f9d1ba935a434654ab049414f6628828b0818f4dd3
audit SHA256      = 591ab747bb5f58b76b7cd9d28f821962a76abe482ded13e77efc982bd246a793
```

Zone bounds and causal checks:

```text
bottom                            = 0.08054992
top                               = 0.08177310
entry_inside_blocking_zone        = true
zone state                        = ACTIVE
strength                          = 65.8
geometry_hash_matches_plan        = true
signal_and_plan_cutoff_equal      = true
zone_origin_at_or_before_cutoff   = true
zone_available_at_or_before_cutoff= true
zone_last_touch_at_or_before_cutoff = true
room_distance_hard_gate           = false
room_gate_policy                  = INSIDE_ACTIVE_RESISTANCE_ONLY
```

This confirms the blocker without changing the policy. Finite room-to-resistance distance remains observational; only being inside an active resistance zone is the retained S/R hard block.

## 7. Continuing forward-cohort evidence

A later autonomous cycle on the same deployed V1.4 wrapper showed that the observer continued to process new forward evidence:

```text
Audit observed_at        = 2026-09-16T05:56:36.426096Z
Audit integrity          = PASS
confirmed_count          = 2
contradiction_count      = 0
state_counts             = CAUSAL_BLOCK_CONFIRMED:2, SKIP_UPSTREAM_NOT_P3_PASS:8

P4 observed_at           = 2026-09-16T05:56:36.328041Z
P4 integrity             = PASS
P4 reviewable count      = 0
P4 states                = P4_SHADOW_INTAKE_WAIT_PLANNER_EVIDENCE:2, UPSTREAM_BLOCKED:8
```

The second confirmed forward blocker was:

```text
symbol          = DELLBUSDT
detection_id    = DET-87456f9a2cb26cece0e5f900
signal_id       = MSP-SO-5b7e548eef77a8aedc2ac81f
entry           = 551.94
blocking TF     = 5m
blocking zone   = 5m:RESISTANCE:DONCHIAN+PIVOT:90:552.172
geometry SHA256 = 40339622c4caccd8ad189d6aa2e186be724531f18c4d03441e90e17bbe452d21
audit SHA256    = 5d4a9c8fc11998e1700c96c5aebccebf7ca6b36702602d008f6988dd19e0ca0
errors          = []
```

This later evidence was not used to justify the original deployment; it is recorded as post-cutover forward confirmation that the same fail-closed audit contract remains operational.

## 8. Downstream autonomous verification

The downstream chain observed the post-cutover P4 state and remained fail-closed:

```text
P4 Funnel
observed_at = 2026-09-16T05:56:41.686457Z
integrity   = PASS

P4 Acceptance
observed_at = 2026-09-16T05:56:51.684880Z
integrity   = PASS
status      = WAIT_SAMPLE
ready_allowed = false

P12 Final Qualification
observed_at = 2026-09-16T05:57:21.715372Z
integrity   = PASS
status      = WAIT_OR_SOFT_BLOCK
canonical_ready_paper_count = 0
live_execution = HARD_BLOCKED

P13 Final Signal Contract V2
observed_at = 2026-09-16T05:57:31.682063Z
integrity   = PASS
status      = WAIT_SAMPLE
canonical_ready_paper_count = 0
live_execution = HARD_BLOCKED
be_authority = NO_CHANGE
```

## 9. Deployment receipt

Versioned receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_planner_causal_geometry_audit_v1/deploy.receipt.planner-causal-geometry-audit-v1.20260916T055956Z.txt
```

Canonical latest receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_planner_causal_geometry_audit_v1/deploy.receipt.planner-causal-geometry-audit-v1.latest.txt
```

Receipt SHA256:

```text
1036f43f72dbcd2f9864e4497f1eb230f2e9c9431d1a1335e87a5bf89c80bb2f
```

Receipt final status:

```text
DEPLOYED_CONTROLLED_PASS_AUTONOMOUS_PASS_FAIL_CLOSED
```

## 10. Safety and authority boundary

The deployment preserved:

```text
EXECUTION_EFFECT                    = NONE
PRODUCTION_MUTATION                 = NO
STRATEGY_MUTATION                   = NO
READY_MUTATION                      = NO
PAPER_EXECUTION_MUTATION            = NO
TELEGRAM_MUTATION                   = NO
LIVE_ORDER_CHANGE                   = NO
CANONICAL_READY_PAPER_COUNT          = 0
LIVE_EXECUTION                       = HARD_BLOCKED
BE_AUTHORITY                         = NO_CHANGE
INSIDE_ACTIVE_RESISTANCE_POLICY_CHANGE = NO
TP1_MIN_DISTANCE_POLICY_CHANGE       = NO
ROOM_DISTANCE_HARD_GATE_CHANGE       = NO
```

The BS/BE separation is unchanged: BS remains responsible for trade qualification and complete plan generation; this observer only explains a BS Planner rejection. BE receives no new execution authority from this change.

## 11. Binance compatibility

The implementation-level audit rechecked the official Binance Spot market-data contract before source merge. No Binance endpoint, order API, symbol filter, precision rule, sizing rule, or execution behavior was changed by this deployment. The audit reuses the existing pinned Planner Evidence Refresh market-data path and exact signal-time closed-candle cutoff.

## 12. Final verdict

```text
SOURCE_MERGE                         = PASS
RUNTIME_SOURCE_PARITY                = PASS
CONTROLLED_CHAIN                     = PASS
FIRST_AUTONOMOUS_V1_4                = PASS
CONTINUING_FORWARD_AUDIT             = PASS
AUDIT_CONTRADICTION_COUNT            = 0
P4_POLICY_MUTATION                    = NO
READY/PAPER/LIVE_MUTATION             = NO
BE_CHANGE                            = NO
FINAL_STATUS                         = DEPLOYED_CONTROLLED_PASS_AUTONOMOUS_PASS_FAIL_CLOSED
```
