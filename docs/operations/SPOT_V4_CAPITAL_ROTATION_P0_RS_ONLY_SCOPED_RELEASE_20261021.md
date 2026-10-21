# Capital Rotation — P0 RS-only scoped compatibility repair

Date: 2026-10-21. Scope: **Market Data & Intelligence #1, existing Capital Rotation sidecar only**.
Status: **AUDIT PASS; REPAIR STAGED; TEST PASS; DEPLOY HOLD** (root-source trust gate failed).

## User-locked procedure

**Audit → Repair → Test → Deploy → Verify**; every gate must PASS before the next one. If a gate fails, HOLD or rollback. Releases are **incremental**; no need to wait for all of P0–P6.

## Exact original and candidate

The original *root-owned* production files were observed at:
- `app/scripts/spot_v4_capital_rotation_shadow_v1.py`: SHA256 `5733295ce2f5ce9e7fe4c6222385c9ba0e167cb6858199e7de63da6be1a2a61f`.
- `app/screener_v33/spot_v4/capital_rotation_live_context_v1.py`: SHA256 `c548a459503b55b62a8078c511ad0a21cb64b2e6fc90179ad0dcdf9096341653`.

Git current Capital Rotation source is newer but incompatible with wholesale original-app replacement. The new staged source only:
1. Adds the **canonical `_rs_source_row` / `_index_rs_sources` functions** (copied verbatim from inspected Git source, strict closed bar/as-of/causal/900sec age validation).
2. Passes existing Unified Market Context `latest.json` from the original runner into the original live-context builder.
3. Makes RS live percentile based only on causally accepted 1H coin vs BTC values, exposes source status/provenance; live-context schema minor bump 1.0.0→1.1.0.
4. Does not alter original scoring code, sector-map aggregation, input collector, PAPER launcher, READY, BE, Telegram or order routing.

`scripts/ops/spot_v4_cr_p0_legacy_rs_stage_v1.py` only writes isolated QA copies under the operator-specified destination, **never writes `/app`**. It checks both active original SHA values, canonical source AST, unchanged unrelated functions and destination containment, and creates a manifest with exact candidate SHA. An untrusted staged source must never run as root as a production service.

## Audit/Repair/Test results — same real VPS snapshot/T0

At `2026-10-21T05:40:45Z` both original-runner and staged candidate were executed with identical existing VPS inputs / frozen evaluation time and separate output directories:

| Metric | Original | RS-only repair |
| --- | ---: | ---: |
| Universe | 390 | 390 |
| Sectors | 20 | 20 |
| Live RS score present | 0 | **68** |
| Rank, volume, structure, room, base, OI and buy-flow component differences | — | **0** |
| HYPER_ARMED | 11 | 12 |
| ROTATION_WATCH | 117 | 116 |
| READY/PAPER/BE/LIVE mutation flags | all false | all false |
| Other shadow state & downstream counts | baseline | otherwise unchanged |

The 1 state change is **research-only** and must not be presented as trading authority.

Tests: isolated stage code and causality negative cases (future/stale/unverified) **36/36 PASS** in focused suite. Before release, rerun the affected owner suites and frozen governance, document exact main/head SHA and runbook proof. Missing 7D candle cache and incomplete buy flow remain separate P0/P1 work; don't mark P1 done.

## Scoped deployment gate (must all pass)

- 1. Source pinning: committed trusted Git exact SHA; candidate hashes exactly match the reviewed stage manifest and original live source hashes remain original audited values. Change only two files above.
- 2. Root trust: never point the root PAPER launcher at a writable checkout. Copy candidate to root-owned temporary paths, `uid=0`, `gid=0`, file mode 0644/0755, checksum match, then atomic `os.replace`.
- 3. Backup/rollback: root-protected immutable original copies and checksums; tested restoration on a private copy. Record pre-state for Capital Rotation output and event log size/checksum before cutover; never delete/truncate append-only events as rollback.
- 4. Cycle isolation: only `spot-v4-canonical-signal-dev-paper-v1.timer` may be temporarily paused if approved, and only while preserving enabled state. Wait for `spot-v4-canonical-signal-dev-paper-v1.service` to finish naturally before replacing either file. Do not stop/kill an active PAPER writer. Always restore timer via `finally` even on failures.
- 5. Post-cutover natural cycle: API 8877 GET returns 200; no restart of Web; data `live_context.json` schema 1.1.0 with valid `rs_source_counts`, candidates show nonzero RS evidence for valid UMC overlap, `decision_authority=NONE`; inspect original service failure state and ensure immutable READY/PAPER/live-order paths unchanged.
- 6. If post-release accept fails: stop only affected timer, wait for active PAPER service to finish, atomically restore two original files, reenable timer, and verify original schema/HTTP/API and unchanged trade controls. Mark rollback; never fabricate acceptance.

### Hard HOLD rules

No deployment if systemd status/control not authorized, exact SHA mismatch, root immutable trust unproven, backup restore not validated, original writer cannot be drained, source regression/governance test fails, or no safe timer reenable/rollback path. Source QA success alone does not satisfy production deploy acceptance.

Note: no additional paid APIs, Binance requests, parallel collectors, scheduler or logical sector.

## 2026-10-21 deployment preflight: HOLD_UNTRUSTED_ROOT_SOURCE

Verified the root PAPER consumer loads this sidecar from `/home/coin_screener_v4_0_0_rc1_1/app`. SentinelX agent (effective UID 994) can write/rename within ALL four source parents below, including though target files are root-owned:

- `app`
- `app/scripts`
- `app/screener_v33`
- `app/screener_v33/spot_v4`

The candidate's one-shot `root_code_trust` gate therefore returns `deploy_allowed=false`. This is a **pre-existing original source-trust weakness**, not evidence that the staged RS repair created it. A root-owned file is not trusted while a nonroot user can replace its parent directory or file pathname.

**No production file, directory ACL, service unit, PAPER timer or output artifact was changed.** The release has not reached Deploy/Verify; no production rollback was needed.

Remediation is a **separately scoped original root-runtime trust repair**: inspect all original BS/PAPER/Web dependencies and ownerships, choose an immutable verified release path or a minimally authorized ACL transition with full compatibility/restore checks, prove nonroot cannot replace the root executable/import ancestry, then rerun this exact RS patch SHA gate. **Do not recursively chmod/chown original /app or blindly strip ACLs**, because other workflows may rely on those grants. Only then, after backup/rollback and active writer drain, can the already tested RS patch be deployed in isolation.

## 2026-10-21 P0.2 — Full original Python source-trust closure audit

The previous gate checked **only four writable parent directories**. That was insufficient: a root service can import an existing writable source or `__pycache__/*.pyc` even when its parent is made read-only. The corrected read-only gate inventories both existing code trees `app/scripts` and `app/screener_v33` (including `spot_v4`), plus root path ancestors, and denies source trust if any of these conditions hold: writable parent, writable `.py/.pyc/.so`, non-root-owned source file, group/world-writable source file, root execution of this non-root effective-permission audit, or symlink requiring independent trust review.

**Original VPS sample (SentinelX effective UID 994, 21 October 2026):**

- 923 Python / compiled Python / extension code files examined.
- 827 were directly writable by the SentinelX account.
- 495 had a non-root file owner.
- 760 had group/world write bits (not necessarily the same security identity); these categories overlap and **must not be summed**.
- 7 code ancestor/subdirectories were writable, including the four previously known parents and Python bytecode cache directories.
- The root PAPER service uses `/app/scripts/spot_v4_canonical_signal_dev_paper_v1.py` and imports from `/app/screener_v33`. Other systemd units also consume `/app`, some as root and some as `sentinelx`. Therefore a broad recursive ACL rewrite would be an **unreviewed cross-service change**, not a narrow Capital Rotation repair.

**Disposition:** original source trust is **not established**. The scoped RS repair remains staged with successful causal tests but **NO PRODUCTION DEPLOY**. Do not change the underlying root-managed timer, source tree permissions, or Web UI as a workaround.

**Next safe migration step (separate existing runtime owner/impact review, not a new market scanner):** inventory exact import closure, runtime data writes and original code consumers; build a root-owned, nonroot-nonwritable, exact-hash tested immutable source release; validate existing entrypoints, writable runtime state isolation, secrets and dependencies against the original PAPER service in a controlled isolated environment; stage backup and atomic/verified rollback; only after PASS perform minimal service-path cutover with a natural cycle and release receipt. The existing two-file RS graft can then be applied to the trusted original-compatible release. No paid API is required.

**PASS must be demonstrable, not assumed:** source-only tests or a successful app download do not satisfy deployed root code-source integrity, and fixing directory ACL alone would not satisfy the writable-`__init__.py` or bytecode checks.
