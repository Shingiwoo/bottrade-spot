# Spot V4 Macro Scalp Qualification + Invalidation V2 — Deployment Evidence

Date: 2026-09-14

Status: **ACTIVE PAPER**

`DOC_IMPACT=DOC_ONLY`

## Exact deployment provenance

- Merged Git SHA: `d9080eca2a27b1fce64acab7436300d9f4873599`
- Runtime core: `/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/multi_strategy_paper.py`
- Source Git blob: `75d287d303aa4db0d1b597eba0eaa5790cf026e0`
- Runtime Git blob after cutover: `75d287d303aa4db0d1b597eba0eaa5790cf026e0`
- Previous runtime Git blob: `1d253931be901a280185a85a73d2f5bf917fe99a`
- Runtime hash parity: `PASS`
- Python compile: `PASS`
- Targeted lifecycle tests: `28/28 PASS`
- Related regression: `77/77 PASS`

Deployment receipt:

`/mnt/spot/ext/tmp/spot_v4_macro_scalp_qualification_v2_d9080eca.deploy.receipt.txt`

Rollback backup:

`/mnt/spot/ext/tmp/multi_strategy_paper.py.pre_d9080eca.20260913T212540Z.bak`

## Deployment scope

Only the Macro Scalp core module was replaced. The active Telegram V2 wrapper, service definition, timer, Continuation V4 behavior, global room policy, Macro Scalp max-risk cap, anti-chase policy and live-order controls were not changed.

Safety evidence:

```text
SERVICE_RESTART=NO
TIMER_RESTART=NO
SYSTEMD_MUTATION=NO
CONTINUATION_V4_CHANGE=NO
GLOBAL_ROOM_CHANGE=NO
MAX_RISK_RELAXATION=NO
ANTI_CHASE_RELAXATION=NO
LIVE_ORDER_CHANGE=NO
```

## First autonomous post-cutover cycle

First valid autonomous cycle after the runtime core replacement:

`2026-09-13T21:26:21.344214Z`

Observed runtime state:

```text
error_count=0
MACRO_SCALP_V1 created=0
geometry_build_complete=12
strategy_policy_ready=0
strategy_policy_blocked=12
policy_id=MACRO_SCALP_QUALIFICATION_INVALIDATION_V2
```

Macro policy blocker distribution:

```text
SCALP_INSIDE_ACTIVE_RESISTANCE=7
SCALP_ROOM_BELOW_REQUIRED_TP1=5
SCALP_SETUP_STRUCTURE_SEQUENCE_REQUIRED=9
SCALP_RISK_CAP_EXCEEDED=2
SCALP_REQUIRED_TP1_ABOVE_CAP=2
```

The appearance of `SCALP_SETUP_STRUCTURE_SEQUENCE_REQUIRED` in 9 of 12 evaluated candidates confirms that the newly deployed qualification rule is active in the autonomous PAPER path rather than only in unit tests.

## CTSI forward-path verification

`CTSIUSDT` was present in the first post-cutover Macro Scalp candidate set and remained blocked. Its plan showed:

```text
risk_pct=9.125136
SCALP_INSIDE_ACTIVE_RESISTANCE
SCALP_RISK_CAP_EXCEEDED
SCALP_REQUIRED_TP1_ABOVE_CAP
SCALP_SETUP_STRUCTURE_SEQUENCE_REQUIRED
state=MACRO_SCALP_POLICY_BLOCKED
```

This verifies the repaired path no longer treats the prior micro execution stop as sufficient structural qualification. The system now evaluates the structural thesis geometry and existing 2% risk cap before CURRENT_PRICE READY.

## LSK / CTSI interpretation

LSK and CTSI remain forensic regression fixtures. Their later market outcomes are not used as admission inputs and this deployment does not constitute proof of strategy edge.

The repair establishes software semantics only:

- CTSI-style incomplete causal setup structure is fail-closed;
- LSK-style micro execution invalidation cannot hide a materially wider structural thesis risk;
- structural risk above the existing Macro Scalp cap blocks CURRENT_PRICE qualification rather than widening SL globally;
- post-terminal fresh-generation/requalification remains a separate existing lifecycle owner.

Forward performance must be evaluated from new post-cutover samples.