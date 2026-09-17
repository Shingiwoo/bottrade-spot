# Spot V4 — TLM Equal-Time Provenance Tie Fix V1

Date: 2026-09-17  
Status: source candidate / forward-safe hotfix  
Execution effect: `NONE`

## Problem

`TLMUSDT` reached P3/P4 but Entry Plan Quality V1 marked the route `UNSAFE_SOURCE / FIRST_BOS_NOT_15M`. Forensic inspection showed this was not a missing 15M BOS. The frozen provenance contained a valid 15M setup BOS and a 5M execution BOS at the exact same timestamp. The generic serializer selected the 5M event because equal timestamps inherited channel-list order.

The final active contract is still:

```text
15M structure owner
→ 5M execution refinement
→ 1H secondary context
```

## Repair

The provenance serializer gains an optional `first_event_tie_preferred_channel`. Its default is `None`, preserving existing behavior. The native strategy-owner producer opts into `setup_structure`; therefore only an exact timestamp tie prefers the 15M structural owner. Earlier events still win normally.

Frozen historical signals remain immutable. Entry Plan Quality V1 contains a compatibility resolver limited to legacy equal-time ties. It accepts a 15M owner only when all of these match the stored top-level BOS exactly:

- event timestamp;
- broken level;
- confirmation price.

If any item differs, the route remains `FIRST_BOS_NOT_15M`. No historical signal/provenance file is rewritten.

## TLM forensic result

Before:

```text
stored first_bos_tf = 5m
integrity = FAIL
FIRST_BOS_NOT_15M
```

Candidate replay:

```text
stored_first_bos_tf = 5m
effective_first_bos_tf = 15m
provenance_owner_resolution = LEGACY_EQUAL_TIMESTAMP_SETUP_15M_TIE
integrity = PASS
same_generation_action = BASELINE_PLAN_UNCHANGED
```

This repair does not create a new entry, change the existing planner, or retroactively qualify TLM.

## Safety

```text
STRATEGY_MUTATION=NO
ROOM_POLICY_CHANGE=NO
RISK_POLICY_CHANGE=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_MUTATION=NO
BE_AUTHORITY_CHANGE=NO
HISTORICAL_SIGNAL_REWRITE=NO
```

The fresh-episode semantic mismatch found while reviewing ONE/AVA/MARSCOIN/SAGA is deliberately **out of scope** for this hotfix and must be handled as a separate phase.

## Source validation

Focused + related regression suite: `55 passed`. Python compile and `git diff --check` must pass before commit/PR.

## Deployment closeout — 2026-09-17

Source PR #113 merged as `2899b0564e974caf74b57efa40a43ee3aedff97f` and was deployed from exact merged-main bytes.

Runtime SHA-256 parity:

- structure provenance serializer: `84c648ddb867f5aa82619ca85440e173d4b12e51111f1ea1e46f4688a0ac6834`;
- native owner producer: `69028b3a454f560dbd0c41166779eccac9d3584441eccabf16963e91017862af`;
- Entry Plan Quality observer: `31172ffa9fd32db5efcc6ff153f5a2d06f0894d585da95a693965b62836404b6`.

Controlled owner and P3/P4 V1.6 runs returned RC=0. The first autonomous V1.6 cycle after deployment remained `PASS`. TLM resolved to effective 15M structural ownership while preserving the frozen stored 5M field and did not produce a new entry or mutate READY.

Post-deploy downstream proof:

```text
P12 integrity=PASS status=WAIT_OR_SOFT_BLOCK canonical_ready_paper_count=0 LIVE=HARD_BLOCKED
P13 integrity=PASS status=WAIT_SAMPLE canonical_ready_paper_count=0 LIVE=HARD_BLOCKED BE=NO_CHANGE
```

Canonical runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_tlm_provenance_equal_time_tie_fix_v1/deploy.receipt.latest.txt
SHA256=4e7b76d7de0d4b568d9b15ec579076443ad8cc675846a98226c797b6207f7b20
FINAL_STATUS=DEPLOYED_AUTONOMOUS_PASS_FAIL_CLOSED
```

No cron/systemd mutation, service restart, VPS restart, historical signal rewrite, or Phase-B fresh-episode mutation occurred.

