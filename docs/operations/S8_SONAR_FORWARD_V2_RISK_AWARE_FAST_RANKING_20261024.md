# S8 Sonar Forward V2 risk-aware ranking for FAST Strength — 2026-10-24

**Status: DONE_DEPLOYED_AND_VERIFIED** (rank-only research calibration; not a claim of improved live trading PnL).
**Scope:** one problem — improve *ordering/prioritization* of existing FAST Strength candidate rows from current Sonar evidence. Preserve eligibility, opportunity/episode identity, Sonar pulse generation, attention_score and state semantics, source freshness, READY/PAPER/LIVE authority, Telegram and orders.

## 1. Why this repair

Sonar uses `RESEARCH_V0` attention-score weights. In Forward V2, single higher attention scores were not consistently more predictive of a +4% move than evidence combinations. Prior admission-path repair PR #1595 already restored Sonar and Fresh Rotation inputs to S8. Do not confuse input restoration with the ranking calibration in this change.

Baseline `screener_v33/spot_v4/fast_strength_ingress_v1.py` sorted active candidates solely by descending `current_strength.attention_score`; this discards useful Sonar evidence flags already available on current rows. No historical prices/outcomes may enter runtime candidate decisions.

## 2. Forward V2 evidence and limits

Read-only dataset at `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_attention_sonar_v1/forward_v2_latest.json`; as of 2026-10-24 around 11:19 WIB: 40,691 pulse registrations, 40,559 resolved 180-minute milestones, deduped to 9,552 **first timely resolved pulses per opportunity** (180m `mfe_pct` and `mae_pct` available, milestone lateness ≤15m). No independent `decision_id` mapping; this dataset is **not actual order execution**.

Chronological cohort isolation by `pulse_at`:
- Development: Sep 28–Oct 2, 2026; 5,655 first pulses.
- Validation: Oct 3–5, 2026; 3,524 first pulses.
- Later sparse check: Oct 6–8, 2026; 373 first pulses (only 19 occupied hours). No suitably mature post-Oct-8 cohort for independent prospective validation.
- Ranking proxy: top **5 first pulses per occupied UTC hour**, fixed budget to compare rankings. Metrics: `hit4` (MFE≥4% within 180 minutes); `clean4` (MFE≥4% and MAE≥-2%); `risk2` (MAE<-2%). These extrema do NOT establish event ordering or executable profit.
- Development selection explored a small coefficient grid on development and validation periods. The sparse later check was inspected during exploration, **so do not call this an untouched prospective holdout**; results are exploratory and subject to selection bias.

| Cohort, hourly top 5 | Original clean4 | Calibrated clean4 | Original risk2 | Calibrated risk2 |
| --- | ---: | ---: | ---: | ---: |
| Development, 525 selections | 13.33% | 16.95% | 45.71% | 43.43% |
| Validation, 360 selections | 15.00% | 16.39% | 36.11% | 37.22% |
| Later sparse, 95 selections | 9/95 (9.47%) | 11/95 (11.58%) | 38/95 (40.00%) | 35/95 (36.84%) |

**Important caution:** adverse excursion risk slightly *worsened* on validation (36.11%→37.22%). Observational ranking improvement is not a trading-risk improvement guarantee, not robust enough to promote READY eligibility, and no actual trade conversion increase has been measured.

## 3. Exact implementation

Source PR [#1598](https://github.com/Shingiwoo/bottrade-spot/pull/1598), merged SHA `2e71f87d52cfce6481ebebd362ecf92eec11fa91`, exact same SHA deployed as `/opt/bottrade-spot/releases/2e71f87d52cfce6481ebebd362ecf92eec11fa91/app`.

Changed only `screener_v33/spot_v4/fast_strength_ingress_v1.py` and its targeted tests. New active-row observational key:
```text
calibrated_rank_score = attention_score
                      + 15 * SOURCE_OVERLAP
                      + 10 * WINDOW_ALIGNED_UP
                      + 10 * MICRO_PERSISTENCE_UP_5M
                      +  5 * MICRO_RANK_ACCEL_1M
                      -  5 * EARLY_RANK_ACCELERATION
```
Evidence flags are read *only from the currently freshness-approved Sonar snapshot*; stale/missing Sonar maps to empty flags. Row ordering is `(-calibrated_rank_score, -attention_score, symbol)`. Additive output properties: `ranking_profile=SONAR_FORWARD_V2_RISK_AWARE_TOP5_20261024`, `ranking_weights`, `ranking_affects_admission=false`, and `current_strength.calibrated_rank_score`. **No mutation to `attention_score`, Sonar states/pulses, active boolean, events, episode IDs, or any READY/PAPER/LIVE gates.** Existing Fresh Rotation and protected Micro sources unchanged.

No new Binance API calls and no change to Binance Spot API contracts. Official Binance Spot API [CHANGELOG](https://github.com/binance/binance-spot-api-docs/blob/master/CHANGELOG.md) was checked (last dated update shown: 2026-09-18); its REST/WebSocket/SBE notices do not require changes to this purely local rank-ordering code.

## 4. Acceptance and production evidence (VPS vmi3305168)

- Targeted tests: `tests/test_spot_v4_fast_strength_ingress_v1.py` and `tests/test_spot_v4_fast_strength_minute_refresh_v1.py`: **15 passed** against the Git-exact release. Included new positive priority-order test with identical admission and stale-Sonar negative test.
- Git-exact source/venv staged as immutable root-controlled release; `git show` verified relevant source bytes. Compared prior exact release `34e8e60ecd2792e590d8c0541bcd867f1939bc51` to new release: **only the FAST Strength module changed among active ingress/orchestrator/unified-opportunity code paths**.
- Configured `/etc/systemd/system/spot-v4-unified-bs-v1.service.d/zzzzz-fast-strength-ranking-20261024.conf` to pin new SHA, interpreter and working directory, preserving existing protected S8 state and previous Sonar input handoff. `systemctl daemon-reload`, verified effective `SPOT_V4_S8_EXACT_MERGED_SHA=2e71f87...`. No running BS process interrupted.
- First complete natural cycle using new release had stale Sonar and safely produced `active=0`. This is correct fail-closed behavior, not evidence of candidate quality.
- Real *read-only* comparison under `spotv4bs` using subsequent fresh Sonar, Micro and Fresh Rotation snapshots: prior vs new both reported **11 active**, exactly matching symbol sets, event counts and episode contexts. New release computed ranked priority scores. No state written by this comparison.
- **Second natural production cycle using new release:** started **2026-10-24 04:30:11 UTC** (11:30:11 WIB), finished **04:32:38 UTC** (11:32:38 WIB), `Result=success`, `ExecMainStatus=0`. Journal shows `FAST_STRENGTH_INGRESS_SIDECAR.status=PASS`, `UNIFIED_OPPORTUNITY_SIDECAR.status=PASS`, `ready_mutation=false`, `paper_mutation=false`, `live_order_change=false`.
- Actual `spot_v4_fast_strength_ingress_v1/latest.json`: `evaluated_at=2026-10-24T04:30:13.633706Z`, profile matches, `sonar=FRESH`, `fresh_rotation=FRESH`, `micro=STALE` (correctly rejected), **11 active / 11 opened**, calibrated scores on all active rows and sorted descending. `ranking_affects_admission=false`.
- Actual `spot_v4_unified_opportunity_v1/latest.json` at `2026-10-24T04:30:14.232757Z`: `fast_strength_active=11`, `fast_strength_only=7`, `union=72`, and each of the 11 FAST symbols is present in the Unified Opportunity records. Web Sonar API remained HTTP 200.
- No evidence provided or claimed for improved realized PnL or higher READY conversion.

## 5. Rollback

Backup path: `/opt/bottrade-spot/rollback/s8-sonar-forward-rank-20261024/`, containing prior concatenated BS systemd units and backup of ingress state. Previous production release was `34e8e60ecd2792e590d8c0541bcd867f1939bc51`.

At a cycle boundary only, revert **this rank calibration drop-in**, leaving the earlier successful source-input repair in place:
```bash
sudo rm -f /etc/systemd/system/spot-v4-unified-bs-v1.service.d/zzzzz-fast-strength-ranking-20261024.conf
sudo systemctl daemon-reload
sudo systemctl show spot-v4-unified-bs-v1.service -p Environment -p ExecStart --no-pager
```
The next BS invocation then uses the preceding pinned release. **Do not restore old mutable ingress state over current valid events while canonical writers are running**; ranking changed only row order/telemetry, so rollback normally requires no state restoration.

## 6. Scope lock / interpretation

This session implements one repair through Audit → Repair → Test → Deploy → Verify → Git Documentation. It is a **rank-ordering calibration for the FAST ingress read-model**, not a reweighting of Sonar's native `RESEARCH_V0` attention score and not a new trading strategy. Prospective proof of improved live trading outcomes remains unavailable. No further features, criteria, or upstream source freshness changes were included.
