# Capital Rotation V2 — Session 19 / E5B Small-N Observability

Date: 2026-10-08 WIB. Roadmap: PR #965, following E5A PR #989.
Baseline main: 33217d71418d5c8d132482d3b6778091894868da.
Scope: research metadata only; no actual score normalization.

## Five diagnostic fields (per sector)

| Field | Contract |
| --- | --- |
| effective_observed_n | integer; number of active sector members with a finite current return_30d_0 |
| sample_coverage | ratio/null; effective_observed_n / active configured sector members; null if no active members |
| small_n_confidence | NO_SAMPLE (N=0), LOW_N (1–3), PARTIAL_N (4–7), REFERENCE_MET (N>=8) |
| shrinkage_reference | object: reference_member_count=8, existing_coverage_factor, breadth_component_exponent=2, other_component_exponent=1, additional_shrinkage_applied=false |
| normalization_mode | E4_LEGACY_SCORE_UNCHANGED_E5B_OBSERVABILITY_ONLY |

Confidence is a sample-size reference tier only, not statistical confidence, performance validation, or entry authority.
Sample coverage is NOT the existing sector_coverage=min(N/8,1), nor 1H/4H/24H/7D source coverage.
A 4-member fully observed sector has sample_coverage=1.0, sector_coverage=0.5, and PARTIAL_N.
Only active configured members are in the denominator. Absent market returns are not substituted with zero.

## Schema and forwarding

SectorMap schema 1.4.0 -> 1.5.0; Shadow 1.7.0 -> 1.8.0.
Fields are emitted by Sector Map and forwarded through Shadow sectors, UI sector_map, UI summary top_sectors, and candidate sector metadata.
Scoring weights, percentile inputs, thresholds, sector states, candidate states, and downstream decisions remain unchanged.
E5A demonstrated breadth penalty already has a factor c^2 and other components c, where c=min(observed_n/8,1).
No additional shrinkage factor is applied by E5B.

## Test receipt

- Source branch test SHA: 82c133f85275f457362bd8a86fee3317e2c208da.
- Targeted and existing relevant tests: 41 PASS / 0 FAIL; E5A, E5B, Sector Map, and Shadow.
- Source: disposable SentinelX /tmp Git clone and isolated byte-identical capital_rotation_*.py modules.
- First incomplete isolated setup: 39 PASS / 2 import failures due to missing temporary runner modules.
- Corrected isolation: 41 PASS. Full repository regression NOT RUN.
- Same-input sector-strength/state/candidate-score/downstream parity: PASS in synthetic E5B paired fixture.
- No production packages, services, data, or scheduler modified.

## Runtime, authority, and next

- Git E4 merged, but SentinelX UI sector_map still lacked E4 fields at 2026-10-08 03:10 UTC.
- Historical deployment_receipt.json deploy_sha=66dcdae53a985991277a5a367ebf66f4fad1022b dated October 6.
- SOURCE_MERGE != RUNTIME_CUTOVER; E5B is not deployed.
- DECISION_AUTHORITY=NONE; EXECUTION_EFFECT=NONE.
- READY/PAPER/TELEGRAM/BE/LIVE_ORDER mutations=NO.
- No new network collector. No historical backfill. 7D remains unverified/stale.
- Rollback source parent: 33217d71418d5c8d132482d3b6778091894868da.
- NEXT SESSION: DQ1A, read-only D1/7D archive producer/freshness forensic before any producer repair.

## P0 E4/E5B Runtime Cutover Preflight — 2026-10-08 23:20–23:29 WIB

**Status: `BLOCKED_PREDEPLOY_MANIFEST_CONTRACT` (NOT DEPLOYED).** This is the completed read-only scope of Capital Rotation's first cutover-preparation session, not a renewed research feature, root archive fix, or claim of live profitability. Date and time are WIB.

### Git source, exact version and read-only tests

- Source-of-truth Git `main` audit SHA **`4b925a2788147f3147babb4afeda7d88ec6ef3ab`**. Sector Map `screener_v33/spot_v4/capital_rotation_sector_map_v1.py` Git blob **`8ca3aa45cdade0e927b39d3289687735dd5e472a`**, source schema **1.5.0**. Shadow `screener_v33/spot_v4/capital_rotation_shadow_v1.py` Git blob **`230d436adddb5f87dd34edb1453e0689b74e6648`**, schema **1.8.0**.
- Disposable isolated Git archive at this exact SHA; three target Git blob SHA matches PASS. Existing four targeted suites (`test_spot_v4_capital_rotation_e5b_small_n_observability.py`, `...e5a_small_n_audit.py`, `...sector_map_v1.py`, `...shadow_v1.py`) resulted **41 PASS / 0 FAIL**. This is NOT a full repo regression and does not certify production deployment.
- Read-only, in-memory same-source smoke against VPS's frozen Capital Rotation memory (465 rows), T10 PRIMARY taxonomy and existing live-context snapshot: new Sector Map schema **1.5.0**, 20 sector rows; new Shadow **1.8.0**, **390 candidates / 20 sectors**; 20/20 sector rows contain E4/E5B metadata. UI projections for `latest.json`, `sector_map.json`, `candidates.json`, `summary.json`, `health.json` generated in memory; no production writes. Decision authority NONE, no BE/READY/PAPER/LIVE mutation. With optional E4 market input omitted from this smoke, benchmark observations are null and 7D alt excess null for all 20; these are **missing-input semantics**, NOT proof of live 1H/4H/24H market coverage.

### VPS observed runtime remains older

- `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_capital_rotation_v1` sector_map + shadow output **schema 1.0.0** at approx **23:23 WIB**; 390 candidates / 20 sectors / taxonomy coverage 100%, but E4 `alt_universe_benchmark` and E5B `small_n_confidence` **absent**. Current sector-map source SHA256 `3f74f955dd783a453035b04019f5f8b5e0153b2995d4521fe4f5b3955c178b66`; current Shadow SHA256 `908c8de996389a68bb51031da334a51e547e0ff9f086e9dd63564c3ebab3b429`. Both differ from Git.
- Runtime lacks **six** required `screener_v33/spot_v4/capital_rotation_*.py` modules directly imported by source's `scripts/spot_v4_capital_rotation_shadow_v1.py`: `base_adapter_v1.py`, `daily_return_cache_v1.py`, `flow_adapter_v1.py`, `oi_adapter_v1.py`, `room_adapter_v1.py`, and `structure_adapter_v1.py`. Existing Source `screener_v33/spot_v4/capital_rotation_scoring_v1.py`, `...live_context_v1.py`, and `scripts/spot_v4_capital_rotation_shadow_v1.py` are also Git-blob mismatches.
- Historical `deployment_receipt.json` reports SHA `66dcdae53a985991277a5a367ebf66f4fad1022b`, `PASS_SHADOW_BACKEND_UI_VALIDATED_PRESENTATION_NOT_CUTOVER` as of Oct 6. Validation summary is from Oct 7; it does not prove current E5B forward performance.

### Deployment blocker and exact next task

- Existing Git deploy script `deploy/spot_v4_capital_rotation_v1/cutover.sh` hardcodes **16 APP_RELS** and omits **all six** required direct imports above. Its predeploy `TEST_RELS` omits dedicated E5A/E5B tests. It fetches a fixed old branch `docs/bs-capital-rotation-v1-20261006`, not pinned current `main`, and deploys a broad app/presentation + temporarily stops/restarts services; it **requires root**.
- Host's current `/home/bottrade-spot-sync` is stale on a Sep 16 feature branch at `19428752c9bc23ba4de57a9330b7a57b1c46fa4e`, and `git cat-file` there could not resolve the new exact SHA. `sentinelx` has no sudo permission for this cutover. Therefore **do not invoke old cutover script or deploy isolated SectorMap files**. A partial deployment would break imports and rollback/READY/PAPER safety.
- Next bounded session (max 20 min; one fix PR): repair the **existing cutover manifest and exact SHA fetch/provenance**, include six source dependencies and E5A/E5B regression suites; add a no-mutation preflight/static-contract test for required imports. Review root, presentation, PAPER timer, demo-only BE safety and rollback ordering; do not invent a new runner/producer or unrelated scope. Run focused tests from exact SHA. **Then STOP** pending separately approved root cutover if preflight passes.
- Later cutover session (max 20 min): require backup, exact deployment SHA/installed hashes, safe quiescing, rollback receipt, runtime SectorMap=1.5.0, Shadow=1.8.0, 390 active candidates, 20 sectors, taxonomy 100%, expected E4/E5B fields in all projected surfaces, 7D `UNAVAILABLE/null` when archive stale, no scorer/state/READY authority change. Abort and rollback on import/dependency/schema/health failure. DQ1B remains WAIT_RESOURCE and separate; A2 OPERATIONAL_DONE.
- Forward validation is a **distinct milestone** (lead time, false rotation, missed movers, precision/recall versus baseline); neither Git test PASS nor a successful cutover proves profitability.

**Audit verdict:** `CAPITAL_ROTATION_E4_E5B_SOURCE_TEST_PASS / RUNTIME_V1_STALE / CUTOVER_MANIFEST_BLOCKED / NO_PRODUCTION_MUTATION`. Avoid additional feature development until deployment and acceptance are complete.

## Session 2 — E4/E5B cutover manifest repair and source regression (2026-10-09 ~04:55–05:02 WIB)

**Scope:** repair the EXISTING `deploy/spot_v4_capital_rotation_v1/cutover.sh` and its EXISTING deploy tests; no new feature, daemon/collector, score, order, API request, or runtime mutation. This supersedes the earlier 2026-10-08 `BLOCKED_PREDEPLOY_MANIFEST_CONTRACT` status for the **source manifest only**.

- New source branch: `fix/capital-rotation-cutover-manifest-e4-e5b-20261009` based on last merged preflight `c89521b44952b992abf0360331d62e36d632ba8a`.
- APP_RELS **16 -> 22**: add `capital_rotation_base_adapter_v1.py`, `capital_rotation_daily_return_cache_v1.py`, `capital_rotation_flow_adapter_v1.py`, `capital_rotation_oi_adapter_v1.py`, `capital_rotation_room_adapter_v1.py`, `capital_rotation_structure_adapter_v1.py`. All are existing Git modules imported by the current Shadow runner. Static AST transitive closure on the exact Git source shows **11 relevant Python files, all now included** in install manifest; no uncovered missing runtime capital_rotation module.
- TEST_RELS **18 -> 26**: add six corresponding adapter/cache suites plus E5A and E5B small-N observation suites. Preserve existing UI, taxonomy, replay, safety and demo-only BE checks.
- Replace fixed stale branch fetch (`docs/bs-capital-rotation-v1-20261006`) with `gitc fetch --no-tags origin main`; validate the 40-char requested SHA exists and **is an ancestor of the fetched canonical `main`** via `gitc merge-base --is-ancestor "$SHA" FETCH_HEAD`. Crucially, staging and installation continue from ONLY the exact operator-supplied SHA; original script blob-at-SHA guard remains mandatory. Stale local worktree HEAD must not determine deployed source.
- Add fail-closed first-cycle smoke gate to the existing root cutover acceptance block: `Shadow.schema_version=1.8.0`, 20 sectors, 390 candidates, T10 coverage 100%, and `small_n_confidence`, `sector_excess_vs_alt_universe`, and `breadth_velocity` in each projected sector. Existing authority NONE, order/READY/PAPER/Telegram/BE safety gates and original backup/rollback paths remain unchanged.
- Add four source-level tests: parse APP_RELS and compare to all current Python `ImportFrom` direct imports; enforce new test manifest and file existence; fail closed on non-main SHA/ref; enforce E4/E5B acceptance invariants. No test invokes the root cutover.
- Verified on the VPS **in a disposable exact-SHA Git archive**, not the stale `/home/bottrade-spot-sync` feature checkout: `bash -n` **PASS**; 5 focused modules **53 PASS**; all **26 TEST_RELS suites 185 PASS / 1 SKIP**, zero failures (the 53 are included within the 185). No full-repository regression is claimed.
- Read-only VPS operator guard snapshots: Unified BS/PAPER/web service prerequisites all active; demo BE intake reports `EXECUTION_ENV=demo`, both live flags false, both live-order blocks true, `PrivateNetwork=yes`, `RestrictAddressFamilies=AF_UNIX`, service user `bottrade-execute`; no additional enabled live-capable BE timers. Actual root preflight and web restart safety still require a controlled cutover window.
- **NOT DEPLOYED:** Capital Rotation output is still Sector Map=1.0.0 / Shadow=1.0.0, 390 candidates, 20 sectors; runtime does not yet contain E4/E5B fields. `/home/bottrade-spot-sync` remains at SHA `19428752c9bc23ba4de57a9330b7a57b1c46fa4e`; root execution of the cutover has not happened.

**Milestone verdict: `CUTOVER_SCRIPT_SOURCE_HARDENED_TEST_PASS / WAIT_ROOT_CONTROLLED_CUTOVER / NO_RUNTIME_MUTATION`.** The next bounded session must separately verify the newest merged SHA, root permissions, disk/memory/web and timer safety, existing deployment/rollback receipt path, then run the existing root cutover ONLY if all gates pass; otherwise STOP and report an actionable operator blocker. Keep 7D archive `UNAVAILABLE/null` until DQ1B is separately recovered, and keep A2 `OPERATIONAL_DONE`. A successful cutover still does not establish signal profitability.
