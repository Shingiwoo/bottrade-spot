# M37 Sesi 6 — in-place 1m FAST / 1W SWING observation inside existing owners (27 October 2026)

Status: **SOURCE_ACCEPTANCE_CANDIDATE / EXISTING-ONLY / SHADOW OFF / NOT YET DEPLOYED**.

## Objective

Restore the S1-S4 functionality without violating the owner hard freeze discovered in S5. No new runtime module, service, timer, scheduler, state-sidecar directory, or decision owner is introduced.

## Existing-owner implementation

- `screener_v33/spot_v4/native_htf_structure_v1.py`: adds the bounded closed-1W native structure builder inside the existing native structure owner.
- `scripts/spot_v4_final_qualification_v1.py`: contains the bounded post-M19 FAST 1m and SWING 1W observation helpers directly in the existing M19 runner. When explicitly opted in, results are attached to the existing M19 `latest.json` as optional `conditional_timeframe_observations`; no separate runtime state path is created.
- `scripts/spot_v4_strategy_matrix_shadow_v1.py`: forwards the existing child CLI opt-ins only when the two environment switches are explicitly 1. Defaults remain OFF.
- `spot_v4_web/candidate_reconciliation.py`: contains the exact-current projection helper in the existing M37 read model and reads the optional observation field from the M19 state it already consumes.
- Existing Web assets render verified `EXACT_CURRENT_OBSERVATIONAL` as `OBS ONLY`; this never renders READY/BUY authority.

## Safety

Exact Opportunity + Generation + Market Context + generation_seq + Entry Policy + Qualification identity is required. Lane authority comes only from exact M19 FAST/SWING. M10 remains globally 1W/1m unavailable; the observation is an M37 overlay only after exact M10/M19 current checks.

FAST reads at most 3 symbols x 1m; SWING at most 2 symbols x 1w. Both are opt-in and default OFF. Decision authority and execution effect remain NONE; READY/PAPER/Telegram/BE/LIVE mutations remain false.

No runtime files are added. New files in this change are tests and this documentation only.

## Verification

- In-place focused regression: **114/114 PASS** after adding the existing-only ownership test.
- Python compile and Node syntax checks PASS.
- S11 TREE/BMT/DODO/ERA negative controls remain included.
- M37 selection is unchanged when optional observational evidence is present.
- The S5 ten broad-suite failures were already classified 10/10 as pre-existing baseline failures.
- Canonical governance and documentation-sync must PASS before merge.

## Binance source

Official Binance Spot `GET /api/v3/klines` documents request weight 2 and supports both `1m` and `1w`. The implementation continues to use the existing governed `BinancePublicClient`/S8 broker path; no direct HTTP client is added.

## Release boundary

This session does not enable the observations. Initial release, if merged, must keep:
- `SPOT_V4_FAST_1M_SHADOW_ENABLED=0`
- `SPOT_V4_SWING_1W_SHADOW_ENABLED=0`

Broker/cadence acceptance remains required before either switch becomes 1. Heavy-cycle strict <300s debt is not waived.

Rollback target before deployment remains BS `71b1c5f4f5f5d4c35106d616a27a9cec5134c208` and Web `web-m36-coherence-5fd40ed9-20261026`.
