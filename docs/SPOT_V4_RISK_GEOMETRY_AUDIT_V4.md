# SPOT V4 Risk-Only Geometry Audit V4

Status: **research-only / read-only**.

V3 showed that relaxing `TRIGGER` or `ROOM` would degrade TP1 quality. The only
remaining single-blocker cohort is `RISK`.

This audit does **not** relax the risk cap and does **not** invent a new stop.
It inspects only the point-in-time structural support candidates already built
by the V6 execution-support hierarchy.

## Questions

1. For each accepted, baseline-non-READY, `RISK`-only generation, what is the
   minimum structural risk among accepted+mature support candidates?
2. How far above the unchanged mode risk cap is that minimum risk?
3. Is the excess an epsilon/boundary issue or a material geometry issue?
4. Does any within-cap candidate exist despite the selector reporting
   `EXECUTION_SUPPORT_OUTSIDE_RISK_CAP`? If yes, that is a selector invariant
   violation and must be fixed before any strategy discussion.

## Gap classes

- `EPSILON_BOUNDARY`: <= 1e-9 percentage points above cap.
- `NARROW_0_TO_0P25`: > 0 and <= 0.25 percentage points above cap.
- `MODERATE_0P25_TO_1P0`: > 0.25 and <= 1.0 percentage points above cap.
- `MATERIAL_GT_1P0`: > 1.0 percentage points above cap.

## V4 helper-name hotfix

The first VPS targeted run exposed a dependency API mismatch in the research
harness: V3 exports `refined_blockers(...)`, while the initial V4 script and its
tests referenced the stale name `refined_blocker_categories(...)`.

The hotfix changes only that dependency call and the corresponding monkeypatch
names in the V4 tests. No blocker classification rule, risk geometry, support
selection, threshold, stop buffer, or production behavior is changed.

## Safety

The audit changes none of the following:

- canonical READY;
- risk cap;
- stop buffer;
- room gate;
- trigger gate;
- SMC gate;
- support policy;
- executor or Telegram;
- v3.3.35 runtime state or 168-hour acceptance.

No future outcome is used to choose a support candidate.

## Decision rule

- If the cohort is dominated by `MATERIAL_GT_1P0`, keep the current risk cap and
  reject risk relaxation as a Spot V4 promotion strategy.
- If a meaningful subset is `EPSILON_BOUNDARY` or very narrow, audit numeric
  precision / stop-buffer geometry before considering any policy change.
- `SELECTOR_INVARIANT_VIOLATION_COUNT` must remain zero.
