# S8 candidate child credential-boundary repair — 2026-10-11

**Status:** Source-only S8 opt-in hardening and QA; **NOT** installed to production. Existing rooted release `db63782bb5658ef19440df016475489493fd12c3` remains immutable and running services remain on legacy Python. **NO S8 PAPER CUTOVER.**

## Accepted root V2 runtime attestation

The operator's root read-only `SPOT_S8_RUNTIME_ENTRYPOINT_PER_SERVICE_READONLY_V2` result at **2026-10-11T04:06:21.589588Z** confirms:

- Signal Dev: four required FAST/PAPER flags `MATCH`; correct script, interpreter argv, interpreter inode and UID=0; `VALID_RUNNING_LEGACY_PROCESS`.
- Unified BS: correct script, interpreter argv, interpreter inode and UID=0; `VALID_RUNNING_LEGACY_PROCESS`. The four FAST/PAPER flags are not directly required for this service.
- 74 sampled observations per unit over a 75-second interval.
- Trusted exact root source provenance: true.
- Candidate scheduled protected Micro, transitive exchange order capability, natural Sonar actionable → Generation Request → Generation → Qualification → READY → PAPER, and rollback: **NOT ATTESTED**. Exit `4` and `cutover_authorized=false` are intentional.

VPS SentinelX immediately afterwards confirmed both legacy timers active, both ExecStart still on legacy interpreter; Sonar 6 decisions / **0 actionable**.

## Identified security problem in exact db637 release

Read-only source/AST inspection and artificial (never real) fake credential values showed:

1. `scripts/spot_v4_s8_hotpath_opt_in_v1.py::candidate_child_environment` only removed `PYTHON*` and selected linker/startup variables. Synthetic `BINANCE_API_KEY`, `BINANCE_API_SECRET`, `TELEGRAM_BOT_TOKEN` remained in an S8 candidate child environment. This confirms **credential propagation capability**, not proof that any live API credentials are present on this host.
2. `scripts/spot_v4_strategy_matrix_shadow_v1.py` had **26 `subprocess.run` dispatch sites with no explicit `env` argument**, so a candidate Unified BS child would inherit ambient service environment.
3. The candidate `BinancePublicClient` implementation under `screener_v33/client.py` calls `requests.Session.get` for public data. The two direct `requests.post` calls in Signal Dev's entrypoint are Telegram send/edit routes. These bounded checks do **not** prove the entire transitive call graph lacks signed Binance TRADE capability.
4. Binance Spot REST documentation indicates `TRADE` endpoints are signed and require an appropriately permissioned API key; withholding known credentials is a useful defense-in-depth control, **not** a complete firewall or proof of order incapability.

## Narrow repair in this Git branch

- `scripts/spot_v4_s8_hotpath_opt_in_v1.py`: the **S8 candidate-only** child environment rejects variables whose names match known credential/secret/token/auth/private-key patterns while retaining non-secret runtime config, source-root `PYTHONPATH`, and existing Python/linker injection exclusions. This is a name-pattern filter, **not a complete allowlist**. Some unconventional secret environment names can bypass it; credentials may also be available through files.
- `scripts/spot_v4_strategy_matrix_shadow_v1.py`: introduce a **candidate-only local subprocess facade**. In opted-in S8 it constructs child environment using the same reviewed helper for all **26 existing `subprocess.run` sites**; when not opted-in, the normal unmodified stdlib subprocess path remains intact. No global `subprocess` monkeypatch or adjustment to the strategy / READY / WAIT / risk logic.
- `tests/test_spot_v4_s8_candidate_credential_child_boundary_v1.py`: artificial credentials denied, public/config flags retained, 26 dispatch sites preserved, candidate facade shares scrubbed env, owner collision rejected, legacy call sites unchanged.

## QA and provenance boundary

QA isolated under `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/qa_extract/app` with source files fetched directly from the Git branch. The existing **G2 trusted interpreter** was used as a *test interpreter only*; its root-owned source release was not modified.

- S8 candidate auth child-boundary, hotpath, code-root + strict frozen S7 targeted suites: **68/68 PASS**.
- Expanded 20-suite S8/G3/Micro/FAST/Sonar/S7/Canonical regression: **277/277 PASS**, 0 failures.
- No Binance signed endpoint request, no PAPER or LIVE order, no state writer, no service reload, no scheduler change, no restart, no ACL modification.

**Critical:** the old installed trusted release source SHA `db63782bb5658ef19440df016475489493fd12c3` does **not** include this Git change. Any future implementation of these corrections requires an independently pinned exact **new merge SHA**, with new root-protected source/interpreter provenance validation and safe rollback review. Do not point an S8 unit to an unverified Git branch or copy QA files into the installed root release.

## Remaining hard gates

- Name-pattern scrub is defense in depth only. Full credential/non-BE segregation, downstream subprocess and network TRADE hard-block, service privileges, and root-only secret-file access need independently validated fail-closed controls before PAPER cutover.
- New trusted release SHA, source hashes, dependency validation, root-only install and rollback receipts.
- Sustained single-owner natural protected Micro→FAST cadence across real scheduled cycles, not just previous controlled G3 two-round rehearsal.
- Fresh genuinely actionable Sonar → Generation Request → Generation → Qualification → READY → PAPER with exact causal identity, natural WAIT suppression. CHIP fixture remains historical only.

**Verdict: `ROOT_V2_LEGACY_PAPER_FLAGS_PASS__S8_OPTIN_ENV_CREDENTIAL_GAP_FOUND__DEFENSE_IN_DEPTH_PATCH_QA_277_PASS__NEW_RELEASE_REQUIRED__S8_NO_GO`.**

## Postmerge closure and runtime isolation

PR [#1081](https://github.com/Shingiwoo/bottrade-spot/pull/1081) **merged** on `main` as commit `3c4c972a3516df3ab2fba915e740165b1c2e3cd9`. This is the **new Git source revision**, **NOT** a trusted root release deployment. The prior candidate release `db63782bb5658ef19440df016475489493fd12c3` is still installed and immutable, and MUST NOT be mixed with the updated source.

A postmerge SentinelX check at **2026-10-11 04:17:17 UTC** confirms both existing legacy timers still `active`, both service ExecStart paths still point to legacy Python, the new release directory for `3c4c972...` is **absent**, and the previous rooted db637 candidate release remains present. **No PAPER cutover, no S8 opt-in, no root install** occurred.

Exact merged-source QA was performed premerge in an isolated source copy with old G2 interpreter; 20 affected S8/S7/G3 suites `277 passed`, and focused strict S7 / credential boundary `68 passed`. These are QA outcomes, NOT an attestation of deployed binary provenance for the new source revision.

**Security qualification:** the new credential-name screening is defensive filtering, not a complete allowlist or proof of no signed Binance TRADE capability. Unknown credential names, parent-side authority, credentials accessible from files and future child paths still demand an independent fail-closed capability boundary. Do not assign `PASS_TRANSITIVE_LIVE_BLOCK` to this repair. The historical CHIP case is not an executable order stimulus.

**Final:** `PR1081_MERGED_SOURCE_ONLY; S8_RUNTIME_LEGACY; NEW_TRUSTED_RELEASE_NOT_INSTALLED; S8_NO_GO`.
