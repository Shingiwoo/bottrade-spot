# Spot V4 MTF Entry Requalification Bridge V1 — Deployment Evidence

## Deployment

Feature merge SHA:

`73bbcb308595f21751a300a3b2c96a80fd172784`

Production runtime:

`/home/coin_screener_v4_0_0_rc1_1`

Deployment receipt:

`/mnt/spot/ext/tmp/spot_v4_mtf_entry_requalification_bridge_73bbcb30.deploy.receipt.txt`

## Exact runtime parity

The deployed files were verified with Git object hashes after the controlled copy:

- `screener_v33/spot_v4/mtf_entry_requalification_bridge_v1.py`
  - Git/runtime blob: `15329b6cc5010a3ae0d06da20be9ed4c0a642257`
- `scripts/spot_v4_live_rearm_shadow_v1.py`
  - Git/runtime blob: `b99de69f53299c7f10a765cd95d5d7cc75778ed3`

`RUNTIME_PARITY=PASS`.

## Autonomous production proof

The autonomous paper-owner cycle observed at `2026-09-12T22:45:09.708687+00:00` completed with:

- `errors=[]`
- `frame_or_symbol_error_count=0`
- `live_universe_count=60`
- `new_stage_event_count=1`
- `fresh_ready_feed_count=0`
- `live_order_change=NO`

Bridge telemetry from the same cycle:

- model: `SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1`
- schema: `1.0.0`
- authority: `TRIGGER_REQUALIFICATION_ONLY`
- active entry candidates: `3`
- MTF candidates added to bounded V4 universe: `3`
- trigger requalified: `0`
- READY qualified: `0`

The non-zero `active_entry_candidate_count` and `universe_added_count` prove the deployed bridge is being consumed by the autonomous owner. The zero requalification/READY counts are not deployment failures: this cycle had no candidate that simultaneously reached the required canonical requalification point and passed the existing qualification path.

## Safety invariants

The bridge does not create an autonomous W3-to-READY path. It can only provide causal trigger-requalification evidence. The following remain unchanged and authoritative:

- persistent continuation acceptance;
- room minimum (`>=4%`);
- support validity/maturity;
- structural risk geometry and stop safety;
- SMC direction;
- freshness;
- anti-chase;
- position ownership;
- paper/live execution policy.

Deployment evidence therefore records:

- `DIRECT_W3_TO_READY=NO`
- `ROOM_POLICY_CHANGE=NO`
- `RISK_POLICY_CHANGE=NO`
- `SMC_POLICY_CHANGE=NO`
- `ANTI_CHASE_POLICY_CHANGE=NO`
- `PERSISTENT_ACCEPTANCE_POLICY_CHANGE=NO`
- `LIVE_ORDER_CHANGE=NO`

## Operational conclusion

`SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1` is deployed and active in the current Spot V4 paper-owner path. The next work is forward evidence collection: measure how often MTF candidates requalify a previously-false canonical trigger, which downstream gate becomes the blocker, and whether qualified cohorts improve earlier-entry capture without degrading room/risk/SMC/anti-chase quality.
