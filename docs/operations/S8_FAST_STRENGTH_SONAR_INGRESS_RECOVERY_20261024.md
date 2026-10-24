# S8 FAST Strength ← Sonar input recovery — 2026-10-24

## Final result
**DONE_DEPLOYED_AND_VERIFIED for the scoped S8 input-path defect.**
Audit PASS → Repair PASS → Targeted tests PASS → Git-exact Deploy PASS → Real VPS BS-cycle Verify PASS → Git docs UPDATED.

The scoped fault was not Sonar's ranking logic: FAST Strength Ingress in the protected S8 BS service read the old `/home` Sonar path and legacy Fresh Rotation path, therefore reported `TIMESTAMP_MISSING` for both sources and `active=0`. The Sonar producer's read model remained available under protected root-owned observation state.

## Change and immutable runtime
- Source PR: https://github.com/Shingiwoo/bottrade-spot/pull/1595 (merged SHA `a313ac7206386d3eeef8cb43b7306c815873e411`).
- Exact Git-tracked release deployed: `34e8e60ecd2792e590d8c0541bcd867f1939bc51`; prior BS trusted release: `31262d57403dc3b0c34b75dfceecbe7d5494fa63`.
- S8-only `scripts/spot_v4_strategy_matrix_shadow_v1.py` now passes explicit paths to `spot_v4_fast_strength_ingress_v1.py`:
  - `--sonar-latest /var/lib/bottrade-spot-s8/bs/research/spot_v4_fast_strength_ingress_v1/sonar_input_latest.json`;
  - `--fresh-rotation /var/lib/bottrade-spot-s8/bs/research/spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json`;
  - keeps the trusted, protected Micro path `--micro-latest`.
- Sonar `spot-v4-dev-sonar-fresh.service` publishes its *successful* `latest.json` after `ExecStart`, using temp file → chmod 0644 → atomic mv to the BS-owned S8 ingress directory. This is a separate read-model handoff; the original Sonar state, forward ledgers and Web output are unchanged.
- No relaxation of Sonar / Micro / Fresh Rotation TTLs (600s / 180s / 1800s), `ProtectHome`, private network restrictions, or canonical READY/PAPER/LIVE authority.
- Only the ingress source args and Sonar post-success read-model handoff were changed; one S8 BS systemd drop-in pins the exact release, and one Sonar systemd drop-in adds the narrow handoff write path. The complete current Git release was used to preserve SHA parity; previous deploy-vs-main drift was inspected for affected core modules.

## VPS evidence
Host `vmi3305168`; time zone logs CEST (+02:00) / observed local operational times are seven hours ahead (WIB). Evidence timestamps use UTC where shown.
1. Initial audit: `FAST_STRENGTH.source_freshness.sonar=TIMESTAMP_MISSING`, `fresh_rotation=TIMESTAMP_MISSING`, `micro=FRESH`, `active=0`.
2. Immutable release staging: exact `git show` byte-for-byte match for orchestrator and root-owned code/venv. Targeted `test_spot_v4_fast_strength_ingress_v1.py` and `test_spot_v4_fast_strength_minute_refresh_v1.py`: **14 passed**; scoped AST source check PASS.
3. `systemd-analyze verify` for both units: no affected-unit errors (unrelated OS xfs CPUAccounting warnings).
4. Real user `spotv4bs` can read `sonar_input_latest.json` while BS retains `ProtectHome=yes`. A read-only FAST build using the real user and three sources returned four active candidates. An injected 601-second-old Sonar timestamp was rejected as `STALE` (negative test).
5. Sonar controlled service start on a source-preflight PASS: `Result=success`, `ExecMainStatus=0`, the service's new `ExecStartPost` published the handoff automatically; natural BS-success Sonar publication subsequently updated handoff again, at `2026-10-24T03:03:12Z` approx.
6. **Actual natural production BS cycle** started `2026-10-24T03:02:54Z`, ran with `SPOT_V4_S8_EXACT_MERGED_SHA=34e8e60...`, and **finished successfully at `2026-10-24T03:04:46Z`**. Journal showed `FAST_STRENGTH_INGRESS_SIDECAR.status=PASS` and `UNIFIED_OPPORTUNITY_SIDECAR.status=PASS`, with `ready_mutation=false`, `paper_mutation=false`, `live_order_change=false`.
7. Actual FAST snapshot `evaluated_at=2026-10-24T03:02:56.674504Z`: `sonar=FRESH` (age 116.796s), `micro=FRESH` (143.605s), `fresh_rotation=FRESH` (644.086s); `counts.active=4`, `episodes_opened=4`. Symbols: `HAEDALUSDT`, `REZUSDT`, `TIAUSDT`, `UMAUSDT`.
8. Actual Unified Opportunity at `2026-10-24T03:02:57.377791Z`: `fast_strength_active=4`, `fast_strength_only=2`, `union=66`. HAEDAL and REZ also present in Pure BS; TIA and UMA were FAST_STRENGTH-only candidates. This is discovery, **not READY or trading profitability evidence**.
9. Web `GET http://127.0.0.1:8877/api/v2/sonar` returned HTTP 200.

## Operational caveat (outside this input-path fix)
The *source producer* may separately enforce stricter freshness than FAST Strength. After the successful cycle above, a later Sonar `ExecCondition` returned `DEV_SONAR_SOURCE_FRESHNESS_HOLD` because BS Unified and Fresh Rotation's real captured timestamps did not meet the preflight's max 600-second stage gap. This is an intentional fail-closed observation-source condition, **not evidence that the new S8 ingress path broke**. When the Sonar snapshot exceeds 600 seconds, FAST Strength will reject it as `STALE`, not invent new pulses. This recovery does **not** assert Sonar is fresh every cycle or increase READY counts. No loosening of any source-freshness gates was attempted.

## Rollback
Backups: `/opt/bottrade-spot/rollback/s8-fast-strength-input-20261024/`, including pre-change unit concatenations and ingress/unified opportunity state. Under an operator-controlled cycle boundary, remove these **two** isolated overrides and reload systemd:
```bash
sudo rm -f /etc/systemd/system/spot-v4-unified-bs-v1.service.d/zzzz-fast-strength-input-20261024.conf
sudo rm -f /etc/systemd/system/spot-v4-dev-sonar-fresh.service.d/zzzz-sonar-s8-fast-input-publish-20261024.conf
sudo systemctl daemon-reload
```
The next BS invocation reverts to its previously pinned source unit. Do not blindly restore evolving state from backup while canonical jobs are running; if a state restoration becomes necessary, quiesce affected writers and reconcile subsequent legitimate events first. The extra S8 `sonar_input_latest.json` is inert to the rolled-back script and can be retained as observational evidence.

## Scope lock
No thresholds changed, no new strategy, no direct Binance requests, no Telegram/BE/READY/PAPER/LIVE mutation, no unrelated service changes. This is one completed input-availability repair. Ranking calibration and upstream Sonar continuity are separate potential future issues, not included here.
