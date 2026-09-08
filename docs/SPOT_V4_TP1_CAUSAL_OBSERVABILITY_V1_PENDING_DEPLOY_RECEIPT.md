# SPOT V4 TP1 Causal Observability V1 — Pending Deploy Receipt

Date: 2026-09-08

## Provenance

- Repository: `Shingiwoo/bottrade-spot`
- Branch: `research/spot-v4-tp1-causal-observability-v1-20260908`
- Parent/base SHA: `145a497ad7890ecaeffafed8acaf6cdf784acec9`
- Source implementation SHA: `fea51679372d46b99d8e68b525f09a55e9fb82ef`
- Source tree SHA: `68838449efb78932b6b6aaca564b9df4ae1914f5`
- Commit message: `feat(spot-v4): add causal TP1 observability sidecars`

## Exact changed blobs

- `screener_v33/spot_v4/structure_provenance_observability_v1.py` → `3cf94f204bfa51709769c1773c0fbe0e25c469fe`
- `screener_v33/spot_v4/tp1_causal_feature_snapshot_v1.py` → `d4081f67c8926100cbea094713f2be9cf435ce23`
- `screener_v33/spot_v4/multi_strategy_paper.py` → `01eeeb30b7e5387501c0557d9d1c2815763f7954`
- `scripts/spot_v4_tp1_causal_feature_snapshot_v1.py` → `d6b89b2259a272463f9cb1c76cc9303a4b101b6d`
- `tests/test_spot_v4_tp1_causal_observability_v1.py` → `cb2f1f55d0286645e305a24294a3bcd1ef7430f4`

The five GitHub blobs are byte-identical to the isolated stage files previously validated on the Spot runtime Python environment.

## Diff guard

Git compare `145a497a...` → `fea51679...`:

- ahead_by: 1
- behind_by: 0
- files changed: exactly 5
- `multi_strategy_paper.py`: +38 / -0
- structure provenance module: added
- TP1 causal feature module: added
- sidecar runner: added
- targeted tests: added

No unrelated file is part of the source implementation commit.

## Safety contract

- `execution_effect = NONE` for observability/feature sidecars
- READY mutation: NO
- strategy qualification mutation: NO
- paper execution mutation: NO
- Telegram mutation: NO
- live Binance order change: NO
- Market Intelligence restart: NO
- Futures touched: NO
- policy selection from outcomes: NO

`multi_strategy_paper.py` only adds point-in-time `structure_provenance` to frozen signal payloads. The payload is not consumed by admission, fill, TP, invalidation, Telegram, or live-order paths.

## Validation evidence

Prior isolated-stage targeted validation passed before Git object creation. Git object parity was then verified against the same stage using `git hash-object`, and all five generated GitHub blobs matched exactly.

A fresh post-commit runtime test was attempted after source commit creation, but the enrolled SentinelX host was offline. No runtime mutation or deploy was performed while the host was unreachable.

- fresh exact-commit runtime rerun: BLOCKED — `SENTINELX_AGENT_OFFLINE`
- controlled runtime deployment: PENDING
- forward sidecar activation: PENDING
- runtime hash parity receipt: PENDING

## Deployment rule

When the host is reachable again:

1. Re-run compile + targeted/related regression using the active Spot virtualenv.
2. Verify the five stage file Git blob hashes equal the source commit blobs above.
3. Inspect existing scheduler to avoid duplicate forward jobs.
4. Deploy the exact source files from `SOURCE_SHA=fea51679372d46b99d8e68b525f09a55e9fb82ef` only.
5. Do not modify READY, strategy policy, paper execution semantics, Telegram, or live order behavior.
6. Verify runtime SHA256/blob parity and positive-control output.
7. Record a final deployment receipt with exact runtime hashes and scheduler state.

This file is a provenance receipt only. It is not evidence that runtime deployment has completed.
