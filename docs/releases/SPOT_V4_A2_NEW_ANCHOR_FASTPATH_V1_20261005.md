# Spot V4 — A2 New-Anchor Fast-Path V1

Status: **RUNTIME VALIDATED / RESEARCH ONLY / FIRST EXACT JOIN PASS**

Date: **2026-10-05**

Change-control classification: **RESEARCH_RUNTIME_PERFORMANCE_REPAIR**.

## 1. Trigger

Taker-flow forward cohort activation produced two genuinely post-watermark
Causal Snapshot V1.1 rows:

```text
ESPUSDT
RSRUSDT
```

Both were correctly accepted by the causal snapshot producer, but the forward
evaluator returned:

```text
A2_EXACT_OUTCOME_MISSING = 2
joined_row_count = 0
```

The A2 dataset was stale at 2,023 rows.

The most recent regular A2 incremental attempt had failed stale-safe:

```text
status = STALE_ERROR
error = _RefreshTimeout:REFRESH_RUNTIME_TIMEOUT
started_at = 2026-10-05T12:17:34.820116Z
finished_at = 2026-10-05T12:31:34.821424Z
dataset_preserved = true
```

The failure did not corrupt A2.

## 2. Root cause

The normal F3 refresh contract recomputes every previous row that is not final
7d plus every new READY anchor.

At the current dataset scale this means more than 1,500 non-final rows can be
selected during one hourly cycle.

That behavior is correct for maturity maintenance, but it is too expensive when
the immediate research requirement is only:

```text
append exact outcome rows for newly-created Canonical READY identities
```

The existing internal 840-second guard therefore expired before a new A2
dataset could be published.

## 3. Repair

Added an explicit opt-in CLI mode:

```text
--new-anchors-only
```

Semantics:

```text
existing A2 7d-final rows
    -> preserve

existing A2 non-final rows
    -> preserve unchanged

current READY anchors already represented in A2
    -> no fetch

current READY anchors absent from A2
    -> fetch exact Binance Spot 1m path
    -> compute normal A2 outcome row
    -> append to dataset
```

The default scheduled mode is unchanged:

```text
default = FULL_NONFINAL
```

The active hourly service/timer is not modified to use the fast-path.

## 4. Safety

The fast-path does not create a second outcome definition.

It calls the same existing:

```text
SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1
compute_outcome_row(...)
```

with the same:

```text
Binance Spot 1m closed bars
first partial decision minute excluded
entry_reference
1h / 3h / 6h / 12h / 24h / 48h / 72h / 5d / 7d
threshold path
exit-policy independence
```

No old row is recalculated in fast-path mode.

## 5. Refresh contract version

```text
SPOT_V4_MULTI_HORIZON_OUTCOME_INCREMENTAL_REFRESH_V1
1.0.0 -> 1.1.0

A2 outcome dataset schema
1.0.0 -> 1.0.0 (unchanged)
```

The version bump covers the additive refresh-mode/observability contract only.

## 6. New observability

`incremental_refresh` now includes:

```text
refresh_mode
preserved_existing_nonfinal_rows
selected_refresh_rows
```

Values:

```text
FULL_NONFINAL
or
NEW_ANCHORS_ONLY
```

The normal scheduler remains `FULL_NONFINAL`.

## 7. Deterministic validation

Exact branch validation on the VPS:

```text
py_compile = PASS
zero-argument A2/F3 tests = 6 / 6 PASS
```

Covered:

```text
warm cache right-tail only
warm cache zero-fetch
new anchor append
7d-final preservation
previous-only preservation
identity drift fail-closed
NEW_ANCHORS_ONLY:
  preserve non-final old row
  fetch only new symbol
  append new exact row
```

## 8. Authority

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = NO

READY mutation = NO
PAPER mutation = NO
Telegram mutation = NO
BE mutation = NO
LIVE order change = NO

A2 outcome semantics change = NO
scheduled default mode change = NO
new scheduler = NO
```

## 9. Operational use

This mode is intended for bounded research unblock only:

```text
python3 scripts/spot_v4_multi_horizon_outcome_incremental_refresh_v1.py \
  --new-anchors-only
```

After exact-SHA deployment, it will be run once to append the missing
post-watermark ESPUSDT and RSRUSDT anchors.

Then the taker-flow forward evaluator must be rerun.

Acceptance target:

```text
A2_EXACT_OUTCOME_MISSING = 0
joined_row_count > 0
```

## 10. Remaining F3 scaling issue

This fast-path does **not** claim the regular hourly full refresh timeout is
solved.

The regular `FULL_NONFINAL` scheduler still needs a separate bounded scaling
repair, likely chunked maturity refresh with persistent cursor/coverage
semantics.

That work is explicitly separate from this immediate forward-cohort unblock.


## 11. Runtime deployment and exact-join closeout — 2026-10-05

```text
DEPLOY_SHA = 2cd5db1048aafbecfda1f5b4f90ee91476316772
runtime refresher schema = 1.1.0
runtime source hash parity = PASS
runtime py_compile = PASS

backup:
/mnt/spot/ext/backups/a2-new-anchor-fastpath-20261005T133559Z
```

One-off bounded refresh:

```text
mode = NEW_ANCHORS_ONLY
duration = 17 sec

previous A2 rows = 2023
new anchor rows = 57
post-refresh rows = 2080

preserved existing non-final rows = 1567
preserved final 7d rows = 456
refreshed existing rows = 0
selected refresh rows = 57

fetch errors = 0
identity drift = 0
status = PASS
```

The active hourly systemd unit was not changed:

```text
service mode = FULL_NONFINAL
--new-anchors-only in service unit = NO
timer = active / enabled
```

Taker-flow evaluator after the append:

```text
causal post-watermark rows = 2
A2_EXACT_OUTCOME_MISSING = 0
joined_row_count = 2

ESPUSDT = MIXED_UNCALIBRATED
RSRUSDT = BUY_AGGRESSION

status = KEEP_COLLECTING_FORWARD_EVIDENCE
review gate = NOT MET
promotion authorized = false
```

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_taker_flow_forward_cohort_v1/
first_post_watermark_join.receipt.json

sha256 =
19687e500982c0e13f79a9a631ca1210de3b6c766e5cb191af919d51432b434c
```

This closes the immediate exact-join blocker. It does not close the separate
FULL_NONFINAL scheduler scaling issue.
