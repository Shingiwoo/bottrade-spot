# Spot V4 Wave1 Canonical Qualification V1 — Deployment Evidence

```text
DEPLOY_DATE = 2026-09-14
IMPLEMENTATION_PR = 74
IMPLEMENTATION_MERGE_SHA = 12705b6bdbc2935bd073e9a4fb4da121b4cb721a
FINALIZATION_PR = 75
FINALIZATION_HEAD_SHA = e3123547b97b598b811bad4bf1e567fd4f8d1e5e
FINALIZATION_MERGE_SHA = 87d7cf8c53e1a1c48c1a950ecf8a80328545238a
ACTIVE_RUNTIME = /home/coin_screener_v4_0_0_rc1_1
GIT_RUNTIME_PARITY = PASS
P12_GIT_BLOB = d52cdeafe26b15bd03e9a82d679c06b442de2b96
P12_SHA256 = 87fad0dcb4aeee94a0d725b2911348caeb90c2967e82c7d2123eb98a4dd03e93
FSC_V2_GIT_BLOB = 0a0071c379ef139ca737b0ba5b7105fc6173993f
FSC_V2_SHA256 = 0e6bdecc56093d0bb569defd03810d5182d462e3b255e81397316dd70ff4187f
TARGETED_TESTS = 8/8 PASS
DOCUMENTATION_SYNC_RUN = 257
DOCUMENTATION_SYNC = PASS
SCHEDULER_OWNER = sentinelx
SCHEDULER_CADENCE = every 5 minutes
P12_OFFSET_SECONDS = 140
FSC_V2_OFFSET_SECONDS = 150
PAPER_ONLY = YES
LIVE_EXECUTION = HARD_BLOCKED
BE_AUTHORITY_CHANGE = NO
BINANCE_ORDER_CHANGE = NO
MACRO_SCALP_V2_CHANGE = NO
CONTINUATION_V4_CHANGE = NO
```

## Scheduler ownership correction

The pre-deploy plan assumed the downstream P3→P4 research chain was owned by root cron. Runtime verification showed that assumption was incorrect: the active P4 chain is owned by the `sentinelx` user crontab.

The active existing chain was verified before Wave1 scheduler installation:

```text
P4 Shadow Intake V1 = exactly 1 entry @ +90s
P4 Funnel Observability V1 = existing @ +100s
P4 Acceptance Evaluator V1 = exactly 1 entry @ +110s
Final Signal Contract V1 = exactly 1 entry @ +120s
Telegram Dry Run Renderer V1 = exactly 1 entry @ +130s
```

Wave1 follows the same scheduler owner rather than creating mixed root/user ownership:

```text
P12 Final Qualification V1 = exactly 1 entry @ +140s
Final Signal Contract V2 = exactly 1 entry @ +150s
```

The existing P4, Acceptance, Final Signal Contract V1 and Telegram dry-run entries were preserved unchanged.

## Upstream WAIT taxonomy correction

The first real-data deployment probe exposed a taxonomy issue: a Wave1 route still blocked upstream by `WAIT_NATIVE_PROVENANCE` legitimately had no `signal_id` or P3 provenance yet, but P12 evaluated those missing fields before the P4 reviewability boundary and classified the row as `REJECT_POLICY`.

PR #75 moves the full identity gate after P4 reviewability while retaining all fail-closed safety checks. The bounded rule is now:

```text
UPSTREAM_BLOCKED / NOT P4 REVIEWABLE
  -> WAIT / P4_ROUTE_NOT_REVIEWABLE

P4_SHADOW_INTAKE_REVIEWABLE
  -> full signal_id + provenance + planner + Acceptance + Rise Profile validation
  -> only then can TRADEABLE_PAPER be considered
```

This is taxonomy correctness only. It does not relax READY, strategy, risk, room, planner, Rise Profile, Telegram, PAPER execution or LIVE-order policy.

## Runtime ownership normalization

The first autonomous cron invocation proved the new commands were scheduled, but atomic replacement failed because the bootstrap `latest.json` files had been created by a root one-shot while the verified scheduler owner is `sentinelx`.

The two Wave1 runtime directories and outputs were therefore normalized to `sentinelx:sentinelx`, matching the existing P3→P4 research chain. An explicit owner-write probe passed before final autonomous acceptance.

## Final autonomous acceptance

After exact merged source deployment from PR #75, Git/runtime blob parity passed for P12 and FSC V2 remained unchanged. One real autonomous scheduler cycle produced:

```text
AUTONOMOUS_P12_OBSERVED_AT = 2026-09-14T01:02:21.603121Z
AUTONOMOUS_P12_STATUS = WAIT_OR_SOFT_BLOCK
AUTONOMOUS_P12_STATE = WAIT
AUTONOMOUS_P12_REASON = P4_ROUTE_NOT_REVIEWABLE
AUTONOMOUS_P12_CANONICAL_READY_PAPER_COUNT = 0

AUTONOMOUS_FSC_V2_OBSERVED_AT = 2026-09-14T01:02:31.595748Z
AUTONOMOUS_FSC_V2_SOURCE_P12_OBSERVED_AT = 2026-09-14T01:02:21.603121Z
AUTONOMOUS_FSC_V2_STATUS = WAIT_SAMPLE
AUTONOMOUS_FSC_V2_CANONICAL_READY_PAPER_COUNT = 0
FINAL_SIGNAL_FILES = 0
AUTONOMOUS_SCHEDULER_CYCLE = PASS
```

FSC V2 consumed the exact P12 cycle timestamp, proving scheduler ordering and causal handoff at +140s/+150s. Zero canonical output is the intended current result because the current route remains upstream-blocked and has not become P4-reviewable.

## Safety invariants

```text
SELECTION_USES_OUTCOME = NO
HISTORICAL_BACKFILL = NO
SYMBOL_BLACKLIST = NO
FRESH_GENERATION_REQUALIFICATION = YES
READY_MUTATION = NO
TELEGRAM_MUTATION = NO
PAPER_EXECUTION_MUTATION = NO
LIVE_ORDER_CHANGE = NO
LIVE_EXECUTION = HARD_BLOCKED
BE_AUTHORITY_CHANGE = NO
```

Wave1 remains a BOTTRADE-SPOT qualification/contract layer. BOTTRADE-EXECUTE authority and Binance order semantics are unchanged.

## Receipt

Final VPS receipt:

```text
/mnt/spot/ext/tmp/spot_v4_wave1_owner_taxonomy_hotfix_20260914T005443Z/final.deploy.receipt.txt
```

The same final receipt is mirrored to:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_final_qualification_v1/deploy.receipt.latest.txt
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_final_signal_contract_v2/deploy.receipt.latest.txt
```

## Final status

```text
FINAL_STATUS = PASS_WAVE1_DEPLOYED_DOCUMENTED_FAIL_CLOSED
```
