# S8 FAST Strength ← Sonar input repair — 2026-10-24

## Goal and boundary
Single issue: FAST Strength Ingress running under S8 receives missing Sonar and Fresh Rotation data. Preserve existing eligibility, source TTLs, canonical READY, Signal Dev PAPER, Binance LIVE and micro-protected boundaries.

## Audit (real VPS)
- `/var/lib/bottrade-spot-s8/bs/research/spot_v4_fast_strength_ingress_v1/latest.json` reported `source_freshness.sonar=TIMESTAMP_MISSING`, `source_freshness.fresh_rotation=TIMESTAMP_MISSING`, `source_freshness.micro=FRESH`; `counts.active=0`.
- S8 orchestrator `_run_fast_strength_ingress_sidecar` formerly passed only `--micro-latest`. Remaining script defaults pointed at protected legacy `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_attention_sonar_v1/latest.json` and old `/home/market-intelligence-research/fresh_rotation_top10_latest.json`.
- Active BS service has `User=spotv4bs`, `ProtectHome=yes`. Sonar observer output is root-owned, mode `0600`, under the legacy `/home` tree. Real Fresh Rotation lives at `/var/lib/bottrade-spot-s8/bs/research/spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json`.

## Repair implemented in Git
PR #1595 (merged commit `a313ac7206386d3eeef8cb43b7306c815873e411`) changes only the S8 orchestrator FAST ingress arguments:
- `--sonar-latest /var/lib/bottrade-spot-s8/bs/research/spot_v4_fast_strength_ingress_v1/sonar_input_latest.json` (dedicated future atomic handoff),
- `--fresh-rotation /var/lib/bottrade-spot-s8/bs/research/spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json`,
- retains the protected Micro source.
Legacy mode and existing age limits (Sonar 600s, Micro 180s, Rotation 1800s) unchanged.

## Acceptance so far
- Git code change: PASS; PR #1595 merged.
- Local VPS targeted test `tests/test_spot_v4_fast_strength_ingress_v1.py`: 10 PASS.
- AST/scope check for changed S8 invocation: PASS.
- **Production deployment: HOLD / NOT PERFORMED.**
- **Real S8 Sonar ingress freshness and candidate-flow acceptance: NOT VERIFIED.**
- No claim of DONE_DEPLOYED_AND_VERIFIED.

## Actual remaining work (same issue only)
1. Build an immutable Git-exact release that does not silently deploy unrelated main-vs-current active code drift. Active trusted BS release was `31262d57403dc3b0c34b75dfceecbe7d5494fa63`; Git merged HEAD differed by 197 files. Do not simply swap the complete release without affected code closure review.
2. Provision Sonar producer's narrow, atomic handoff of `latest.json` to the dedicated S8 FAST ingress file with `spotv4bs` read access. Do not open `ProtectHome`, move historical ledgers or relax freshness thresholds.
3. Controlled exact-SHA cutover with backup of systemd unit/drop-in and affected runtime state, rollback ready; preserve other producer/trading boundaries.
4. VPS verify the FAST ingress reports actual `sonar=FRESH` and `fresh_rotation=FRESH` from real timestamps and source snapshots. Verify candidate flow and stale-source rejection, and confirm no READY/PAPER/LIVE authority mutation.
5. Complete/update this documentation with actual runtime SHA, commands, acceptance evidence, rollback and natural cycle proof **after** deployment succeeds.

## Stop condition
Owner session hard timebox 20–30 minutes: stop without declaring success if deployment and VPS acceptance are unfinished. No new features or unrelated audits.
