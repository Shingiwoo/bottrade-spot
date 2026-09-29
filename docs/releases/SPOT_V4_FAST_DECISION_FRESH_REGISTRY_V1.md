# Spot V4 FAST Decision Fresh Registry V1

Status: **DEPLOYED / PHASE 1 RUNTIME PASS / FINAL COVERAGE PENDING PHASE 2**

Date: 2026-09-29

## Scope

This repair closes the bounded Sonar decision-coverage gap between Canonical FAST READY and the FAST Strength-First PAPER gate without increasing `MAX_SYMBOLS_PER_CYCLE=6` or weakening any quality threshold.

Before this repair, `spot_v4_sonar_entry_decision_v1/latest.json` contained only the decisions evaluated in the current bounded cycle. A valid decision could therefore disappear from the PAPER consumer solely because the next cycle allocated the six Sonar slots to other symbols, causing `SONAR_DECISION_MISSING`.

## Phase-1 changes

### Fresh Decision Registry

The Sonar Entry Decision runner now writes:

```text
research/spot_v4_sonar_entry_decision_v1/
├─ latest.json
├─ state.json
├─ events.jsonl
└─ fresh_registry.json
```

`fresh_registry.json` merges the current decision snapshot with prior per-symbol decisions only while each row's own `evaluated_at` remains within the existing 120-second freshness limit.

Retaining a row does **not** refresh its timestamp. Registry refresh time cannot make a stale decision fresh.

### FAST-strength episode identity

Sonar Fast Qualification now propagates the active FAST-strength ingress identity into the decision row:

```text
episode_id
episode_seq
episode_started_at
observed_at
ingress_path
reason_codes
```

The Sonar decision stable key includes `fast_strength_episode_id`. A new FAST-strength episode therefore rolls the Sonar `decision_id` even if action/mode/lane/qualification status are unchanged.

The PAPER gate consumes the current FAST-strength ingress snapshot and fails closed when an identified decision belongs to a different FAST-strength episode.

The binding becomes:

```text
READY generation_id
+ FAST-strength episode_id
+ Sonar decision_id
```

### PAPER consumer

The canonical Signal Dev PAPER runner consumes `fresh_registry.json` first and uses `latest.json` only as transitional fallback when the registry has no rows.

Current FAST-strength ingress is supplied to the admission gate for exact episode comparison.

## Invariants preserved

```text
MAX_SYMBOLS_PER_CYCLE = 6
HOT_SLOTS             = 4
FAIRNESS_SLOTS        = 2

RS_THRESHOLD_CHANGE   = NO
FLOW_THRESHOLD_CHANGE = NO
ANTI_CHASE_CHANGE     = NO
RESISTANCE_BYPASS     = NO
MEDIUM_CHANGE         = NO
SWING_CHANGE          = NO
BE_CHANGE             = NO
LIVE_ORDER_CHANGE     = NO
```

This phase does **not** implement `FAST_READY_PENDING_DECISION` or change slot allocation. Those remain Phase 2.

## Acceptance criteria

Phase 1 code acceptance:

- a rotated-out decision remains consumable only while row age <=120 seconds;
- a retained registry row preserves its original `evaluated_at`;
- changing FAST-strength episode rolls the decision identity;
- matching READY generation + current FAST episode + fresh decision can admit;
- FAST episode mismatch fails closed;
- current FAST episode with missing decision episode identity fails closed;
- PAPER consumes the fresh registry and current FAST ingress.

Runtime acceptance for Phase 1 is now complete. Exact merge SHA `6152fad9289b12e0e2c90c39227dc49d9e99acb8` was deployed to the active Spot V4 runtime with 6/6 blob parity and no service restart. Final decision-coverage acceptance is intentionally not claimed yet because the current bounded scheduler still leaves fresh FAST-strength READY candidates without a Sonar decision; that is Phase 2 scope.

## Next phase

Phase 2 remains:

```text
FAST READY
+ active current FAST-strength episode
+ no fresh exact Sonar decision
→ FAST_READY_PENDING_DECISION
→ bounded priority allocation
```

The six-symbol maximum remains unchanged unless later evidence proves capacity itself is the bottleneck.


## Validation session 2 — 2026-09-29

- Git main remained `7e71f79acf00bf566bc0581e8cffc45a7627f89f`; PR #480 remained mergeable and based on that exact main.
- SentinelX `control-plane` / `vmi3305168` remained offline, so no runtime mutation or exact-SHA deploy was attempted.
- Frix Ops was not available in the current connected tool set; no alternative authenticated VPS integration was present.
- GitHub Actions `Canonical Governance` and `Documentation Sync` were retried. Both again failed before exposing executable steps/logs, so the result is classified as CI infrastructure/pre-step failure rather than code-pass evidence.
- Official Binance Spot documentation was rechecked. This repair does not alter Binance endpoints, order semantics, authentication, request weights, or exchange execution behavior.
- PR #480 remains deliberately unmerged until executable validation is available.
- No Phase-2 pending queue or Sonar slot-allocation change was started.


## Runtime closeout — 2026-09-29

Executable validation on the VPS used the exact PR head before merge and did not install any production dependency.

```text
py_compile                         = PASS
direct targeted tests             = 48/48 PASS
PR #480                            = MERGED
MERGE_SHA                          = 6152fad9289b12e0e2c90c39227dc49d9e99acb8
runtime files                      = 6
runtime blob parity                = 6/6 PASS
service restart                    = NO
BE change                          = NO
LIVE order change                  = NO
MAX_SYMBOLS_PER_CYCLE change       = NO
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FAST_DECISION_FRESH_REGISTRY_V1-6152fad9-20260929T052551Z/
deploy.receipt.txt
```

Backup:

```text
/mnt/spot/backup/release/
20260929T052551Z_fast_decision_fresh_registry_v1_predeploy
```

Three consecutive natural Canonical Signal Dev PAPER cycles after cutover completed with:

```text
service result                     = success
ExecMainStatus                     = 0
decision_source                    = FRESH_REGISTRY
lifecycle_error_count              = 0
identity_mismatch                  = 0
```

The fresh registry was created naturally and retained roughly 8–10 still-fresh decisions across bounded six-symbol cycles. The 120-second row-age rule remained active.

### Coverage evidence after Phase 1

Current read-only join after deploy:

```text
POST_ACTIVATION_FAST_CANDIDATES          = 186
POST_ACTIVATION_FAST_UNIQUE_SYMBOLS      = 98
FRESH_REGISTRY_SYMBOLS                   = bounded / rotating
CURRENT_FAST_STRENGTH_PENDING_DECISION   = 7

ALICEUSDT
AUDIOUSDT
NIGHTUSDT
ONEUSDT
RUNEUSDT
WUSDT
ZECUSDT
```

During the observed natural cycles the exact post-activation candidate set had zero registry overlap, so the current consumer still reported:

```text
SONAR_DECISION_MISSING = 186
```

This is **not** classified as a Fresh Registry regression. The registry works and ages correctly; the unresolved issue is scheduler coverage. Fresh FAST-strength READY candidates are not yet guaranteed an evaluation slot before the 120-second window expires.

Therefore:

```text
PHASE1_REGISTRY_RUNTIME          = PASS
FINAL_COVERAGE_OBJECTIVE         = NOT_YET_MET
NEXT_REQUIRED_CHANGE             = PHASE2_FAST_READY_PENDING_DECISION
QUALITY_THRESHOLD_LOOSENING      = NO
SONAR_CAPACITY_INCREASE          = NO
```

Phase 2 should prioritize the exact population:

```text
Canonical FAST READY
+ current active FAST-strength episode
+ no fresh exact-identity Sonar decision
→ FAST_READY_PENDING_DECISION
```

while keeping the total Sonar Fast allocation bounded at six symbols per cycle.
