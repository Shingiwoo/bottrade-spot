# Spot V4 — TLM Provenance Equal-Time Tie Fix V1 Deployment — 2026-09-17

## Source

- PR: `#113`
- merged main SHA: `2899b0564e974caf74b57efa40a43ee3aedff97f`
- GitHub Documentation Sync: run `#302`, success
- source regression: `55 passed`

## Controlled deployment

Deployment timestamp: `2026-09-17T11:10:12Z`.

Exact merged-main SHA-256:

```text
structure_provenance_observability_v1.py = 84c648ddb867f5aa82619ca85440e173d4b12e51111f1ea1e46f4688a0ac6834
spot_v4_strategy_owner_native_provenance_v1.py = 69028b3a454f560dbd0c41166779eccac9d3584441eccabf16963e91017862af
spot_v4_entry_plan_quality_audit_v1.py = 31172ffa9fd32db5efcc6ff153f5a2d06f0894d585da95a693965b62836404b6
```

The runtime matched all three hashes after copy. Python compile passed. Controlled owner and P3/P4 V1.6 returned RC=0.

Backup:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_tlm_provenance_equal_time_tie_fix_v1/backups/20260917T111012Z
```

## Autonomous acceptance

First autonomous post-deploy V1.6 evidence:

```text
P4 observed_at=2026-09-17T11:11:42.013641Z integrity=PASS
Entry Quality observed_at=2026-09-17T11:11:52.906091Z integrity=PASS
TLM stored_first_bos_tf=5m
effective_first_bos_tf=15m
resolution=LEGACY_EQUAL_TIMESTAMP_SETUP_15M_TIE
TLM integrity=PASS
same_generation_action=BASELINE_PLAN_UNCHANGED
proposed_entry_price=null
READY=false
LIVE_ORDER_CHANGE=false
BE=NO_CHANGE
```

Downstream post-deploy:

```text
P12 observed_at=2026-09-17T11:12:22.105181Z
integrity=PASS
status=WAIT_OR_SOFT_BLOCK
canonical_ready_paper_count=0
LIVE=HARD_BLOCKED

P13 observed_at=2026-09-17T11:12:32.145413Z
integrity=PASS
status=WAIT_SAMPLE
canonical_ready_paper_count=0
LIVE=HARD_BLOCKED
BE=NO_CHANGE
```

## Receipt

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_tlm_provenance_equal_time_tie_fix_v1/deploy.receipt.latest.txt
SHA256=4e7b76d7de0d4b568d9b15ec579076443ad8cc675846a98226c797b6207f7b20
FINAL_STATUS=DEPLOYED_AUTONOMOUS_PASS_FAIL_CLOSED
```

## Safety invariants

```text
HISTORICAL_SIGNAL_REWRITE=NO
STRATEGY_MUTATION=NO
ROOM_POLICY_CHANGE=NO
RISK_POLICY_CHANGE=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_MUTATION=NO
BE_AUTHORITY_CHANGE=NO
CRON_MUTATION=NO
SYSTEMD_MUTATION=NO
SERVICE_RESTART=NO
VPS_RESTART=NO
PHASE_B_FRESH_EPISODE_CHANGE=NO
```

This closes Phase A only. The continuation-origin/fresh-episode semantic mismatch observed on ONE/AVA/MARSCOIN/SAGA remains a separate research and repair phase.
