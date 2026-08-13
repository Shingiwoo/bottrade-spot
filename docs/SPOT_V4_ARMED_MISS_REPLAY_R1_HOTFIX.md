# SPOT V4 ARMED-Miss Replay R1 Hotfix

## Scope

This hotfix addresses only Python package resolution for the historical V4
ARMED-before-4 generation-rearm replay.

Observed failure on the validated VPS checkout:

```text
ModuleNotFoundError: No module named 'screener_v33.spot_v4'
```

The v3.3.35 runtime correctly does not contain the additive V4 package. During
replay, runtime code can import and cache `screener_v33` before the Git checkout
is placed first on `sys.path`. Once cached, Python continues searching only the
runtime package path, so `screener_v33.spot_v4` cannot be resolved.

## Fix

Use:

```text
scripts/spot_v4_armed_miss_generation_rearm_replay_v1_r1.py
```

R1 puts the Git checkout root first on `sys.path`, repairs an already-cached
`screener_v33.__path__` so the checkout package directory is first, preserves
existing package paths as fallbacks, and delegates to the unchanged V1 replay.

## Safety

```text
EXECUTION_EFFECT=NONE
CANONICAL_READY_CHANGED=NO
PRODUCTION_THRESHOLD_CHANGED=NO
RISK_POLICY_CHANGED=NO
ROOM_POLICY_CHANGED=NO
SMC_POLICY_CHANGED=NO
ANTI_CHASE_POLICY_CHANGED=NO
PAPER_EXECUTOR_CHANGED=NO
TELEGRAM_CHANGED=NO
RUNTIME_STATE_TOUCHED=NO
```

The output remains research-only under `/mnt/spot/ext/replay`.

## Validation

Run the targeted bootstrap regression and then the full repository suite with
`DeprecationWarning` promoted to an error. After those pass, rerun the 42-symbol
historical replay through the R1 launcher.
