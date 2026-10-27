# M37 Sesi 6 — in-place 1m FAST / 1W SWING observation inside existing owners (27 October 2026)

Status: **DONE_DEPLOYED_INERT_AND_VERIFIED / EXISTING-ONLY / BOTH OBSERVERS OFF**.

## Objective

Restore the S1-S4 functionality without violating the owner hard freeze discovered in S5. No new runtime module, service, timer, scheduler, state-sidecar directory, or decision owner is introduced.

## Existing-owner implementation

- `screener_v33/spot_v4/native_htf_structure_v1.py`: bounded closed-1W native structure builder inside the existing native structure owner.
- `scripts/spot_v4_final_qualification_v1.py`: bounded post-M19 FAST 1m and SWING 1W observation helpers live directly in the existing M19 runner. When explicitly opted in, results attach to the existing M19 `latest.json` as optional `conditional_timeframe_observations`; no separate runtime state path exists.
- `scripts/spot_v4_strategy_matrix_shadow_v1.py`: forwards the existing child CLI opt-ins only when the two environment switches are explicitly 1. Defaults remain OFF.
- `spot_v4_web/candidate_reconciliation.py`: exact-current projection helper lives in the existing M37 read model and reads the optional observation field from the M19 state it already consumes.
- Existing Web assets render verified `EXACT_CURRENT_OBSERVATIONAL` as `OBS ONLY`; this never renders READY/BUY authority.

## Safety and source acceptance

Exact Opportunity + Generation + Market Context + generation_seq + Entry Policy + Qualification identity is required. Lane authority comes only from exact M19 FAST/SWING. M10 remains globally 1W/1m unavailable; the observation is an M37 overlay only after exact M10/M19 current checks.

FAST reads at most 3 symbols x 1m; SWING at most 2 symbols x 1w. Both remain opt-in and OFF. Decision authority and execution effect remain NONE; READY/PAPER/Telegram/BE/LIVE mutations remain false.

Exact merged source: `4ae15ca3d6e7310005ad114c8eab4fc5303f2459` (PR #1705).
- focused regression: **114/114 PASS**;
- Python compile and Node syntax checks PASS;
- canonical governance PASS;
- documentation-sync PASS;
- no added runtime file; new files are tests/docs only.

The S5 ten broad-suite failures remain classified 10/10 as pre-existing baseline failures.

## Binance source

Official Binance Spot `GET /api/v3/klines` documents request weight 2 and supports both `1m` and `1w`. Implementation uses the existing governed `BinancePublicClient`/S8 broker path; no direct HTTP client was added.

## Production deployment receipt

Existing release-pin drop-in was edited in place after its previous version was backed up. No new systemd drop-in/service/timer was created.

- deployed BS release: `/opt/bottrade-spot/releases/4ae15ca3d6e7310005ad114c8eab4fc5303f2459`;
- deployed Web: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-m37-inplace-4ae15ca3-20261027`;
- previous BS rollback SHA: `71b1c5f4f5f5d4c35106d616a27a9cec5134c208`;
- previous Web rollback: `web-m36-coherence-5fd40ed9-20261026`;
- rollback receipt: `/opt/bottrade-spot/rollback/m37-inplace-4ae15ca3-20261027T020211Z`;
- source parity for six critical runtime files PASS;
- no `spot_v4_fast_conditional_1m_v1` or `spot_v4_swing_conditional_1w_v1` state directory exists.

Runtime flags:
- `SPOT_V4_FAST_1M_SHADOW_ENABLED=0`;
- `SPOT_V4_SWING_1W_SHADOW_ENABLED=0`.

## Natural-cycle acceptance

The existing timer launched the exact new executable naturally at 2026-10-27T02:06:00Z. It exited successfully at 02:08:08Z, approximately 128 seconds wall time.

Post-cycle:
- systemd Result=success / ExecMainStatus=0;
- Unified BS timer active/enabled;
- M19 evaluated at 02:07:58Z with 70 contexts;
- because flags were OFF, M19 did **not** contain `conditional_timeframe_observations` and the cycle journal contained no FAST-1m/SWING-1W observer marker;
- M21 evaluated at 02:08:02Z, `canonical_ready_current=2`, `live_order_change=false`;
- Web `/health` FRESH, decision_authority NONE;
- `/api/v3/live-root` returned 88 candidate rows and zero Primary-4 selection at the sampled read, with no weak padding;
- PAPER remained continuous: 3 active signals, 0 positions, 104 terminal at the post-cycle sample. This changed naturally from the pre-cutover sample; no ledger reset occurred.

## Remaining gate

**Do not enable either observer yet.** Broker/public-IP quota, 429/418 behavior, the M19 60-second child budget, and heavy-cycle cadence acceptance remain the next bounded task. The strict historical heavy-cycle <300s debt is not waived.

Final for this session: **DONE_DEPLOYED_INERT_AND_VERIFIED**.