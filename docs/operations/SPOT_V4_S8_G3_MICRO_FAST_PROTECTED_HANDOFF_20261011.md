# SPOT V4 S8 — G3 Protected Micro → FAST Source Handoff (2026-10-11)

Status: **SOURCE_QA_PASS, NOT DEPLOYED, S8 NO-GO**. This is a repair in the existing Micro Sonar / FAST Strength / Unified BS lane; **no new producer, scheduler, signal authority or shadow.**

## Goal, boundary, and context

G3 protected-state staging under `/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1` was accepted via operator PR #1072. However the merged S8 source release `be283fa96341a3cee5fc2bfcd6877699e547f0b3` still pointed the **UID980 Micro writer** to legacy `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1`, while FAST reads the same old `latest.json` by default. Merely granting ACLs would NOT provide the intended protected producer/consumer handoff.

The source-only repair connects the existing S8 protected path without touching actual operating services, mutation of the root-owned release, or the protected state contents. Legacy behavior is unchanged when `SPOT_V4_S8_TRUSTED_CODE_ROOT` is **unset**.

## Reviewed code changes

1. `scripts/spot_v4_micro_sonar_observer_v1.py`: optional explicit `--state-root` argument. Legacy default `STATE_ROOT` is unchanged; existing `build_live_snapshot` and atomic JSON writes are unchanged.
2. `scripts/spot_v4_s8_hotpath_opt_in_v1.py`: single approved protected Micro state locator `/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1/latest.json`, with fail-closed root-owner, basic DAC, regular-file/symlink and ancestry checks. This does NOT replace root operator's full ACL and file-provenance attestation.
3. `scripts/spot_v4_canonical_signal_dev_paper_v1.py`: only in exact S8 opt-in, the existing root-controlled subprocess still drops to `spotv4micro` UID980 with empty supplementary groups, scrubbed environment and release-local source but **explicitly writes to protected state**. The FAST one-minute sidecar reads `--micro-latest` from the same checked protected path. Missing/untrusted state returns `SKIP_S8_MICRO_PROTECTED_STATE_UNTRUSTED` and never substitutes the legacy packet.
4. `scripts/spot_v4_strategy_matrix_shadow_v1.py`: S8 Unified BS FAST refresh and Attention Sonar both read the same checked protected `latest.json` by explicit argument. Legacy no-opt-in paths remain unmodified.
5. Existing `test_spot_v4_s8_hotpath_opt_in_v1.py` simulated-extraction test harness updated to inject the new *mocked* path helper; exact protected `--state-root` argv is now asserted. `tests/test_spot_v4_s8_g3_micro_fast_handoff_v1.py` added as **offline regression only**, covering explicit Micro write to an isolated temp state, explicit FAST packet consumption, missing protected boundary rejection and S8/legacy call sites.

The observer, strength calculations, 120-second decision freshness threshold, Sonar quality criteria, strategy matrix, READY, PAPER, Telegram, BE and LIVE business rules **do not change**.

## QA and independent evidence

The base source was the immutable root-owned release `be283fa96341a3cee5fc2bfcd6877699e547f0b3/app`, **copied to nonproduction** `/mnt/spot/ext/tmp/spot-s8-g3-micro-fast-handoff-20261011/app`. Only the six files listed below changed there. Existing G2 root venv was used solely as test interpreter; no live Binance request or child root service was executed.

- Python compile (4 edited application sources): **PASS**.
- Nine-suite focused regression: **112 PASS**.
- Sixteen-suite expanded regression including FAST admission, Sonar generation, canonical READY, S8 release-path security: **234 PASS**, no FAIL.
- Legacy S7 frozen source/fixtures unchanged. No scheduler restarted, no service edited, S8 env flag not set.
- QA receipt: `/mnt/spot/ext/tmp/spot-s8-g3-micro-fast-handoff-20261011/s8_g3_handoff_qa_receipt.json`
- Receipt SHA256: `1d42cacea3c534280d30898b4f8bb56346ee0a848cb4196cdcf08c6b8edae891`

Exact QA file SHA256:
```text
275158a4516cdb35bf17c29a0edaf14e10771374637df8fc9639400f619863fb scripts/spot_v4_s8_hotpath_opt_in_v1.py
73652dd5fce5fd44600ef4724bbe4711a64f8af4d2671e042631e82ab7db1f66 scripts/spot_v4_micro_sonar_observer_v1.py
adb9a251dd02606100e6b5d2843920ebd15b35b568d8158a6268234b5f609e5e scripts/spot_v4_canonical_signal_dev_paper_v1.py
15c7724c508f1d207bd57eddc04ea4aca486cb2b937af924783338fc3f2d3119 scripts/spot_v4_strategy_matrix_shadow_v1.py
f7809e24a2e1d43435a111c6ff15715c406d9b982e327774704e63a447b17752 tests/test_spot_v4_s8_hotpath_opt_in_v1.py
0b747275b37b32895505e8f13273cb7175024c4f68af231d2b5c89334f085ba9 tests/test_spot_v4_s8_g3_micro_fast_handoff_v1.py
```

## Change-control declaration

- **SECTOR_OWNER:** Existing Micro Sonar observational source + FAST Strength Ingress consumer under BS and Unified BS.
- **CHANGE_TYPE:** PRECUTOVER_SOURCE_REPAIR, candidate-only.
- **CANONICAL_BEHAVIOR_CHANGE:** NO before S8 opt-in; candidate protected input location intentional and version-specific.
- **DIRECTLY_AFFECTED:** S8 Micro state writer and S8 FAST / Attention source selection.
- **INDIRECTLY_AFFECTED:** FAST observational ingress data freshness; no admission policy change.
- **INPUT_CONTRACT_CHANGE:** explicit candidate path `--state-root`, `--micro-latest` and `--micro-sonar-latest`.
- **OUTPUT_CONTRACT_CHANGE:** NO schema changes.
- **SCHEMA_VERSIONS:** unchanged.
- **RESEARCH/HOLDOUT:** offline synthetic Micro→FAST packet, 112 focused + 234 expanded tests. **Not natural forward evidence**.
- **FORWARD_VALIDATION:** NOT STARTED.
- **REPLACED_RULE:** S8 candidate old state path with reviewed protected state selection; legacy remains as before.
- **RETIRED_COMPONENTS:** none, no new components.
- **ROLLBACK:** revert this source-only PR. Runtime remains on unchanged root release.
- **DEPLOY_SHA:** NONE for this patch; previous immutable root release remains `be283fa...`.
- **RUNTIME_PARITY:** NOT ATTESTED FOR THIS SOURCE; original G1/G2 DO NOT transitively apply to a future merged SHA.
- **DOCUMENTATION_UPDATED:** YES, this file.

## Gates still mandatory before opt-in

1. Merge/review source, obtain **new exact merged Git SHA**, generate a new root-owned immutable release and source-manifest parity. The current `be283fa...` release does not contain these changes; it must NOT be edited in place.
2. Re-attest root-owned Python dependency provenance or a rigorously pin-matched promoted venv; verify UID980 can traverse/read release-local script/dependencies but cannot modify them; verify UID980 write to the protected state and UID994 exclusion. Snapshot/provenance hashes readable only via authorized root attestation.
3. Test complete protected **natural** Micro producer → observed minute cadence → FAST `micro_latest` provenance and age, including missing/corrupt input and no regression; no shadow producer or new timer. Freeze the legacy feed until an authorized, rollback-backed cutover is approved.
4. Exact root service ExecStart, effective PAPER-only/LIVE hard block, pre/post snapshot/rollback, old services/timers, no double producer and inherited env isolation checked. Prior frozen S7 test source lineage must be explicitly reconciled against the **new exact SHA**; historical fixture is never edited.
5. **Do not activate S8, mutate READY/PAPER, connect BE, or send LIVE orders** on these QA results alone.

**Session final:** `PASS_S8_G3_MICRO_FAST_SOURCE_QA_234_TESTS_NO_DEPLOY_S8_NO_GO`.

Additional negative-control coverage after initial 232-test QA: the protected Micro path validator also rejected synthetic symlink geometry and accepted exact root-owned UID980 state-file geometry using deterministic isolated filesystem metadata. Full expanded suite was rerun: **234/234 PASS**. No service was started.

## Additional post-review QA and CI status

Three additional unmodified regression suites were run on the same isolated candidate against the S8 trusted Python venv:

- `tests/test_spot_v4_micro_sonar_observer_systemd_v1.py`
- `tests/test_spot_v4_sonar_fast_qualification_v1.py`
- `tests/test_spot_v4_unified_attention_sonar_v1.py`

Result: **38/38 PASS**, 0 FAIL. Across 19 non-overlapping suites the evidence is **272/272 PASS**. The stored JSON receipt attests the previous 16-suite 234-test QA, while the additional 38-test result is documented separately here.

GitHub Actions branch SHA `aa027e9f0a3011abf1dfca23e31d48eb272d8406` returned **failure before test execution**: Documentation Sync run `38100205717` job `114354400468`, zero steps; Canonical Governance run `38100205716` job `114354400472`, zero steps. These checks are **NOT CI PASS** and do not negate locally executed QA. A future release must independently run the relevant governance gate and re-attest the eventual merged exact SHA.

No root staging, UID980 production child execution, live protected Micro packet refresh, runtime cutover, or PAPER/LIVE change has been performed for this source patch.

## Git main acceptance and deployment boundary

PR [#1073](https://github.com/Shingiwoo/bottrade-spot/pull/1073) merged into `main` as **`57e55a0c5cde94f1bf91f27d30b935ec1484ba76`**. Git main was independently fetched after merge and contains the new Micro `--state-root` argument and this operations note. Candidate application source was tested in an isolated copy, not installed in the production root release.

At 2026-10-11T00:59:25Z an independent SentinelX read-only postmerge VPS probe confirmed:
- The protected Micro directory still exists.
- Both existing service `ExecStart` declarations remain pinned to **legacy** Python; no S8 source was cut over.
- The old immutable root release `be283fa96341a3cee5fc2bfcd6877699e547f0b3` still has its **old** Micro script without the new `--state-root` option, confirming no in-place source mutation.

**Postmerge source gate:** `DONE_G3_PROTECTED_MICRO_FAST_SOURCE_GIT_MERGED_QA_272_PASS`.

**Production gate:** `S8_NO_GO`. The merged SHA above needs a separately provisioned root-owned immutable release, G2 dependency/source provenance validation, UID980 natural execution and protected packet freshness tests, validated prior-cycle FAST consumption, effective PAPER/LIVE hard-block and rollback preflight. Do not repoint systemd services or enable `SPOT_V4_S8_TRUSTED_CODE_ROOT` using the old release. GitHub-hosted workflows failed before executing steps; they are **not** a substitute for passing CI. Retain previous service source and original Micro state for rollback.
