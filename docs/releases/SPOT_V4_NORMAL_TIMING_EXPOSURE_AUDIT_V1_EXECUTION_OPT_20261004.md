# Spot V4 — Normal Timing Exposure Audit V1 — execution optimization

Status: **PRE-RESULT / SEMANTICS-PRESERVING**

Frozen preregistration SHA:

`cd7c8e7165ca18c4b2524b72a0185a66cce7d296`

Session 1 showed the state-only scan remained CPU-bound when run serially.

This change modifies execution only.

## Per-symbol parallelism

Each frozen symbol is independent after its validated Parent Repair stable-plan anchor is loaded.

The audit now supports at most 3 worker processes.

Each worker executes the exact same frozen function:

`_scan_symbol(item, frames, first_stable_at)`

No state definition or scan cadence is changed.

## Per-symbol checkpoint/resume

Every completed row can be stored atomically outside Git.

Checkpoint provenance includes:

- preregistration SHA;
- checkpoint semantics version;
- symbol;
- per-timeframe frozen frame SHA256;
- Parent Repair checkpoint row SHA256;
- Normal Timing row SHA256;
- outcome-blind guard.

A checkpoint is ignored and recomputed if any provenance element differs.

Final result generation is prohibited until all 48 frozen symbol rows are present.

Partial rows remain work state only and must not be summarized or interpreted as evidence.

## Frozen semantics

This optimization does not change:

- the 48-symbol cohort;
- validated stable-plan anchors;
- NORMAL_PARENT_CLEAR;
- PRIMARY_READY_15M5M;
- ALIGNED_IDEAL;
- LTF_LEADING;
- closed-5M scan cadence;
- decision thresholds;
- outcome-blind restrictions.

Execution/checkpoint metadata is excluded from the semantic result hash.
