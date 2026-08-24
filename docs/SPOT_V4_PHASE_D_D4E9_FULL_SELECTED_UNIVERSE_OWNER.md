# SPOT V4 Phase D — D4E9 Full Selected-Universe Owner

## Purpose

Promote the validated bounded incremental paper-owner mechanism from an
explicit three-symbol canary to ownership of every symbol that the existing
live V4 engine selects for replay evaluation.

This is not a fixed 60-symbol allowlist.

The existing live universe remains authoritative and continues to enforce:

- active window: unchanged;
- `max_symbols`: 60;
- active-position pre-owner skip: unchanged;
- room policy: unchanged;
- freshness policy: unchanged;
- risk: unchanged;
- SMC: unchanged;
- anti-chase: unchanged;
- FAIR: unchanged;
- Telegram: unchanged;
- live-order policy: unchanged.

## Ownership modes

### BOUNDED_CANARY

Existing behavior. Requires:

- `SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED=1`
- explicit allowlist;
- maximum three symbols.

### FULL_SELECTED_UNIVERSE

Enabled only with:

`SPOT_V4_INCREMENTAL_OWNER_FULL_SELECTED_UNIVERSE_ENABLED=1`

In this mode:

- no explicit symbol allowlist is accepted;
- every symbol that reaches the replay owner phase is intercepted;
- active-position symbols remain skipped before replay by the existing engine;
- dynamic top-60 churn requires no runner rewrite;
- runtime rejects `max_symbols > 60`;
- canonical full replay remains the checkpoint-missing /
  identity-mismatch safety fallback.

Mixed full-owner and canary configuration is fail-closed.

## D4E9 scope

Source/predeployment qualification only.

D4E9 does not:

- deploy this candidate into the active runtime;
- change root cron;
- change the active runner;
- restart or kill a production process;
- write production paper state;
- write production checkpoints.
