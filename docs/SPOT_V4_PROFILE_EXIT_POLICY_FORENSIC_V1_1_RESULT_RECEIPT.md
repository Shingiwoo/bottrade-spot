# SPOT V4 — PROFILE EXIT POLICY FORENSIC V1.1 RESULT RECEIPT

Date: 2026-09-08
Task: `SPOT_V4_PROFILE_EXIT_POLICY_FORENSIC_V1`
Classification: `RESEARCH_ONLY / RETROSPECTIVE`

## Git provenance

- research branch: `research/spot-v4-profile-exit-policy-forensic-v1-20260908`
- implementation commit: `bf19ad37ca7ac726441f84a7ea3a5aeacc93a5e5`
- implementation tree: `f2bff164f206522f33b351393c640ae5e18d889f`
- parent: `a69a009afa21f6b09ea8281eb096aaae6e0d15e7`

## Approved policy set

Only:

- A = `A_FULL_TP1` = 100 / 0 / 0
- B = `B_60_20_20` = 60 / 20 / 20 — baseline
- C = `C_50_20_30` = 50 / 20 / 30
- D = `D_40_30_30` = 40 / 30 / 30
- E = `E_30_30_40` = 30 / 30 / 40
- G = `G_ADAPTIVE_TP_LADDER`

`F_20_20_60` is removed.

## Targeted validation

- Python compile: PASS
- policy/semantic assert tests: `9 PASS`
- exact A/B/C/D/E/G policy-set assertion: PASS
- F absence assertion: PASS
- TP2 -> next-bar BE semantics: PASS
- same-bar stop/target fail-closed semantics: PASS
- management-independent TP1-only structural labels: PASS
- causal hierarchical selector fallback: PASS

The active runtime venv does not contain pytest, therefore the targeted test module was loaded with the same runtime Python and all `test_*` callables were invoked directly. No package installation or runtime mutation was performed.

## Denominator

- frozen snapshots: `147`
- finalized/scored resolved expected: `137`
- replayed: `137`
- coverage: `100.0%`
- TP1_FIRST: `50`
- STOP_FIRST/direct failure: `87`

The earlier 129/137 coverage defect was removed by fetching only the required raw `5m` path through paginated Binance historical klines instead of the unrelated multi-timeframe helper.

## Movement labels

- DIRECT_FAILURE: `87`
- MAJOR_EXPANSION: `16`
- MULTI_STAGE_RUNNER: `5`
- SHORT_CONTINUATION: `8`
- SWING_DELAYED_RUNNER: `7`
- TP1_ONLY_NO_FOLLOW_THROUGH_ENTRY_GIVEBACK: `5`
- TP1_ONLY_NO_FOLLOW_THROUGH_STOP_GIVEBACK: `9`

No STALL or HOLDING_STRENGTH observations were present in this finalized cohort.

## Normalized fixed-notional policy comparison

These are sums/metrics of normalized per-trade fixed-$100 returns, NOT portfolio ROI.

| Policy | Net return sum | Expectancy | Profit Factor | Max DD |
|---|---:|---:|---:|---:|
| A | 40.637353 | 0.296623% | 1.194398 | 29.060914% |
| B | 78.018416 | 0.569477% | 1.373219 | 24.767329% |
| C | 88.455758 | 0.645662% | 1.423148 | 25.138847% |
| D | 96.708952 | 0.705905% | 1.462629 | 24.797655% |
| E | 107.146293 | 0.782090% | 1.498967 | 25.206858% |
| G | 58.198479 | 0.424806% | 1.257690 | 33.572836% |

The all-sample ranking is descriptive only and is not sufficient for policy promotion.

## Hindsight profile oracle — research ceiling only

- DIRECT_FAILURE -> `INVARIANT_CANONICAL_STOP`
- MAJOR_EXPANSION (`N=16`) -> `G_ADAPTIVE_TP_LADDER`
- MULTI_STAGE_RUNNER (`N=5`) -> `G_ADAPTIVE_TP_LADDER`
- SHORT_CONTINUATION (`N=8`) -> `D_40_30_30`
- SWING_DELAYED_RUNNER (`N=7`) -> `A_FULL_TP1`
- TP1_ONLY_NO_FOLLOW_THROUGH_STOP_GIVEBACK (`N=9`) -> `A_FULL_TP1`
- TP1_ONLY_NO_FOLLOW_THROUGH_ENTRY_GIVEBACK (`N=5`) -> `E_30_30_40`

Oracle profile normalized total: `188.043865`
Universal B normalized total: `78.018416`
Oracle uplift: `+110.025449` percentage-points.

This oracle uses mature future-path labels and is explicitly production-ineligible.

## Causal chronological holdout

TP1-achieved sample: `50`

- train: first `35`
- holdout: latest `15`

The first causal selector uses only frozen target profile/depth, time-to-TP1 and pre-TP1 MAE/R.

Training period preferred E globally, but the latest holdout behaved differently:

| Policy | Holdout total |
|---|---:|
| A | 74.448206 |
| B | 58.584095 |
| C | 53.245699 |
| D | 50.652038 |
| E | 45.313643 |
| G | 37.739905 |

The trained selector chose E for all 15 holdout rows:

- selected total: `45.313643`
- baseline B total: `58.584095`
- delta vs B: `-13.270452`

This demonstrates non-stationarity/regime drift and proves the current four-feature causal selector is insufficient.

## Final report

Runtime research evidence path:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_profile_exit_policy_forensic_v1/latest_summary_a_b_c_d_e_g_v1_1.json`

SHA256:

`1a8139eb36fff887179b2a1cba7d350a8b5904e82b529fae06b959badaceca49`

## Verdict

`RECOMMENDATION=HOLD_PROFILE_EXIT_POLICY_RESEARCH`

Reason:

- denominator coverage is now complete;
- hindsight/oracle profile separation is large;
- but causal chronological OOS does not beat baseline B.

Therefore:

- profile-specific exit remains promising research;
- no profile-specific exit policy is promoted;
- active B 60/20/20 baseline is not mutated by this task;
- no READY/paper/Telegram/strategy/live-order changes are allowed from this result.

## Safety receipt

- STRATEGY_MUTATION=NO
- ENTRY_PLANNER_MUTATION=NO
- READY_MUTATION=NO
- PAPER_MUTATION=NO
- TELEGRAM_MUTATION=NO
- MI_RESTART=NO
- FUTURES_TOUCHED=NO
- LIVE_ORDER_CHANGE=NO
