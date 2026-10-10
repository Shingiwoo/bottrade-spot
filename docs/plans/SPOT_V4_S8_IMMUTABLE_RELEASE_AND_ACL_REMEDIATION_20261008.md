# Spot V4 S8 — Root-Code ACL Trust Boundary & Immutable Release Plan

**State:** DESIGN ONLY / `NO_DEPLOY` — S8R-4H (2026-10-08 UTC).  
**Scope:** `Shingiwoo/bottrade-spot` BS; preserve BE ownership of exchange execution.  
**Source:** merged S8 S1–S7 #942 `0e964f822a0e43780b243b5b06d51778a0139f5d`; PR #988 recovery DRAFT.  
**Active runtime:** `/home/coin_screener_v4_0_0_rc1_1` declares global `SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d` (rolled-back). No S8 deployment accepted.

## 1. Evidence verified on the actual VPS

Read-only SentinelX `uid=994` inspected the filesystem's **effective `os.access`** and **`getfacl -cp`** for selected paths; systemd `show` for two root services. Source files, ACLs, timers, state and credentials were **not changed**.

| Object | Verified finding |
|---|---|
| `app` | root:root, mode 0775, explicit `user:sentinelx:rwx` and inherited default ACL for SentinelX |
| `app/scripts` | root:root, mode 0770; `user:sentinelx:rwx` and `user:svpsa-agent:rwx`, both inherited as defaults; nonroot can replace directory entries |
| `app/screener_v33` and `.../spot_v4` | root:root, mode 0775; named SentinelX and SVPSA-agent write ACLs and default ACLs |
| Unified BS entrypoint `scripts/spot_v4_strategy_matrix_shadow_v1.py` | owned by uid 994, mode 0660; nonroot auditor can **write file and replace via parent** |
| Signal Dev entrypoint `scripts/spot_v4_canonical_signal_dev_paper_v1.py` | root:root mode 0755 and not directly writable by uid 994; **parent allows atomic pathname replacement** |
| `screener_v33/client.py` | root:root mode 0664; SentinelX can write it via ACL |
| Source-tree `scripts/**/*.py` + `screener_v33/**/*.py` | 471 total, 219 owned by uid 994, 433 effectively writable by uid 994 (inventory, not import-graph proof) |
| Service identity / sandbox | both `User=root`, `ProtectSystem=no`, `ProtectHome=no`, `NoNewPrivileges=yes`; no `ReadOnlyPaths` or `ReadWritePaths` configured |
| Host `/opt` | root:root 0755, nonroot **not** writable; `/opt/bottrade-spot` **does not exist** yet |
| Writable operational paths | `/home/coin_screener_v4_0_0_rc1_1/research` and `/mnt/spot/ext` writable by SentinelX; must remain separate from trusted executable code |
| Git checkout | `/home/bottrade-spot-sync` root:root 0755 and not writable by auditor; Git source and runtime **are not identical** |

A named ACL principal's effective access is limited by `mask::` (except file owner); **default ACLs on directories** can regrant write to future descendants. Checking mode alone, or checking the child file without the parent's rename/write permissions, is insufficient. The audit does **not** allege malicious modifications, and cannot infer no malicious modifications from matching Git hashes.

Read-only tools stored on PR #988:
- `scripts/spot_v4_s8_runtime_code_trust_boundary_readonly_v1.py`: effective auditor write + pathname replace checks.
- `scripts/spot_v4_s8_root_source_acl_readonly_v1.py`: named/default ACLs, owner/mode, file/parent, root systemd units, importer trees, fail-closed `exit 4`.
- `scripts/spot_v4_s8_exchange_order_boundary_readonly_v1.py`: **inconclusive** static order reachability; cannot prove NO LIVE order.

## 2. Architectural correction, not a live change

Treat three classes of assets distinctly:

```text
GIT ORIGIN (reviewed PR, exact immutable SHA)
  |
  +--> isolated build/stage (can be writable; NEVER root runtime import path)
  |
  +--> root-owned trusted release
       /opt/bottrade-spot/releases/<EXACT_MERGED_SHA>/app
       /opt/bottrade-spot/releases/<EXACT_MERGED_SHA>/manifest.sha256
       root-controlled parent directories (nonroot cannot unlink/rename)
       owner root:root, code dirs 0755, source files 0644 / required executable 0755
       NO named/default ACL granting writes to sentinelx/svpsa-agent
       NO mutable PYTHONPATH entries / unverified .pth / writable site-packages
  |
  +--> root-controlled activation pointer (only after validated quiesce + approval)
       +--> two systemd unit ExecStart/WorkingDirectory/PYTHONPATH references
       +--> revision-aware sidecar/module parity contracts

MUTABLE STATE (outside trusted release):
  /home/coin_screener_v4_0_0_rc1_1/research
  /home/coin_screener_v4_0_0_rc1_1/state
  /home/coin_screener_v4_0_0_rc1_1/logs
  /mnt/spot/ext (staging/audit/backups; NEVER imported by root unit as code)
  root-only .env credential sources (mode 0600, NOT copied into Git/release)
```

**Important blocker:** Current repo still contains hardcoded paths to the existing runtime. Exact #942 source inventory yielded **10 files** referencing `.../app`, **121 files** referencing `/home/coin_screener_v4_0_0_rc1_1`, **16** referencing `/mnt/spot/ext`, and **14** referencing `/mnt/bottrade-data` across `scripts` and `screener_v33`. Counts overlap. Not all references imply a deployment blocker; each *executed* file reference must be classified as trusted-code lookup, state/data, env/secret, or forensic artifact. **Do not merely point systemd to `/opt` and assume an isolated release is active.** Imports, subprocess runner targets and `_bootstrap_env` can fall back to mutable old paths.

Alternate shorter-term remediation is a *controlled root-owned mirror at the existing import path* only after audited tooling changes. It is not acceptable to preserve nonroot ACL on the code and call a read-only systemd mount immutable; the deployment/updater account and nonroot replacement paths must be separated.

## 3. Required future preflight (next session; no execution now)

1. **Operator root metadata attestation** (read-only): `getfacl -cp` and `namei -l` for all ancestral directories, both exact entrypoints, `screener_v33`, python interpreter, dependency `site-packages`, .pth/import hooks and declared `PYTHONPATH`. Report permissions/ACL only; never print `.env` contents or tokens. Include separately `sentinelx` and `svpsa-agent` principals.
2. **Source/data dependency matrix**: resolve each scheduler subprocess target and runtime path override; confirm no code/entrypoint/dynamic importer under writable state or staging. Set up an independent namespace of explicit `TRUSTED_CODE_ROOT` versus `MUTABLE_RUNTIME_ROOT`, without changing strategy/quality thresholds.
3. **Read-only root-controlled staging design**: production release must be constructed from a reviewed **merged exact SHA**, not a DRAFT branch HEAD. Verify every module against Git blob manifest, no symlinks to mutable paths, root-controlled ancestors, no named ACL write grants/default inheritance, and low-privilege ops readers cannot replace files. Any new `.venv`/wheel must be pinned and independently verified.
4. **Full targeted regression + sidecar parity** in isolated candidate (genuine `pytest`, S2–S7, #865, #916, 2026-10-08 PR #988 tests); verify all subprocesses use candidate release, never mutable `app` fallback.
5. **Privilege minimization / systemd hardening review**: consider `ProtectSystem=strict` with exact writable state/log allowlist, `ProtectHome` compatible with existing runtime only if tested, and eventually an unprivileged `User=` with minimum data access. systemd docs: https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html and https://github.com/systemd/systemd/blob/main/man/systemd.exec.xml. `NoNewPrivileges=yes` alone does not prevent root writing to writable source or a nonroot replacement before execution. `ReadWritePaths` grants exceptions *inside the unit's mount namespace*; it does not repair host ACLs.
6. **Backup + rollback**: snapshot exact binary/source manifest, both unit definitions and env key-status (no secrets in docs), research/state/Signal Dev ledger, Telegram dedup state; record backup SHA/paths and root-only rollback transaction. NO old S8 cutover replay. A failure must restore the exact previous operational generation, no double PAPER/Telegram events or partial S8 activation.
7. **Production preflight acceptance**: operator explicitly approves exact merged SHA, security trust gate, read-only root attestation, fresh natural Sonar actionable request → exact episode consumed → fresh Generation → Canonical READY → PAPER (under safe controlled conditions), and BE/LIVE order path isolation. Until all pass, `BLOCKED_NO_DEPLOY`.

**Do not perform** `sudo chmod -R`, `sudo chown -R`, recursive `setfacl -b`, direct `systemctl restart`, the obsolete `S8_CUTOVER_BLOCKED` script, or any live-order permission change. These may break deployment and data sidecars.

## 4. S8R-4H acceptance and next action

```text
S8R4H_SCOPE=READ_ONLY_ACL_FORENSIC_AND_IMMUTABLE_RELEASE_DESIGN
ROOT_CODE_BOUNDARY=FAIL_CONFIRMED_NAMED_WRITE_ACL
ROOT_SYSTEMD_FILESYSTEM_ISOLATION=NO_PROTECTSYSTEM
APP_RELEASE_UNDER_OPT=NOT_INSTALLED
SOURCE_TREE_WRITABLE_AUDITOR=433_OF_471
OLD_RUNTIME_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d
ROOT_ENV_SELECTED_DECLARATIONS=MATCH_PRIOR_S8R4F
EXCHANGE_ORDER_CAPABILITY=NOT_ATTESTED
PR988_STATUS=DRAFT
LIVE_RUNTIME_CHANGED=NO
CUTOVER=BLOCKED_NO_DEPLOY
NEXT=S8R-4I_RELEASE_PATH_COMPATIBILITY_AND_OPERATOR_ROOT_ACL_ATTESTATION
```

S8R-4I should remain a separate bounded session. It must not proceed to S8R-5 solely because this design document or ACL audit exists.


## 5. S8R-4I — Exact-source compatibility results (2026-10-08)

**Mode:** Git-only read-only inventory + SentinelX **unprivileged** staging tests. NOT a migration. The source examined was exact merged #942 (`0e964f822a0e43780b243b5b06d51778a0139f5d`) and separately the active rolled-back runtime (`SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d`). The two sources are **not** the same deployment generation.

### Evidence separated by source versus active call chain

A new `scripts/spot_v4_s8_release_path_compatibility_readonly_v1.py` and `tests/test_spot_v4_s8_release_path_compatibility_readonly_v1.py` are reviewable on draft PR #988. They only use static AST parsing and file reads, never import the production modules, never call their subprocesses, write runtime, use Binance APIs or accept cutover. CLI always exits `4`, verdict `BLOCKED_RELEASE_PATH_COMPATIBILITY_NO_DEPLOY`.

| Literal/call inventory (not all called in production) | Exact #942 | Current rolled-back runtime |
|---|---:|---:|
| Python files scanned in `scripts` / `screener_v33` | 500 | 471 |
| Literal old mutable `.../app` code lookup | 11 | 12 |
| Literal old `.venv` Python executable lookup | 1 | 1 |
| Runtime-root string requiring code/state classification | 160 | 161 |
| `sys.path.insert/append` call sites | 141 | 125 |
| Dynamic subprocess/import review call sites | 69 | 62 |
| `/mnt/spot/ext` literals (potential writable staging/data) | 22 | 2 |
| External market-data root literals | 15 | 11 |

The counts are **source occurrence counts**, not executed trading paths and not separate vulnerabilities. The scanner's `hotpath_findings` focuses on the two real systemd entrypoints and immediate reviewed discovery call-chain hypotheses (not proof they run on each cycle). Source/sandbox AST reports zero missing/parse-error paths; `max_files` bounded and truncation blocks acceptance. Genuine isolated `pytest` suite: **9/9 PASS**, no production Python package installation.

**High-priority concrete blockers before relocating source:**

1. `scripts/spot_v4_canonical_signal_dev_paper_v1.py:18–23` sets hardcoded `APP_ROOT=Path("/home/coin_screener_v4_0_0_rc1_1/app")` and calls `sys.path.insert(0,str(APP_ROOT))` at module import time; a future `/opt` entrypoint could still load **mutable old** `screener_v33` modules. **Do not cut over without tested code-root injection correction**.
2. `scripts/spot_v4_bs_fresh_rotation_refresh_v1.py:17–25` pins scanner script and `screener_v33/client.py` to the mutable old `app`; also points to old `.venv/bin/python`. Distinguish a pinned independently verified interpreter from an old-code fallback; scanner+client path require release-local code parity.
3. `scripts/spot_v4_bs_pure_discovery_refresh_v1.py:36` has `DEFAULT_APP_ROOT` under old writable source; its `DEFAULT_RUNTIME_ROOT` at line 37 refers to **state/data namespace**, which may remain old only with explicit compatibility and no executable lookup.
4. `scripts/spot_v4_canonical_signal_dev_paper_v1.py:164–167` bootstraps env from runtime-root `.env`, `APP_ROOT/.env`, and a root-owned Telegram env. Root credentials are not to be copied into release or Git; evaluate override and fallback ordering separately in root-only verification. It also uses research/READY files under the old runtime, which are **state/data references** and not automatically source-path failures.
5. `scripts/spot_v4_canonical_signal_dev_paper_v1.py:2187–2216` invokes independently pinned Micro Sonar sidecar using a separate expected Git worktree SHA; that component needs an explicit **second provenance boundary**, not a blind substitution with proposed `/opt` path. Lines 2509–2561 invoke Capital Rotation shadow from `APP_ROOT/scripts`, which must resolve to exact release-local code while preserving its external `/mnt/bottrade-data` research input.
6. Unified BS orchestrator `scripts/spot_v4_strategy_matrix_shadow_v1.py` invokes many subprocess sidecars via resolved paths. Its `--app-root` default at line 1431 means the **runtime root** rather than the future immutable code root; must split `TRUSTED_CODE_ROOT` and `MUTABLE_RUNTIME_ROOT` explicitly and preserve output state and dedup.
7. Existing discovery shell `scripts/run_spot_v4_discovery_rc1.sh` sources `$RUNTIME_ROOT/.env` before invoking `spot_v4_discovery_cycle_rc1.py`. That script had four-file exact #942 parity in prior read-only audit but still reads executable shell configuration. Do not execute or re-point without the reviewed security boundary.

### Next minimal, reviewable design change — NOT implemented yet

Create a separate, **tested** code-root resolution policy that treats `TRUSTED_CODE_ROOT` as immutable executable lookup and `MUTABLE_RUNTIME_ROOT` as legacy state/research/logger/credential namespace. Build a deterministic allowlist for historical `app` and `.venv` source lookups, and fail closed for any root-owned service importing a mutable source after path relocation. Do not replace all occurrences of the legacy root text (most may be legitimate data paths). Preserve Sidecar #865/#916, Signal Dev delivery dedup, strategy policies and the root-owned Git exact-SHA release contract. Run replay and live service environment parity in an isolated candidate before any operator-controlled cutover.

```text
S8R4I_VERDICT=BLOCKED_RELEASE_PATH_COMPATIBILITY_NO_DEPLOY
EXACT942_SOURCE_PY=500
EXACT942_LEGACY_APP_LITERAL_COUNT=11
EXACT942_LEGACY_PYTHON_LOOKUP_COUNT=1
EXACT942_DYNAMIC_EXEC_CALLS=69
EXACT942_SYSPATH_MUTATION_CALLS=141
TARGETED_GENUINE_PYTEST=9_PASS_0_FAIL
IMMUTABLE_RELEASE_INSTALLED=NO
ROOT_ACL_CHANGE=NO
LIVE/PAPER/TELEGRAM/BE_MUTATION=NO
NEXT_SAFE_SESSION=S8R-4J_CODE_ROOT_RESOLUTION_CONTRACT_RESEARCH
```

**Do not proceed to S8R-5.** PR #988 remains DRAFT; root-code trust boundary, exact-source cutover, natural Sonar actionable request/Generation and order-path security remain independent blockers.


## 6. S8R-4J — Pure code/data path contract (2026-10-08)

**Source (branch PR #988, not active):** `scripts/spot_v4_s8_code_root_paths_v1.py` created at commit `45144c572f1a16d6eabcb32f313e33c3189acbdc`; isolated tests `tests/test_spot_v4_s8_code_root_paths_v1.py` at `00cb04552bda1b7421ed59db7c8da4aefdd7cd57`. The module is **not imported/wired** by Unified BS, Signal Dev or any root service.

### Contract design

- `plan(exact_git_sha, trusted_code_root, mutable_state_root, release_base)` accepts **40 lowercase hexadecimal characters only** and requires `trusted_code_root = release_base / exact_sha / "app"`. Release and mutable roots must be absolute, lexically separated; candidate source root rejects existing symlink ancestors.
- `lookup(candidate, "code", "scripts/worker.py")` or `lookup(candidate, "code", "screener_v33/client.py")`: code is constrained to these namespaces and Python/shell/shared-object extensions, with traversal/escaping/symlink checks. No fallback to the old mutable runtime app.
- `lookup(candidate, "state", "research/latest.json")` (also `state/`, `logs/`): data is resolved under its separately named mutable runtime root. This lookup is **not** an executable/import namespace.
- The contract always reports `ready=False` and has **no** `deploy`, `run`, `import`, `chown`, `chmod`, `systemctl`, Telegram or exchange I/O. This is a **candidate path policy**, not ACL attestation or actual release installation.
- Preserves existing research/READY/state/log destinations. Does **not** modify strategy thresholds, Signal Dev sidecar scheduling, #865/#916 quality logic or BE exchange execution ownership.

**Validation performed on SentinelX as uid 994:** exact GitHub file blobs copied only into a temporary Python virtual environment, genuine isolated `pytest` against the new contract suite plus S8R-4I path auditor suite: **19 passed / 0 failed** at `2026-10-08T07:07:34Z`. The source and tests were the branch Git blobs; no real release root or state directory was created, no host packages installed, no root access invoked.

**Critical limitations, do not assert migration readiness:**

1. The candidate plan performs lexical path isolation and checks executable lookup symlink traversal. It is **not** proof of immutable root ownership, effective ACL, default inherited ACL, group write, ancestor rename, dynamically resolved import origins, trust of the Python interpreter/venv/site-packages or absence of a state symlink alias. Treat all separately as **NOT_ATTESTED**.
2. `Signal Dev` still prepends hardcoded legacy `APP_ROOT` in merged #942 source. `Fresh Rotation` still pins mutable old scanner/client and old interpreter. The new API is **not wired** into those call sites. A `/opt` systemd ExecStart change alone remains unsafe.
3. Inherited Python execution environment (`PYTHONPATH`, `PYTHONHOME`, `.pth`, user site-packages), shell-sourced env, external Micro Sonar worktree, and dynamic subprocess interpreter/runner provenance remain **NOT_ATTESTED**. Future review must sanitize/attest them before invoking child processes.
4. GitHub attempted follow-up code hardening was blocked by connector safety checks and **was not committed**. Do not claim extra symlink alias protection or sanitized child environment helper exists in this Git artifact.

**Next safe session (S8R-4K) proposal:** design and test a **pure negative migration fixture** that rewrites/overrides only selected hotpath resolution in a disposable Git archive; verify the old mutable module origin is never selected, including interpreter/runtime-env contamination. Require independent root code ACL verification, exact source manifest and rollback planning before any approved production integration. S8R-5 **still forbidden**.

```text
S8R4J_SCOPE=GIT_ONLY_PATH_CONTRACT_AND_SANDBOX
CODE_ROOT_CONTRACT_COMMITTED=YES
EXACT_SHA_REQUIRED=YES
CODE_STATE_NAMESPACES_SEPARATE=YES
ACTIVE_ENTRYPOINT_WIRING=NO
ACTUAL_RELEASE_INSTALLED=NO
CODE_ACL_ATTESTED=NO
TRANSITIVE_IMPORT_PROVENANCE=NOT_ATTESTED
PYTHON_CHILD_ENV_PROVENANCE=NOT_ATTESTED
NATURAL_ACTIONABLE_GENERATION=NOT_PROVEN
REAL_PYTEST_NEW_AND_PRIOR=19_PASS_0_FAIL
DEPLOY=NO
CUTOVER=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4K_ISOLATED_HOTPATH_ORIGIN_NEGATIVE_FIXTURES
```


## 7. S8R-4K — Negative import-origin fixtures (2026-10-08)

**Scope:** Git-only source improvements and isolated read-only sandbox; no root command or real service/import execution. This checks the *exact merged #942* `screener_v33` source via nonexecuting `importlib.machinery.PathFinder.find_spec`, not by loading `screener_v33` Python package, invoking Signal Dev, or replaying PAPER signals. The active runtime remains rolled back on `851e6ed825f59e2dd470e81956a220a84fe9269d`.

### New fail-closed origin evidence

New file `scripts/spot_v4_s8_candidate_import_origin_probe_v1.py` (commit `3868128ced0a29da26c06d8fb8143ceb84e9eb79`) inspects import spec origins for `screener_v33` and `screener_v33.client` using **explicit search path lists** in memory. It inventories unresolved, cached legacy, symlink-alias, external and relative paths. Its report **always** includes `deployment_authorized=false`, `interpreter_and_site_packages_attested=false`, `acl_and_import_hooks_attested=false`, `imports_target_package=false`. These findings are **not** permissions or runtime proof; the module is not wired into a service. Tests: `tests/test_spot_v4_s8_candidate_import_origin_probe_v1.py` (commit `26eeff8d56ecae98eb6d39a9cd20b30c42246ed8`).

**Real-path negative experiment in disposable `/tmp`, using unchanged merged #942 `screener_v33` Git archive:**

| In-memory candidate sys.path order | Resolved `screener_v33.client` origin | Gate |
|---|---|---|
| `[legacy_app, exact_942_archive]` | **legacy active runtime** `.../app/screener_v33/client.py` | `MODULE_ORIGIN_OUTSIDE_RELEASE` + `MUTABLE_RUNTIME_IN_PYTHON_SEARCH_PATH` |
| `[exact_942_archive, legacy_app]` | exact Git archive | still BLOCK: `MUTABLE_RUNTIME_IN_PYTHON_SEARCH_PATH` |
| `[exact_942_archive]` | exact Git archive | origin PASS for those two modules *only*, `deployment_authorized=false` |

**Nothing from the source archive was imported/executed:** `PathFinder.find_spec` read module path specs only. The experiment supports why the #942 Signal Dev hardcoded `APP_ROOT` insertion must be corrected before code-root migration. It cannot establish whether the real root process currently has loaded a particular module, nor whether all downstream imports/SDKs resolve safely. Old `screener_v33.client` SHA parity, immutable code ACLs, interpreter `.venv`, `.pth` hooks, third-party site-packages, subprocess env overrides and external Micro Sonar pinned worktree **are not attested**.

**Hardening of previous S8R-4J path contract:**

- Added a negative test for `mutable_root` symlink alias that resolves into `trusted_code_root`, and for state lookup symlink escape (commit `050902cd3bfeebf93a99611150097d5106d3adaa`).
- Patched `scripts/spot_v4_s8_code_root_paths_v1.py` to reject overlapping **resolved** code/data roots, in addition to previous lexical overlap checks (commit `9e1c9eadd98777420356dcec319258431fb53e0a`). This closes a concrete candidate planning bypass; it does **not** freeze directories, check ACL ownership, or prevent later TOCTOU replacement.

**Genuine isolated pytest** on six exact branch blobs (origin probe/test, path contract/test, S8R-4I compatibility auditor/test) in disposable SentinelX venv: **30 PASS, 0 FAIL** at `2026-10-08T07:47:57Z`. This number includes previous 9 path compatibility tests and 12 code-root contract tests; it does not imply full repository regression. No external system order, Telegram, state writes, package installation outside `/tmp`, or runtime code integration.

### Remaining implementation order

1. In a **new bounded session S8R-4L**, design candidate-only opt-in code-root resolution in actual hotpath scripts, **without** executing the S8 real cutover. Must safely separate immutable executable source from mutable research/state/log and root-owned env, while preserving existing behavior when opt-in is absent. Verify import origins of direct+transitive modules from exact Git source under a read-only fixture.
2. Make the Fresh Rotation scanner/client and interpreter origin explicit. Include child `PYTHONPATH`/Python user-site/cached module origin and external sidecar worktree checks. Do not treat a clean `PathFinder` result as proof about C-extensions, `.pth` files, subprocesses or environment file contents.
3. Only after full exact-SHA manifest, root ACL/systemd hardening, backup/rollback, reviewed PR, and positive natural Sonar→Generation→READY→PAPER evidence may an operator authorize a **separate** deployment phase. Old S8 cutover remains blocked; both existing timers must stay active.

```text
S8R4K_SOURCE_EXPERIMENT=PASS_OLD_ORIGIN_CONFIRMED_WHEN_LEGACY_FIRST
S8R4K_LEGACY_SEARCH_PATH_RETAINED=BLOCKED_EVEN_IF_RELEASE_FIRST
S8R4K_RELEASE_ONLY=ORIGIN_EVIDENCE_NOT_DEPLOY_AUTHORIZATION
S8R4K_REAL_PYTEST=30_PASS_0_FAIL
RESOLVED_STATE_SYMLINK_ROOT_ALIAS=BLOCKED
ACTUAL_MODULES_IMPORTED_OR_ORDER_API_CALLED=NO
IMMUTABLE_RELEASE_INSTALLED=NO
ROOT_CODE_TRUST_ACL=UNREMEDIATED
RUNTIME_DEPLOY=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4L_CANDIDATE_HOTPATH_OPT_IN_DESIGN
```


## 8. S8R-4L — Candidate-only hotpath opt-in (2026-10-08)

**Implemented strictly on DRAFT PR #988; NOT enabled on current VPS.** Session start `2026-10-08T08:04:15Z`, nonroot SentinelX, live active rollback SHA `851e6ed825f59e2dd470e81956a220a84fe9269d`; both normal systemd timers remain active. No systemd `Environment`/unit/ACL/owner/permission/runtime/source overlay changes. The opt-in environment variable **`SPOT_V4_S8_TRUSTED_CODE_ROOT` is unset in production**; deployment acceptance is still BLOCKED.

### Candidate opt-in contract and exact modified code

- **Pure helper** `scripts/spot_v4_s8_hotpath_opt_in_v1.py`, initially committed `7ec63cf465faabeee208f84e5cdfbfabf1550970`, symlink-entrypoint hardening `8d96ce9ed04508a5f811e920b3564adcbcf691e8`. It uses the separate `spot_v4_s8_code_root_paths_v1.plan/lookup` contract from S8R-4J/K. Absent opt-in: returns original `APP_ROOT=/home/coin_screener_v4_0_0_rc1_1/app` and `MUTABLE_RUNTIME_ROOT=APP_ROOT.parent`. Enabled: requires `SPOT_V4_S8_EXACT_MERGED_SHA` (lowercase 40 hex), `SPOT_V4_S8_TRUSTED_CODE_ROOT`, and optionally explicit `SPOT_V4_S8_RELEASE_BASE` / `SPOT_V4_S8_MUTABLE_RUNTIME_ROOT`; code root must exactly equal `<release_base>/<SHA>/app`. Rejects executing an entrypoint from outside the candidate, symlinked entrypoint, old runtime anywhere in `sys.path`, already-loaded `screener_v33` from outside release, old scanner/client overrides and mutable old Python interpreter. Helper only plans/validates paths; has no trading or deployment I/O.
- **Signal Dev** `scripts/spot_v4_canonical_signal_dev_paper_v1.py` script patched opt-in at top, commit `7c9c76882d4ac218579eee15941a805b84c3a1c2`, root-env correction `59db9d1940b3178fda171dbd9a3347db4b960c5e`. The opt-in selection occurs before any `screener_v33` imports; candidate changes `APP_ROOT` to trusted release and defines independent `MUTABLE_RUNTIME_ROOT` to retain state/research. A candidate Python interpreter under the old mutable runtime is rejected. Candidate `PYTHONPATH` for child processes points to trusted code. **Five** previously `runtime_root=APP_ROOT.parent` assignments now instead use independent `MUTABLE_RUNTIME_ROOT` for FAST ingress, major-mover and capital-rotation sidecar data roots. Candidate does **not** read legacy writable `app/.env` (legacy mode still reads it unchanged); root-owned `runtime/.env` and Telegram provider env remain separate, and their precedence/ownership must be further audited. No `run_cycle` or Telegram call was triggered during this session.
- **Fresh Rotation** `scripts/spot_v4_bs_fresh_rotation_refresh_v1.py` opt-in commit `00b94728c0321408e04ca2187b94d43091bddf4f`. In candidate mode, CLI defaults for scanner and `screener_v33/client.py` become exact release-local; Python path must be independently supplied by `SPOT_V4_S8_TRUSTED_PYTHON` or explicit safe override. `run()` checks scanner/client/interpreter before reading blobs, writing diagnostics, reading snapshot, or invoking runner; any explicit old-code override fails closed. When it actually invokes candidate scanner, it supplies `PYTHONPATH=<candidate_app>` and `PYTHONNOUSERSITE=1`. No opt-in retains original hardcoded defaults, expected scanner/client blob contracts and runner kwargs unchanged.
- Tests `tests/test_spot_v4_s8_hotpath_opt_in_v1.py`, commit `026f0ddc75ee39239fbe44044ea1e9bdc609bcac`, cover no-opt-in defaults, malformed SHA/release, script mismatch, legacy import path, preloaded old package, symlink, scanner/client/interpreter overrides and static ordering before import and writer.

### Test receipts — staged source, never production execution

1. **New isolated targeted pytest:** actual PR #988 helper/path contract/modified scripts from exact GitHub blobs were copied into disposable `/tmp` venv. `27 passed / 0 failed`; Python AST compile/parse all changed scripts PASS, `2026-10-08T08:09:58Z`.
2. **Baseline legacy regression:** first attempt lacked two exact fixture assets and used `pytest` directly on a legacy Signal Dev file whose **real test driver** is `run_all()`, not native pytest fixtures. Marked **environment/invocation incomplete**, not pass. Retried in an isolated full exact #942 `screener_v33` archive plus real Fresh Rotation scanner and scheduler file. For additional safety the single hardcoded `_LEGACY_APP_ROOT` string of the sandbox-only Signal Dev script was replaced with the disposable archive root to ensure imports do **not** touch the active VPS `app`; the actual Git source is unchanged. Results at `08:13:29Z`: Fresh Rotation **6/6 native pytest PASS**, Signal Dev **24/24 targeted manual driver PASS**. These validate default business behavior with an explicit test-only root substitution, not byte-for-byte production runtime parity.
3. **Actual candidate positive import / negative override:** copies of candidate entrypoint scripts and pure helpers plus unchanged exact #942 `screener_v33` into disposable `/tmp/releases/<SHA>/app`, with independent `/tmp/mutable_runtime` and `/tmp/venv`. An isolated child interpreter **imported the candidate Signal Dev module without invoking its `main`/paper cycle**, then imported candidate Fresh Rotation. Assertions at `08:15:14Z`: Signal Dev `APP_ROOT` and child `PYTHONPATH` equal candidate source, `MUTABLE_RUNTIME_ROOT` equals separate data root; Fresh Rotation scanner/client use candidate source and independently configured Python; deliberately supplied legacy scanner override was **BLOCKED before runner and state write**. `returncode=0`, no active order, Telegram, or service changes. This proves only these startup and rejection fixtures, not full execution causality.

### Remaining gates / explicit nonclaims

- **Git branch only**: no `/opt` release created or deployed, PR #988 still DRAFT/unmerged, no service configuration activated. The imported candidate source is a synthetic disposable tree, not a root-owned immutable production release.
- The code-root helper rejects specified mutable paths and common imports but does **not** attest helper-module provenance, all `sys.modules` third-party names, `sys.meta_path` or `.pth` hooks, Python interpreter/site-packages and runtime ACLs. Fresh Rotation allows a separately configured interpreter outside legacy runtime but does **not** prove its root ownership or dependency provenance. These remain independent hard blockers.
- The shared root-owned `runtime/.env` and Micro Sonar external worktree are separate provenance contracts and are not to be blindly moved/copied. Some sidecars still call `sys.executable`; all child processes need a broader no-legacy-import integration proof before root cutover.
- **Do not claim S8 natural admission acceptance** from any of these tests. Positive natural Sonar actionable request → exact fresh Generation → Canonical READY → Signal Dev PAPER is still NOT PROVEN. S8R-5 remains blocked; old `S8_CUTOVER_BLOCKED` script never invoked.

```text
S8R4L_MODE=GIT_ONLY_OPT_IN_AND_SANDBOX
SOURCE_GITHUB_BRANCH_PR=988_DRAFT
NEW_OPT_IN_HELPER=COMMITTED_NOT_DEPLOYED
SIGNAL_DEV_CANDIDATE_CODE_DATA_SPLIT=STAGED_ONLY
FRESH_ROTATION_RELEASE_LOCAL_SCANNER_CLIENT=STAGED_ONLY
OPT_IN_ENV_PRODUCTION=UNSET
NEW_TARGETED_PYTEST=27_PASS_0_FAIL
BASELINE_FRESH_ROTATION_PYTEST=6_PASS_0_FAIL
BASELINE_SIGNAL_DEV_MANUAL_TEST_DRIVER=24_PASS_0_FAIL
POSITIVE_CANDIDATE_IMPORT_WITHOUT_CYCLE=PASS
NEGATIVE_LEGACY_SCANNER_OVERRIDE_BEFORE_WRITER=BLOCKED
ROOT_RELEASE_INTEGRITY_ACL=NOT_ATTESTED
FULL_TRANSITIVE_SUBPROCESS_CODE_ORIGIN=NOT_ATTESTED
NATURAL_SONAR_TO_GENERATION_TO_PAPER=NOT_PROVEN
RUNTIME_DEPLOY=NO
CUTOVER=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4M_TRANSITIVE_IMPORT_INTERPRETER_AND_ENV_PROVENANCE_TEST
```


## 9. S8R-4M — Candidate Python provenance and Fresh Rotation root pinning

**Recorded:** 2026-10-08, bounded Git-only/SentinelX sandbox session. This supplements S8R-4L; **not installed or active on VPS**. PR #988 is still DRAFT. No root command, service restart, ACL chmod, env-secret read, exchange request, Telegram action, PAPER or BE mutation.

### Confirmed code-origin bypass, corrected in opt-in only

The exact merged #942 `scripts/spot_v4_bs_fresh_rotation_top10_v1.py` has an old-runtime `DEFAULT_SPOT_ROOT=/home/coin_screener_v4_0_0_rc1_1/app` and its `_load_spot_runtime(spot_root)` explicitly `sys.path.insert(0, str(root))` before importing `screener_v33.client/config`. Therefore S8R-4L only pointing Fresh Rotation *launcher* scanner/client to the release was **insufficient** to guarantee the spawned scanner avoided mutable old source.

**Fix** `scripts/spot_v4_bs_fresh_rotation_refresh_v1.py`, commit `c5c0b5a9ce71cc6d1c062b07ecce81c5ccfeb27f`: in `SPOT_V4_S8_TRUSTED_CODE_ROOT` opt-in only, append **`--spot-root <exact_release_app>`** when invoking Fresh Rotation scanner, overriding the scanner's hardcoded legacy default. Disabled mode passes the **unchanged original command**. New runner-mock integration asserts both subprocess `argv` and sanitized env, `test_spot_v4_s8_python_startup_audit_readonly_v1.py` commit `aeb15f9294738673687ffcd8a51c27dc78e3fc1d`. Do not claim all child scripts are attested: only this specific scanner default fallback was closed.

### Candidate-only inherited Python startup and linker environment hardening

`scripts/spot_v4_s8_hotpath_opt_in_v1.py` now provides `candidate_child_environment(selected,inherited,external_code_root=...)`, commit `de86b50ee452b480d1efe7d89875c26bde8b7d1a`. It removes inherited `PYTHON*` variables and known `LD_PRELOAD`, `LD_LIBRARY_PATH`, `LD_AUDIT`, `BASH_ENV`, `ENV`, etc.; then sets only `PYTHONPATH` to exact release app (or a separately specified existing external Micro Sonar root), `PYTHONNOUSERSITE=1`, and `PYTHONDONTWRITEBYTECODE=1`. A malformed/missing/legacy external code root blocks in candidate mode. **This does not attest `site-packages`, system site hooks or external Micro Sonar's pinned worktree.**

Both call sites now use the candidate-only sanitizer without touching no-opt-in behavior:
- Fresh Rotation `scripts/spot_v4_bs_fresh_rotation_refresh_v1.py` commit `60b84dcf486a2635986c2fa018669bae6ae67007`; candidate child subprocess passes sanitized `env`. Legacy `run()` still omits the `env` kwarg as before.
- Signal Dev `scripts/spot_v4_canonical_signal_dev_paper_v1.py` commits `a5c94383dbd3f1cbbaac9f0915ce7f5460e85e71`, `043b992a1e0367149ad86c489dadea023911aa97`: sidecar subprocess envs call `_spot_s8_child_env()`. Micro Sonar's separate worktree uses `_spot_s8_child_env(MICRO_SONAR_RUNTIME)` before its existing explicit external `PYTHONPATH` assignment. Default mode produces `dict(os.environ)` exactly like before. No Signal Dev `main`, Telegram send, or PAPER write invoked.

### Read-only Python provenance inventory

New branch-only `scripts/spot_v4_s8_python_startup_audit_readonly_v1.py` `dfd5e1c503aa8a773fc3b85d3c0993daef239429`, tests initial `6971bae30143150707783c498278b7b89e1a33a1`, final runner regression `6f34e98bc7de0a3e896aac7987914d4556321e03`. It statically inspects selected interpreter, symlink, venv configuration, observed `site-packages`, `.pth` files (detects executable import statements and additional paths), `sitecustomize.py`, `usercustomize.py`, and risky inherited env **without executing inspected interpreter or importing hooks**. Never emits sensitive env values, never approves deployment.

**Actual VPS metadata receipt `08:30:43Z`:** active `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python` is a symlink to `/usr/bin/python3.14`, the resolved binary owned by root; its **logical interpreter and site-packages paths live inside mutable runtime** and therefore policy blockers `INTERPRETER_UNDER_MUTABLE_RUNTIME` and `SITE_PACKAGES_UNDER_MUTABLE_RUNTIME` remain. One site-packages location observed; `0` *.pth files in scanned site-packages, **not** a general conclusion about all interpreter launch hooks. `app/.env` metadata observed owned UID 994, writable by that account, **contents were not read**. The opt-in candidate already avoids this legacy writable app env, but actual legacy service remains unmodified. The full system interpreter/site-packages/dynamic imports/host ACL provenance is NOT attested.

Up-to-date Python references (checked 2026-10-08): `site` documents that `.pth` lines starting with `import` can execute at Python startup, and `-I` ignores all `PYTHON*` variables, unlike the retained `PYTHONPATH` mechanism in this candidate: https://docs.python.org/3/library/site.html and https://docs.python.org/3/using/cmdline.html. `PYTHONNOUSERSITE=1` does **not** disable system/site venv `.pth` execution. Binance Spot TRADE `POST /api/v3/order` remains outside this BS source-path work; official reference https://developers.binance.com/en/docs/products/spot/rest-api ; no exchange API call performed.

### Tests, confidence and next gate

1. Exact PR #988 source+tests under ephemeral `/tmp` with isolated `pytest`: **39/39 PASS**, no source AST syntax errors, final receipt `08:34:46Z`. Includes synthetic `.pth` injection, env sanitization, mutable interpreter detection, actual mocked Fresh Rotation `run()` argv and child `env`, previous S8R-4L opt-in contract tests. Mocked runner did **not execute** the real scanner or call Binance.
2. Default-mode frozen regression using exact Git #942 source fixtures with **only a sandbox-local replacement of Signal Dev `_LEGACY_APP_ROOT`** to avoid accidental live import: Fresh Rotation genuine pytest **6/6 PASS** and Signal Dev manual test driver **24/24 PASS**, `08:35:41Z`. These tests are not full repo regression and not byte-identical root service environment.
3. Production `SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d` remains deployed; no `/opt` candidate release installed, both existing timers remain normal, old S8 cutover must stay guarded.

```text
S8R4M_MODE=GIT_BRANCH_AND_SANDBOX_ONLY
SOURCE_TRUST_HELPER=PATCHED_NOT_DEPLOYED
CHILD_ENV_PYTHON_AND_LINKER_INJECTION=SCRUBBED_ON_CANDIDATE_ONLY
FRESH_ROTATION_SCANNER_SPOT_ROOT_LEGACY_FALLBACK=FIXED_CANDIDATE_ONLY
PYTHON_STARTUP_PROVENANCE_INSPECTOR=READ_ONLY_NO_DEPLOY
TARGETED_GENUINE_PYTEST=39_PASS_0_FAIL
DEFAULT_FRESH_ROTATION_TESTS=6_PASS_0_FAIL
DEFAULT_SIGNAL_DEV_MANUAL_TESTS=24_PASS_0_FAIL
ACTUAL_PYTHON_INTERPRETER_SITE_PACKAGE_TRUST=NOT_ATTESTED
EXTERNAL_MICRO_SONAR_WORKTREE_TRUST=NOT_ATTESTED
ROOT_CODE_ACL_IMMUTABILITY=UNREMEDIATED
REVIEWED_PR_AND_CUTOVER=NOT_AUTHORIZED
NATURAL_SONAR_ACTIONABLE_TO_PAPER=NOT_PROVEN
S8R5=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4N_EXTERNAL_SIDE_CAR_AND_INTERPRETER_TRUST_REVIEW
```


## 10. S8R-4N — Micro Sonar external code boundary and rootless shadow prerequisite

**Date:** 2026-10-08; one session capped to 20 minutes; Git-only patch, SentinelX nonroot forensic inspection and isolated regression testing. PR #988 remains DRAFT, not accepted for any S8 cutover. Current VPS source still `851e6ed825f59e2dd470e81956a220a84fe9269d`.

### Verified actual external sidecar provenance

- The exact PR #988 Signal Dev source refers to `MICRO_SONAR_RUNTIME=/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1`, expected Git SHA `994abf0419d26959135771616f858107d65877b7`, and runner `scripts/spot_v4_micro_sonar_observer_v1.py`. It runs the sidecar as `sys.executable` in a separate subprocess **after the primary paper cycle**. The parent systemd service is `User=root`.
- SentinelX UID 994 observed **actual detached sidecar worktree HEAD equals expected SHA**; `git status --porcelain` empty and tracked runner diff empty. **But worktree, `scripts/`, the runner Python file and `screener_v33/` are all writable by UID 994**. Parent directory `/home/sentinelx-bot-worktrees` is also writable by SentinelX. The runner file owner uid 994, mode `0674`; write/replaceability defeats reliance on clean Git status as a stable root-executed code boundary. This is a **proven code-integrity risk**, not proof of compromise.
- Existing candidate preflight from S8R-4M that sanitizes Python env is necessary but **insufficient**: caller still runs writable external Micro Sonar source. The normal legacy paper runtime remains unchanged.
- Python venv metadata under legacy runtime: `.venv` and `lib/python3.14/site-packages` root:root `0755`, `pyvenv.cfg` root:root `0644` with `include-system-site-packages=false`; `site-packages` has **zero observed `.pth` files** at this precise location. Its logical path remains in the mutable legacy tree and full interpreter/shared-library provenance is **not attested**. Interpreter and package isolation must be checked independently for the planned rootless shadow. Official Python reference https://docs.python.org/3/library/site.html .
- Current Binance Spot trade routes such as `POST /api/v3/order` are signed authenticated endpoints (official reference https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/trade). No Binance API calls occurred during this session, and this static evidence does NOT claim no possible order capability from all future descendants.

### Candidate-only fix and its critical dependency

`scripts/spot_v4_canonical_signal_dev_paper_v1.py`, commit `c2b17b08dbb5189a43f0b7523ff20e2ce8f76a16`, now **fail-closes the external sidecar before touching the worktree** whenever `SPOT_V4_S8_TRUSTED_CODE_ROOT` opt-in is present. It reports `SKIP_S8_EXTERNAL_MICRO_SONAR_SOURCE_UNTRUSTED`, `decision_authority=NONE`, `execution_effect=NONE`, `ready_mutation=false`, `paper_mutation=false`; no user-defined bypass flag. **Legacy default behavior is unchanged**. Exact function-only AST tests `tests/test_spot_v4_s8_micro_sonar_external_trust_gate_v1.py`, commit `d1483e5254012054fb71415e7dbac1473b6d4b17`, verify the candidate branch cannot even call the external runner's `is_file()`, and the old default missing-runner behavior stays intact.

**Important downstream coupling:** In Signal Dev `main()`, `_run_fast_strength_ingress_minute_sidecar()` runs **only when Micro Sonar status == PASS**. A candidate `SKIP_S8_EXTERNAL_MICRO_SONAR_SOURCE_UNTRUSTED` therefore causes `SKIP_MICRO_NOT_PASS` for FAST minute ingress. **DO NOT misrepresent this safety skip as a fully functional S8 natural-data pipeline.** Plan 2 must deploy a **separate, explicitly nonroot/read-only S8 shadow observer** using approved current snapshots and an independent observation/data-refresh contract; no root Signal Dev service cutover or fake READY events.

### Test evidence

- **44/44 PASS**: genuine isolated pytest on 4 targeted suites (five new Micro Sonar AST tests + prior 39 S8R-4M candidate/env/contract regressions), source files read from exact PR #988 branch Git blobs into ephemeral `/tmp` venv, no production import, no child Micro Sonar or network call. At `2026-10-08T09:02:13Z`.
- **6/6 PASS**: default Fresh Rotation genuine pytest. **24/24 PASS**: default Signal Dev manual contract driver; exact #942 fixtures and **test-only** redirected legacy `APP_ROOT` inside isolated `/tmp`, avoiding loading active VPS app. At `2026-10-08T09:03:29Z`.
- These are **targeted unit/fixture regressions**, not full package, scheduler acceptance, deployment or natural trading outcomes.

### Specific next actions to accelerate evidence

1. **Plan 2 / S8R-4O:** no root required for design/test. Build isolated `S8_SHADOW_READ_ONLY` process with a dedicated nonroot identity, no Telegram, no canonical event writer, no exchange API credentials; ingest copied/time-stamped approved snapshots with causal provenance, then emit a namespaced report only. Treat missing Sonar actionable as `WAIT/NO_EVIDENCE`, not invented positives. This can collect forward evidence **without requiring Micro Sonar root execution**. Confirm interpreter dependency origins and no loaded old module before scheduling.
2. A **separate root-controlled immutable source release** and privilege/ACL fix will still be required for full PAPER Production Signal Dev cutover (Plans 4–6). A writable Git worktree is never an acceptable root-executed code source, even with correct detached HEAD or SHA. No recursive chmod/chown on active runtime.
3. Shadow acceptance must show **natural timestamped outputs**, progress/WAIT counts, exact cohort provenance, no duplicate PAPER/Telegram effects, and verified no write to canonical production state. Normal production timers remain unchanged.

```text
S8R4N_MODE=GIT_ONLY_NONROOT_FORENSIC_SANDBOX
EXTERNAL_MICRO_GIT_SHA_MATCH=YES
EXTERNAL_MICRO_WORKTREE_CLEAN=YES
EXTERNAL_MICRO_ROOT_EXECUTION_CODE_TRUST=FAIL_WRITABLE_BY_UID994
CANDIDATE_MICRO_SONAR=SKIP_FAIL_CLOSED_NOT_EXECUTED
LEGACY_MICRO_SONAR=UNCHANGED
CANDIDATE_MINUTE_INGRESS_AFTER_MICRO_SKIP=SKIP_MICRO_NOT_PASS
VENV_ROOT_OWNED=YES
VENV_INCLUDE_SYSTEM_SITE_PACKAGES=FALSE
SITE_PACKAGES_PTH_OBSERVED=0
INTERPRETER_FULL_TRUST=NOT_ATTESTED
GENUINE_PYTEST_TARGETED=44_PASS_0_FAIL
DEFAULT_FRESH_ROTATION=6_PASS_0_FAIL
DEFAULT_SIGNAL_DEV=24_PASS_0_FAIL
RUNTIME_DEPLOY=NO
ROOT_ACL_MUTATION=NO
S8_SHADOW_SAFE_ROUTE=INDEPENDENT_NONROOT_READONLY_PROCESS_DESIGN
S8R5=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4O_ROOTLESS_SHADOW_PACKET_AND_DRY_RUN
```


## 10. S8R-4N — Micro Sonar executable trust boundary

**Plan 1 toward S8 shadow, read-only forensic checkpoint (2026-10-08).** On VPS `control-plane`, at `09:14:04Z`, active rollback source SHA remained `851e6ed825f59e2dd470e81956a220a84fe9269d` with Unified BS and Signal Dev timers both active. Git preparation checkout remained `19428752c9bc23ba4de57a9330b7a57b1c46fa4e`. Nothing here is a production deploy.

The Signal Dev Micro Sonar observer uses external `/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1`; pinned Git SHA `994abf0419d26959135771616f858107d65877b7`. **Actual nonroot SentinelX audit** at `09:14:36Z`: Git HEAD matches pinned SHA; `git status --porcelain` empty, shallow clone; however worktree directory, `scripts/` directory and `scripts/spot_v4_micro_sonar_observer_v1.py` owned by UID 994 and effectively writable by UID 994. The observer file mode is `0674` and both directories `0775`. Exact Git status/hash does not secure a root-executed mutable script against replacement between checks and use.

**New Git-only auditor:** `scripts/spot_v4_s8_micro_sonar_provenance_readonly_v1.py`, commit `5b0f22e3ee4ec61399cfa86873a38799fbf11d24`, and `tests/test_spot_v4_s8_micro_sonar_provenance_readonly_v1.py` commit `f3034fc36d9d3437e89451444f73c7792e2e976c`. Checks external worktree Git SHA, dirty status, observer Git blob parity, UID/mode, effective nonroot write and parent-entry replace permission; has no Micro Sonar invocation, no secrets, no exchange requests or service changes, **always** `deployment_authorized=false`. Real isolated pytest on exact branch blobs **6 passed, 0 failed** at `09:16:25Z`. Real read-only audit output: `head_matches=true`, `worktree_clean=true`, `runner_blob_matches=true`, but `RUNNER_MODIFIABLE_BY_NONROOT`, `SCRIPT_DIRECTORY_MODIFIABLE_BY_NONROOT`, `WORKTREE_MODIFIABLE_BY_NONROOT` plus group/other-writable findings. Thus `BLOCKED_NO_DEPLOY` despite Git parity.

**Required remediation before S8 shadow**: allow Micro Sonar observer only as either a read-only no-root sidecar isolated from canonical writes with audited data outputs, or use a separate exact-Git-SHA root-controlled, nonroot-nonreplaceable source mirror. Keep its mutable research and logs in the old external worktree only if no executable import is performed from there. No `chmod -R` or `chown -R` on the live worktree; do not break existing SentinelX operations. The next safe work should cover interpreter/`site-packages` trust and specific Micro Sonar child behavior in isolated synthetic staging, then a minimal no-root shadow deployment plan.

```text
SESSION_ID=S8R-4N
MICRO_SONAR_GIT_SHA=994abf0419d26959135771616f858107d65877b7
MICRO_SONAR_HEAD_MATCH=YES
MICRO_SONAR_GIT_CLEAN=YES
MICRO_SONAR_OBSERVER_BLOB_MATCH=YES
MICRO_SONAR_NONROOT_SOURCE_WRITABLE=YES
AUDITOR_PYTEST=6_PASS_0_FAIL
IMMUTABLE_OR_NONROOT_ISOLATED_SIDECAR=NOT_DEPLOYED
INTERPRETER_DEPENDENCY_IMMUTABILITY=NOT_ATTESTED
S8_SHADOW_DEPLOY=NO
S8R5_CUTOVER=BLOCKED
```


## 11. S8R-4N Plan 2 — Micro Sonar output/writer trust boundary (2026-10-08)

**Scope:** Source-backed nonroot read-only forensic plus Git-only audit code; production remains unchanged, PR #988 remains DRAFT. This checkpoint builds on Section 10's SHA/UID provenance failure. No root ACL mutation, service restart, LIVE/PAPER/Telegram/exchange action, source overlay, or S8 shadow activation.

**Exact observed Signal Dev subprocess call:** `scripts/spot_v4_canonical_signal_dev_paper_v1.py` runs the external observer with `[sys.executable, str(MICRO_SONAR_RUNNER)]`, `cwd=MICRO_SONAR_RUNTIME`, `PYTHONPATH=MICRO_SONAR_RUNTIME`, and a 15-second timeout. Candidate opt-in `_S8_TRUSTED_ROOT` already skips the external Micro Sonar with `SKIP_S8_EXTERNAL_MICRO_SONAR_SOURCE_UNTRUSTED`; normal legacy behavior is preserved. This is only a candidate guard, not proof of an isolated release.

**Independent observer read:** pinned external runner imports `screener_v33.spot_v4.micro_sonar_observer_v1`; `build_live_snapshot` calls the Spot public Binance client for ticker/rolling market data. Its wrapper writes exactly `latest.json` and `state.json` under `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1` using `path.parent.mkdir()`, `temp.write_text()`, and `os.replace(temp,path)`. Source states `DECISION_AUTHORITY=NONE`, `EXECUTION_EFFECT=NONE`, but those labels are not proof of transitive order impossibility or safe root execution.

**Live metadata from nonroot SentinelX UID994:** output root is `sentinelx:sentinelx` mode `0775` with named/default `user:sentinelx:rwx` ACL; `state.json` and `latest.json` are `root:root` mode `0664`. Parent-directory replace/writer control is **independent of** owner of individual output files. No symlink was shown in the inspected `namei -l` path, but point-in-time path inspection is not a TOCTOU protection. Root writer on a nonroot-controlled output directory still needs fd-pinned/non-following atomic write design (or an unprivileged isolated observer with strictly validated data handoff), not blind recursive ownership changes.

**Added to the PR #988 branch:** `scripts/spot_v4_s8_micro_sonar_io_boundary_readonly_v1.py` and `tests/test_spot_v4_s8_micro_sonar_io_boundary_readonly_v1.py`. Auditor uses static AST, metadata and current auditor-UID access only; does not import/execute external observer, call Binance, open `.env`, modify files, or clear any deployment gate. It detects unexpected/dynamic output root, unexpected output filenames, changed external module import, missing writer pattern, direct subprocess calls, output path symlinks, nonroot-writable output ancestors, and missing root. It always returns `BLOCKED_NO_DEPLOY`, `deployment_authorized=false` and CLI exit 4. Because imports and indirect behavior are not exhaustively resolved, a static PASS would still not authorize deploy.

**Validation:** local isolated Python compile and genuine `pytest -q`: **9/9 PASS**. The VPS `/usr/bin/python3` lacks `pytest` (`No module named pytest`); rather than installing any package, the **exact two Git blob contents** were staged in automatically deleted `/tmp` and run as an isolated stdlib assertion harness: **9/9 PASS**, compile PASS. Executing only the read-only auditor as UID994 against the real source and metadata exited 4, with blockers `OUTPUT_ANCESTOR_AUDITOR_WRITABLE` and `ROOT_OUTPUT_WRITER_DIRFD_SAFETY_NOT_ATTESTED`. The tool-created temp workspace was cleaned up. These results are not a production acceptance test.

**Next work:** independent interpreter, venv/site-packages, source subtree, `.pth` and all imported helper provenance under a root-controlled immutable code root; separately design bounded Micro Sonar nonroot reader/writer path, output schema/size/freshness constraints, and S8 rootless shadow packet. Root-only metadata attestation, when required, must be read-only and operator initiated. Preserve the old `S8_CUTOVER_BLOCKED` guard. No merge/cutover until reviewed immutable exact-SHA staging, permission/ACL and order-path proof, regression parity, and natural actionable Sonar → Generation → READY → PAPER evidence.

```text
SESSION_ID=S8R-4N_PLAN2
GIT_ONLY_IO_AUDITOR=ADDED_TO_DRAFT_PR988
GIT_ONLY_TESTS=9_PASS
VPS_STDLIB_ASSERTIONS=9_PASS
VPS_PYTEST=UNAVAILABLE_NOT_INSTALLED
VPS_REAL_READONLY_AUDITOR_EXIT=4
MICRO_SONAR_SOURCE_TRUST=FAIL_NONROOT_WRITABLE
MICRO_SONAR_OUTPUT_ANCESTOR_TRUST=FAIL_NONROOT_WRITABLE
MICRO_SONAR_ROOT_WRITER_DIRFD_SAFETY=NOT_ATTESTED
ROOT_INTERPRETER_DEPENDENCY_TRUST=NOT_ATTESTED
PRODUCTION_RUNTIME_CHANGE=NO
IMMUTABLE_RELEASE_INSTALL=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4N_PLAN3_INTERPRETER_DEPENDENCY_AND_ROOTLESS_OUTPUT_DESIGN
```


## 12. S8R-4N Plan 3 — Interpreter/dependency source trust and rootless protocol checkpoint

**Date:** 2026-10-08; read-only SentinelX UID994 inspection. **Status:** Git-only test/design, no production deploy. This continuation was based on PR #988 DRAFT latest branch and canonical handoff v2.7; root service units were parsed as text without opening the `EnvironmentFile` contents.

### Confirmed actual environment

| Evidence | Observed |
|---|---|
| Both root service `ExecStart` interpreter | `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python` |
| Resolved interpreter | `/usr/bin/python3.14` |
| `pyvenv.cfg` | Python 3.14.4; `include-system-site-packages=false` |
| venv and selected path owner | root-owned, no nonroot effective writes for UID994 |
| recursive site-packages entries (bounded) | 7,406 of 7,406 scanned |
| site `.pth`, `.egg-link`, `sitecustomize`/startup hooks | 0 observed |
| site symlinks | 0 observed |
| site files/dirs writable by UID994 | 0 observed |
| Environment file contents | not read; root service environment unverified |
| Full dependency/system library hash + other-UID ACL | NOT ATTESTED |

A **false positive was corrected** in the first auditor iteration: `venv/bin/python` is a legitimate symlink with POSIX symlink mode `0777`, which does **not** imply writable target/inode. The fix excludes symlink mode bits when evaluating file writes, while preserving symlink-target and ancestor replacement checks. Post-fix real VPS audit no longer reports `TRUSTED_PATH_NONROOT_WRITE_POSSIBLE`. This does **not** mean a root-trust pass; the Micro Sonar external worktree from Plans 1/2 remains demonstrably UID994-writable.

**New Git-only auditor:** `scripts/spot_v4_s8_python_dependency_provenance_readonly_v1.py`. It parses both unit files and `pyvenv.cfg` without sourcing envs; reads selected ACL, uses bounded recursive site tree inventory and metadata, does not import app modules, start observer, modify state or authorize deployment. **Tests:** `tests/test_spot_v4_s8_python_dependency_provenance_readonly_v1.py` — **15/15 stdlib unittest PASS**, exact reviewed Git blobs staged to temporary VPS workspace, auto-cleaned, real auditor CLI exit 4 as required. No dependencies installed.

**Proposed rootless future contract:** `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md`. Treat Micro Sonar output as untrusted data, never root executable source. Candidate dedicated nonroot producer, separate bounded research spool, safe validated read-only consumer and no order/READY/PAPER authority; isolated negative-control packet validation precedes any service install. Recommended row count, size and freshness values in design are **proposed limits, not production-tested acceptance**.

Remaining unproven: complete interpreter/system shared library binary hashes, dependency wheel hashes, other principals' effective ACL, service environment content/security without disclosing secrets, immutable external Micro Sonar source mirror (or rootless equivalent), safe fd-based output handoff, and separate order reachability attestation. No root command is currently required because no permission or runtime modification is requested.

```text
SESSION_ID=S8R-4N_PLAN3
VPS_AUDITOR_UID=994
BOTH_ROOT_SERVICES_VENV_PYTHON_MATCH=YES
RESOLVED_PYTHON=/usr/bin/python3.14
VENV_SYSTEM_SITE_PACKAGES=FALSE
SITE_FILES_INVENTORIED=7406_COMPLETE
SITE_PTH_EGGLINK_STARTUP_HOOKS=0_OBSERVED
SITE_UID994_WRITABLE=0_OBSERVED
SYMLINK_MODE_FALSE_POSITIVE=CORRECTED
GENUINE_STDLIB_UNITTEST=15_PASS_0_FAIL
REAL_AUDITOR_EXIT=4
DEPENDENCY_FULL_ROOT_TRUST=NOT_ATTESTED
MICRO_SONAR_SOURCE_WRITE_BLOCKER=STILL_PRESENT
ROOTLESS_DESIGN=GIT_ONLY
PRODUCTION_RUNTIME_MUTATION=NO
NO_ROOT_COMMAND_REQUIRED=YES
S8R5=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4O_ROOTLESS_PACKET_VALIDATION_SYNTHETIC_ONLY
```


## 13. S8R-4O — Micro Sonar candidate packet validation, synthetic-only

**Date 2026-10-08. Status: GIT-ONLY TEST PASS / DEPLOY GATE BLOCKED.** Continues from Plan 3 Section 12 and preserved prior decision `S8_CUTOVER_BLOCKED`; PR #988 stays DRAFT/unmerged. No root/VPS production writes, permission/ACL, timer/service, Telegram, READY/PAPER, BE/LIVE or exchange order action.

**Producer format directly observed read-only:** Micro Sonar `latest.json` snapshot 408,188 bytes / 340 unique rows at 2026-10-08T10:30:04.621228Z, schema_version 1.0.0, model `SPOT_V4_MICRO_SONAR_OBSERVER_V1`, cadence target 60 s; count groups 132 NORMAL, 160 MICRO_WATCH, 38 BUILDING, 10 EARLY_ARMED. Observed no-authority/no-mutation fields motivated strict schema gates. This is passive metadata inspection, not proof producer is safe or data authenticated.

**New code:** `scripts/spot_v4_s8_micro_sonar_packet_validator_v1.py`; **new isolated tests:** `tests/test_spot_v4_s8_micro_sonar_packet_validator_v1.py`. Strict pinned nine top-level keys, 26 row keys, model/version, time freshness, bound 2 MiB/2,000 rows, normalized UTC, finite numeric, duplicate key/symbol rejection, counts cross-check, non-mutation invariants. Safe *fixture-only* reader uses dirfd `O_NOFOLLOW` per ancestor, regular-file no-hardlink check and atomic-read fingerprint. Fixture-only path restriction to `/tmp` and `/var/tmp`; refuses production path; CLI always exits 4. All results contain `deployment_authorized=false`, `canonical_ready_authorized=false` and `exchange_order_authorized=false`.

**Exact Git branch blobs validated in nonroot SentinelX disposable VPS sandbox:** **40/40 genuine stdlib unittest PASS, 0 FAIL**. Symlink parent/file, FIFO, hardlink, overwritten/truncated in-flight reads, stale/future timestamps, malformed/oversized/duplicate JSON, unexpected order key, mutation flags, model/authority negatives tested. Direct CLI exit 4 expected. No pytest install, no observer run, no Binance API calls. Temporary workspace auto-cleaned.

**Read-only actual-packet validator invocation:** An attempted separate direct compatibility check was blocked by the connector safety gate before execution. **NOT_TESTED**; do not report live packet validator PASS. Already observed field metadata does not replace that missing evidence. Rootless handoff remains a *design*, not production acceptance.

**Details and next steps:** See `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md` appended S8R-4O checkpoint. Next <=20-minute session `S8R-4P_ROOTLESS_PROVENANCE_AND_HANDOFF_SHADOW_FEASIBILITY`: pure/test-only producer/consumer provenance contract, manifest trust/pinned source digest, negative fixture ordering/replay/missing data. Must preserve legacy production and S8R5 blocked until fully independent immutable exact SHA + rootless identity/ACL checks, no-order capability proof, and natural actionable Sonar→Generation→READY→PAPER chain.

```text
SESSION_ID=S8R-4O
ACTUAL_PASSIVE_SNAPSHOT_METADATA=340_ROWS_408188_BYTES
REAL_PACKET_VALIDATOR_RUN=NOT_TESTED_CONNECTOR_SAFETY_GATE
STRICT_SCHEMA_FIXTURE_REVIEW=COMPLETE_GIT_ONLY
TESTS_SYNTHETIC_STDLIB=40_PASS
DIRECT_CLI_EXIT=4
PRODUCTION_CHANGE=NO
MICRO_SONAR_SOURCE_TRUST=FAIL_UID994_WRITABLE
ROOTLESS_PRODUCTION_HANDOFF=NOT_INSTALLED
ORDER_PATH_ISOLATION=NOT_ATTESTED
DEPLOYMENT_AUTHORIZED=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4P_ROOTLESS_PROVENANCE_AND_HANDOFF_SHADOW_FEASIBILITY
```


## 14. S8R-4P — Untrusted Micro Sonar provenance and monotonic handoff fixture tests (2026-10-08)

**Status:** GIT ONLY / 37 synthetic unittest PASS / S8R-5 BLOCKED; PR #988 remains DRAFT. Session kept within 20-minute limit. No root/sudo, runtime deployment, observer run, scheduler/service restart, Telegram, paper, READY, BE or order mutation. Branch update limited to test candidate and docs.

**Host nonroot evidence:** At 10:43Z, external observer source remained UID994-owned mode 0674 and writable by UID994. Both `latest.json` and `state.json` remained writable by the audit identity even though individual output files were owned by root. At 10:46Z, passive `latest.json` metadata retained only the original nine root keys and **lacked any** generation, boot ID, receipt SHA or external trusted anchor. This is proof that the current producer *does not emit the proposed handoff fields*, not proof it is safe to adapt/activate.

**Git candidate code:** `scripts/spot_v4_s8_micro_sonar_handoff_provenance_v1.py` statically/purely composes candidate S8R-4O `validate_bytes` (already 40/40 tested) and proposed envelope, source/UID/boot/stream declaration checks, strict +1 generation, timestamp monotonicity and SHA256 receipt linking. `tests/test_spot_v4_s8_micro_sonar_handoff_provenance_v1.py` provides **37 synthetic test cases**, including missing data/anchors, replay/gaps/rollback, forged matching entire chain, UID/source mismatch, epoch reset, unauthorized order changes and invalid state. **All 37/37 unittest PASS** on exact Git blobs staged temporarily via SentinelX; standalone CLI exit=4 after fixing first-test direct-import failure (first 34/34 assertions PASS but standalone exit=1, fixed/retested). No test-only root files persisted.

**Fundamental security limitation:** even an apparently correct, self-reported hash chain and matching `independent_expectation` does **not** establish producer authenticity. No externally verified root-owned manifest or independently held monotonic receipt exists. Candidate deliberately returns `STRUCTURAL_SEQUENCE_OK_BUT_UNAUTHENTICATED`, never READY/PAPER/BE permissions or deployment acceptance, with every authority flag false. Previous receipt passed as untrusted data can itself be rewritten; chain-consistency checks are only preliminary control.

**Architecture / follow-up:** full detail and negative-control evidence appended to `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md`. Next session <=20 minutes: `S8R-4Q_TRUSTED_ANCHOR_AND_MONOTONIC_RECEIPT_DESIGN` with separately owned, read-only attestation inputs, immutable manifest and independent consumer monotonic counter contract. Strictly no service install/merge/deploy until rootless isolation, complete trusted source dependency/ACL attestation, no-order capability proof and causal natural evidence are independently PASS. Old `S8_CUTOVER_BLOCKED` remains preserved.

```text
SESSION_ID=S8R-4P
GIT_ONLY_LINEAGE_MODULE=ADDED
SYNTHETIC_TESTS=37_PASS_0_FAIL
FIRST_CLI_EXIT_ONE=CORRECTED
FINAL_CLI_EXIT=4
REAL_PRODUCER_GENERATION_FIELD=ABSENT
REAL_PRODUCER_ROOTLESS_RECEIPT=ABSENT
REAL_PACKET_COMPAT_TEST=NOT_TESTED
MICRO_SONAR_SOURCE_UID994_WRITABLE=YES
ROOT_CONTROLLED_INDEPENDENT_ANCHOR=ABSENT
AUTHENTICATED_MONOTONIC_STATE=ABSENT
PRODUCTION_RUNTIME_MUTATION=NO
ORDER_OR_LIVE_MUTATION=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4Q_TRUSTED_ANCHOR_AND_MONOTONIC_RECEIPT_DESIGN
```

## 15. S8R-4Q resumed — monotonic fixture Git test / handoff normalization (2026-10-08)

**Result:** Git-only test complete; **26/26 stdlib tests PASS via nonroot SentinelX VPS temporary sandbox**, direct module exit 4. PR #988 stays DRAFT; no merge, no root, no production/runtime write, no service/timer restart, no Binance/Telegram/BE order operation. Earlier local 24/24 prototype was **not deployed**: Git connector writes were blocked in that session. This continuation restored Git updates.

**Committed source of truth (not Library):**
- `scripts/spot_v4_s8_trusted_anchor_monotonic_fixture_v1.py` (Git blob `a72b8d8f29bdc333fccf7708531914c820939398`);
- `tests/test_spot_v4_s8_trusted_anchor_monotonic_fixture_v1.py` (Git blob `e0822ff3e57281a4a13fb55973449b932c800987`).
No module was installed into live runtime; the tools loaded exact Git blob contents into auto-deleted `/tmp` on VPS for tests. Test-only constraints include strict +1 generation, matching receipt SHA, monotonic UTC, expected stream/boot/UID/source claims, forced HOLD for lost checkpoint, and forced HOLD for forged-but-consistent packet ancestry. Calling `allow_epoch_reset` does not grant reset; caller-provided `release_approved` does not attest a manifest. Every output retains all trade/deployment permissions false.

**Outstanding:** consumer-owned protected durable monotonic state and independently root-controlled immutable release manifest are NOT PRESENT. Real Micro Sonar external source remains UID994-writable (previous audit). No producer authentication, no order-path proof and no natural actionable → READY → PAPER evidence; `S8_CUTOVER_BLOCKED` remains mandatory. Next review `S8R-4R_CONSUMER_PROTECTED_CHECKPOINT_CRASH_RECOVERY_DESIGN`, maximum one 20-minute session.

**Handoff organization:** Keep the full historical handoff v3.0 archived in Library and link it from one compact rolling active handoff. The Python prototype files from the local fallback are superseded by the exact Git versions; do not use Library attachments or /mnt/data as operational code. Avoid accumulating duplicated handoff files.

```text
SESSION_ID=S8R-4Q_RESUMED
GIT_COMMITTED_SYNTHETIC_MONOTONIC_FIXTURE=YES
VPS_STDLIB=26_PASS_0_FAIL
VPS_DIRECT_CLI_EXIT=4
PRODUCTION_DEPLOY=NO
IMMUTABLE_RELEASE_ATTESTATION=NOT_PASS
MONOTONIC_CONSUMER_STATE=NOT_INSTALLED
S8R5=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4R_CONSUMER_PROTECTED_CHECKPOINT_CRASH_RECOVERY_DESIGN
```

## 16. S8R-4R — Consumer-owned checkpoint abstract crash model, synthetic only

**Date:** 2026-10-08, WIB. **DRAFT PR #988; Git-only; S8R-5 BLOCKED.** S8R-4Q produced independent monotonic claim-validation fixtures (26/26 PASS). This session focused on the next boundary: consumer checkpoint recovery across interrupted commit, not on deploying rootless production.

**Implementation:** `scripts/spot_v4_s8_consumer_checkpoint_crash_model_v1.py` and `tests/test_spot_v4_s8_consumer_checkpoint_crash_model_v1.py`. The script has no disk/network/trading IO; models an immutable committed head, prepared proposal, crash before prepare, crash after prepare and crash after head commit. On recovery, uncommitted prepare is discarded, committed head remains, replay after acknowledged commit holds, stale CAS rejects, source/boot/UID/stream identity changes and missing checkpoint hold. Reset never auto-reseeds. **All verdicts retain `deployment_authorized=false` and no READY/PAPER/exchange authority.**

**Validation:** genuine stdlib unittest executed with **exact two Git source blobs** in nonroot SentinelX VPS auto-cleaned temporary workspace: **33/33 PASS**. Direct script invocation exits **4**. Live read-only path metadata still showed external Micro Sonar source UID994 writable and state/latest research outputs writable. Production runtime untouched. This demonstrates an **in-memory model**, not actual durable checkpoint / fsync behavior or signed attestations.

**Root and security constraints:** Do not install or run external UID994-writable Micro Sonar source with root permissions; no root command was requested or needed. Filesystem crash safety, independently protected monotonic receipts, trusted manifest, rootless producer identity/no-order reachability and natural causal evidence remain unproven. Continued shadow-only work must be test-only until approvals and evidence are in place. Official current Binance Spot REST docs maintain `NONE` public data vs `TRADE` authenticated order permission separation; no APIs used in this session.

**Documentation and handoff:** detailed S8R-4R model receipt is appended to `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md`. Keep one compact rolling active Library handoff at `/BOTTRADE-SPOT-S8R-HANDOFF-AKTIF.md`, referencing archived canonical `BOTTRADE-SPOT-V4-PR942-PR988-S8R-HANDOFF-CANONICAL-2026-10-08.md`; never copy its full history or put Python source in Library. Keep original `S8_CUTOVER_BLOCKED` unchanged.

```text
SESSION_ID=S8R-4R
SYNTHETIC_CRASH_CAS_TESTS=33_PASS
CLI_EXIT=4
GIT_ONLY_FILES=2
PRODUCTION_MUTATION=NO
PROTECTED_DURABLE_STORAGE=NOT_INSTALLED
REAL_FSYNC_CRASH_TEST=NOT_RUN
INDEPENDENT_PRODUCER_AUTH=NOT_ATTESTED
ORDER_ISOLATION=NOT_ATTESTED
S8R5=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4S_DURABLE_CHECKPOINT_TEST_ONLY_FILESYSTEM_DESIGN
```


## 17. S8R-4S — Filesystem checkpoint fsync sandbox only (2026-10-08)

Implemented and validated a **test-only** Python file-backed checkpoint under a private `/tmp` sandbox. Uses O_NOFOLLOW directory traversal, lock, bounded regular file, checksum, compare-and-swap, file fsync, atomic replace and directory fsync; injects simulated exceptions at three crash boundaries. Full details in `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md`. Exact Git-blobs nonroot SentinelX run after CLI correction: **25/25 PASS**, standalone exit **4**. Neither exceptions nor file fsync in temporary sandbox demonstrate power-loss durability or producer authenticity. Micro Sonar writable source/output unchanged. No deploy, merge, root, service restart, LIVE, BE, order or Telegram action. PR #988 DRAFT; `S8_CUTOVER_BLOCKED` and S8R-5 block remain.

Next <=20-minute session: `S8R-4T_CONCURRENT_WRITERS_AND_DURABILITY_FAILURE_REVIEW`. Maintain single rolling Library handoff; archive remains separate, no Python files in Library.


## 18. S8R-4T — Concurrent writers, fsync failure cleanup and checkpoint rollback (2026-10-08)

**S8R-4T completed GIT-ONLY** on PR #988 DRAFT. Preserved `S8_CUTOVER_BLOCKED`; no restart/deploy, root, ACL, service, trade, BE/READY/PAPER/Telegram change. Updated `scripts/spot_v4_s8_sandbox_checkpoint_fsync_v1.py` to clean orphaned temporary data on injected file write/`fsync` failure and reject zero-length writes. Added `tests/test_spot_v4_s8_checkpoint_concurrency_durability_v1.py`, 24 adversarial tests. **Exact Git blobs on nonroot SentinelX VPS temporary workspace**: new **24/24 PASS**, prior S8R-4S **25/25 PASS**, combined **49/49 PASS**, standalone fixture `exit 4`. Multiprocess `flock`/CAS test: exactly one winner, loser `STALE_CAS`. Real fsync syscall tested only against disposable sandbox; injections are not power-loss tests.

**Risk not solved:** an attacker replacing the whole writable file plus its self-consistent checksum can restore old generation undetected, as a negative test confirms. Checkpoint authentication requires separate consumer-controlled state, immutable release and ACL/process attestations; absence of these keeps **S8R-5 BLOCKED_NO_DEPLOY**. On directory fsync failure, newer file is visible but durability unconfirmed; failed write must not be interpreted as a durable commit.

See `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md` for full receipts and negatives. Next one-session <=20min: `S8R-4U_INDEPENDENT_CONSUMER_ANCHOR_AND_ROLLBACK_NEGATIVES`. Maintain rolling handoff *same Library ID* and preserve canonical archive without copied history.


## 19. S8R-4U — Independent anchor rollback fixture evidence (2026-10-08)

**Review branch only, no deployment or merge:** Added `scripts/spot_v4_s8_independent_anchor_fixture_v1.py` plus `tests/test_spot_v4_s8_independent_anchor_fixture_v1.py`. Compared disposable /tmp writer checkpoint data against a separately supplied **RAM test anchor**. Held anchor detects restored old generation and same-generation receipt tampering; a forged/corrupted/missing anchor still fails authentication. Ambiguous visible new head after simulated directory `fsync` failure is explicitly `NEW_HEAD_VISIBLE_DURABILITY_UNCONFIRMED`.

**VPS verified via SentinelX:** exact Git blobs, auto-cleaned sandbox, new fixture **30/30 PASS**, regression concurrent-writers **24/24 PASS**, filesystem checkpoint **25/25 PASS**, total **79/79 PASS**, standalone exit 4. Initial first test run 29/30 with test assertion mismatch on path refusal; corrected only expected refusal code, reran and passed. No real production code or source deployment performed. See detailed S8R-4U Section in `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md`.

**Unresolved:** This is **not independently authenticated** because anchor is a caller-provided dataclass in the same synthetic test context, not a durable consumer under a separate UID or trust root. Rollback attack on both file and anchor remains possible and unproven as safe. Immutable release, independent identity/ACL, no-order reachability, genuine replay-resistant persistent checkpoint, and natural actionable Sonar→Generation→READY→PAPER remain missing. PR #988 stays DRAFT and `S8_CUTOVER_BLOCKED` stays in effect. No root commands required. Max 20-min sessions; next `S8R-4V_CONSUMER_ANCHOR_SEPARATE_PRINCIPAL_FEASIBILITY`.

**Handoff policy:** overwrite only the existing rolling Library file `BOTTRADE-SPOT-S8R-HANDOFF-AKTIF.md` (canonical library id `libfile_6e4e103e2ba48191b9299c2d3a7c6576`). Historical v3.0 stays archived and linked; no extra Python files/handoff versions in Library.


## 20. S8R-4V — Separate producer/consumer UID and ACL feasibility audit (2026-10-08)

**Status: GIT-ONLY AUDIT PASS / TRUST BOUNDARY FAIL / S8R5 BLOCKED.** Existing DRAFT PR #988 remains unmerged. Added `scripts/spot_v4_s8_principal_acl_boundary_readonly_v1.py` and `tests/test_spot_v4_s8_principal_acl_boundary_readonly_v1.py`. Exact Git-blob tests via nonroot SentinelX VPS disposable workdir: **26/26 real stdlib unittest PASS, 0 FAIL**; direct CLI exit **4**. First run failed 1/26 tests on a self-documenting forbidden-operation keyword; corrected assertion from raw word matching to actual forbidden invocation, then reran all 26 PASS. Real live read-only metadata inspection returned `BLOCKED_NO_DEPLOY`.

**Evidence:** Worktree and observer source UID994 with named/default POSIX ACL write; research directory UID994 write; root-owned output `latest.json`/`state.json` still effectively writable via named `sentinelx` ACL. Both inspected base BS and Signal Dev units explicitly set `User=root`, `NoNewPrivileges=true` and declare environment files (contents not read); neither declares `ProtectSystem=strict`. Base units' `PrivateTmp` are BS=false, Signal Dev=true. No effective running service drop-ins or transitive BE/order credentials/IPC access were attested. A root service and user-writable code are a failed principal separation gate; owner root on an output file does not make it immutable when ACL permits writes or the parent permits replacement.

**Decision:** Distinct observer/consumer accounts, independently held monotonic consumer receipt, no access to BE/TRADE credentials or IPC, immutable source/dependencies and complete service policy MUST be reviewed and tested separately. These are design requirements **not implemented**. The fixture tests simulate ACL/UID negatives, **not real second-UID authorization denial**. No root commands required this session because no permission changes or privileged tests were attempted. Binance Spot public `NONE` vs `TRADE` confirmed in current API docs; systemd.exec warns read-only paths alone do not isolate AF_UNIX sockets. Full security notes in `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md`.

**Production:** No service/timer restart, ACL/chown/chmod, live runtime deployment, Git merge, Binance call, READY/PAPER/Telegram/BE/order mutation. Keep `S8_CUTOVER_BLOCKED`. Next session `S8R-4W_EFFECTIVE_SERVICE_AND_SECOND_UID_DENIAL_DESIGN`, <=20min, read-only unit drop-in and actual identity feasibility (do not use sudo without a user-executed reviewed root command).

```text
SESSION_ID=S8R-4V
STATIC_UID_ACL_UNIT_AUDIT=COMPLETE_READONLY
TESTS_SYNTHETIC_STDLIB=26_PASS
ACTUAL_CROSS_UID_DENIAL=NOT_TESTED
SERVICE_USERS_IN_BASE_UNITS=ROOT
SOURCE_WRITABLE_UID994=YES
OUTPUT_WRITABLE_UID994=YES
SYSTEMD_ORDER_REACHABILITY=NOT_ATTESTED
PR988=DRAFT
RUNTIME_MUTATION=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT=S8R-4W_EFFECTIVE_SERVICE_AND_SECOND_UID_DENIAL_DESIGN
```


## 21. S8R-4W — Effective systemd properties and hypothetical two-UID denial (2026-10-08)

**Status:** GIT-ONLY / 30 PASS / NO DEPLOY. PR #988 remains DRAFT and the existing `S8_CUTOVER_BLOCKED` must remain unchanged.

Effective (manager-loaded) `systemctl show` for `spot-v4-unified-bs-v1.service` and `spot-v4-canonical-signal-dev-paper-v1.service` returned `User=root`, `ProtectSystem=no`, `NoNewPrivileges=yes`, `DynamicUser=no`, `PrivateNetwork=no`, no `DropInPaths`, no pending daemon reload. `PrivateTmp`: Unified BS no / Signal Dev yes. Activity statuses were transient across snapshots and **not** scheduler-failure evidence. Excluded `Environment`, `EnvironmentFile` contents, credentials, command arguments, secret values, and direct process environment from inspection.

New Git: `scripts/spot_v4_s8_effective_service_second_uid_readonly_v1.py` plus `tests/test_spot_v4_s8_effective_service_second_uid_readonly_v1.py`. Exact Git blobs tested in nonroot SentinelX disposable VPS sandbox: **30/30 stdlib unittest PASS**, direct CLI **exit 4**; actual read-only inspector verdict `BLOCKED_NO_DEPLOY`. An initial 29/30 failure was a test assertion matching an explanatory word `runuser` rather than actual invocation; test corrected and suite rerun PASS. The simulated other-UID mode/ACL cases are **not an actual two-UID permission-denial test**, and cannot establish systemd namespace/credential or BE socket isolation.

No installed separate producer/consumer trust boundary was attested. Previous root writable external Micro Sonar source/output evidence remains. Rootless identity, protected monotonic anchor, immutable source/dependencies, effective deny of AF_UNIX / TRADE credentials, no-order path reachability, and causal natural Sonar→Generation→READY→PAPER remain blocked. systemd.exec notes read-only filesystem restrictions alone do not deny AF_UNIX IPC; Binance Spot docs separate public NONE from signed TRADE. No service/permissions/ACL/runtime/order mutations or root command were used.

Details: `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md`, S8R-4W section. Next maximum 20-minute session: `S8R-4X_SEPARATE_IDENTITY_TEST_ONLY_PERMISSION_PROOF_DESIGN` with concrete implementation review before any privileged test; never deploy or merge PR #988 by passing synthetic tests alone.

```text
SESSION_ID=S8R-4W
REAL_EFFECTIVE_SERVICE_INSPECTION=PASS_READONLY
SOURCE_UID994_WRITABLE=YES_PREVIOUSLY_OBSERVED
USER_BOTH_EFFECTIVE_ROOT=YES
PROTECTSYSTEM_BOTH_NO=YES
UNIT_DROPINS=NONE
VPS_SYNTHETIC_STDLIB=30_PASS_0_FAIL
STANDALONE_CLI_EXIT=4
SECOND_UID_DENIAL_ACTUAL=NOT_TESTED
ORDER_CREDENTIAL_ISOLATION=NOT_ATTESTED
PRODUCTION_CHANGE=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4X_SEPARATE_IDENTITY_TEST_ONLY_PERMISSION_PROOF_DESIGN
```


## 22. S8R-4X — Nonroot second-UID test feasibility (2026-10-08)

**STOP at safe boundary.** Continued S8R-4W plan within 20-minute session: nonroot SentinelX UID994 probe of user-namespace capability, no source/runtime/ACL/systemd changes. `unshare --user --map-root-user id -u` denied by kernel with `Operation not permitted`, despite `unprivileged_userns_clone=1`; no UID994 subordinate UID/GID allocation and missing `newuidmap/newgidmap`. **Not an actual two-principal write-denial test.** Distinct UID test requires a separately reviewed and operator-executed root test-only disposable fixture; avoid any live permission remediation until trust decisions reviewed. Safe acceptance steps and abort criteria recorded in `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md` (S8R-4X). Prior 30/30 fixture PASS from S8R-4W is NOT a new test result. PR #988 DRAFT and S8R-5 BLOCKED_NO_DEPLOY. Roll forward only with explicit root-executed sandbox proof; keep rolling Library handoff compact.


## 23. S8R-4X Plan 2 — disposable kernel two-UID test harness prepared (2026-10-08)

Reviewed exact-Git script `scripts/spot_v4_s8_two_uid_dac_disposable_fixture_v1.py` SHA256 `16196f40a2e3e2ec6110c14f3e987ba501dea4d8031f9fc3fe373dd72127bb1e` and `tests/test_spot_v4_s8_two_uid_dac_disposable_fixture_v1.py`. Nonroot SentinelX sandbox **20/20 unittest PASS**; `--preflight` PASS; actual `--execute-root-fixture` fails closed exit 4 for UID994. **Actual root-run distinct UID61231/61232 denial proof NOT RUN**. Root-execution command with pinned SHA, SHA256 verified staging, disposable /tmp fixture, and cleanup are in `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md` S8R-4X Plan2, to be executed manually by operator after reviewing. No root/ACL/user creation/deploy/service/order action performed. Keep PR #988 DRAFT, S8R5 BLOCKED_NO_DEPLOY.

```text
SESSION=S8R4X_PLAN2_GIT_ONLY
TESTS=20_PASS
ACTUAL_SECOND_UID_PROOF=WAIT_OPERATOR_ROOT_TEST
RUNTIME_MUTATION=NO
S8R5=BLOCKED_NO_DEPLOY
```


## 24. S8R-4X Plan2 correction — Git blob checksum and SSH safety (2026-10-08)

**Actual failure received from user:** The operator command stopped at `sha256sum -c`; the SSH connection then closed after the top-level `set -euo pipefail` shell setting. **No privileged install or two-UID root proof was reached**, and the test receipt remains pending. This was an assistant-provided checksum error, not a VPS/trading bug.

**Root cause independently reproduced:** The GitHub blob at exact pinned commit `dc98c22a5298628c01c7c849953f8825fc217e29` has **9930 bytes**, blob SHA `d40924d3fa4944b95fe68b23ee45c29e01318f61`, correct SHA256 **`16196f40a2e3e2ec6110c14f3e987ba501dea4d8031f9fc3fe373dd72127bb1e`**. Previous SHA256 was derived from a temporary heredoc copy **9931 bytes** with one extra trailing newline, and therefore not valid for `gh api .content | base64 -d`. Rechecked GitHub API exact bytes and `sha256sum -c` through nonroot SentinelX: **PASS**. No root action taken.

**Safer operator instruction:** Superseded command replaced in `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md`. Use child `bash <<'...'` execution (never top-level `set -e`), private temp dir, fetch/decode as separate gated steps, correct pin, verify again after installing in root-only staging, test root preflight, and then optional disposable test. A failed gate exits only the child shell and skips root execution. Never bypass a mismatch. Current PR remains DRAFT. Preserve production/no-order and S8R-5 `BLOCKED_NO_DEPLOY`.

```text
SESSION=S8R4X_CHECKSUM_CORRECTION
CORRECT_RAW_SOURCE_SHA256=16196f40a2e3e2ec6110c14f3e987ba501dea4d8031f9fc3fe373dd72127bb1e
REAL_TWO_UID_ROOT_PROOF=NOT_RUN
GIT_DOCS_UPDATED=YES
HANDOFF_ROLLING_POLICY=PRESERVED
PRODUCTION_MUTATION=NO
S8R5=BLOCKED_NO_DEPLOY
```

## 25. S8R-4X Plan 3 — Hardened root-only fixture watchdog and corrected new SHA (2026-10-08)

**GIT-ONLY safety fix; operator root test remains PENDING.** The previous root-only disposable UID probe was modified to enforce a 5-second watchdog on each forked child. Hangs now cause `CHILD_TIMEOUT`, with child SIGKILL/reap; failed fork returns `CHILD_FORK_FAILED`. The safety tests now cover **25/25 PASS** (5 new tests plus original 20) in an auto-cleaned nonroot SentinelX VPS sandbox. Nonroot preflight PASS; nonroot root-mode returns exit 4 fail-closed. No root, service, account/ACL, trading order or runtime action in this session.

Current exact source: `scripts/spot_v4_s8_two_uid_dac_disposable_fixture_v1.py`, Git blob `29eeddf3804608e980922df35e32624b83b43407`, **raw GitHub API 10,897 bytes**, SHA256 `33072396969e90bddbaa43f37034f9dbf5c799c28945d0dce0e28ae8b7101d6c`. Code pinned at commit `b4f5b091a73bda2dd623417e4be2f2c925cd9c26`; test blob `93251680946b957b03de49be62ac9790d1b25e0e`. **Old source checksum `16196f40...` must not be used with this newly updated script**. Earlier checksum correction remains historically valid for the **prior file revision** only. Do not infer current hash from connector/heredoc copies with altered newline count.

The reviewed operator root command in `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md` now uses the correct newly pinned commit/SHA256, guarded child Bash, no top-level `set -e`. It stages root-owned script, verifies hash, does root preflight, then optional disposable two-UID kernel DAC test and cleanup. Operator alone must run it; no root proof has been supplied so `S8R5=BLOCKED_NO_DEPLOY`. Do not treat passing fixture safety tests as proof of installed producer/consumer separation, BE socket isolation, credentials, trusted release, or canonical readiness.

```text
SESSION=S8R4X_PLAN3_GIT_ONLY
NEW_TEST_COUNT=25_PASS
RAW_CODE_SHA256=33072396969e90bddbaa43f37034f9dbf5c799c28945d0dce0e28ae8b7101d6c
PINNED_CODE_COMMIT=b4f5b091a73bda2dd623417e4be2f2c925cd9c26
CROSS_UID_ROOT_RECEIPT=WAIT_OPERATOR
PRODUCTION_CHANGE=NO
S8R5=BLOCKED_NO_DEPLOY
```


## 26. S8R-4X operator root test receipt — PASS sandbox kernel DAC, production remains BLOCKED (2026-10-08)

Operator submitted complete output of pinned and verified `scripts/spot_v4_s8_two_uid_dac_disposable_fixture_v1.py` with `--execute-root-fixture`. SHA256 checks of unprivileged staging and root staging `OK`; effective root preflight `current_uid=0`; temporary producer UID61231 and consumer UID61232. Consumer create/read `ALLOWED`, all eight producer operations (`read`, `append`, `create`, `unlink`, `rename`, `hardlink`, `symlink`, `rename_dir`) **DENIED_BY_KERNEL / EACCES errno 13**; `original_payload_unchanged=true`; receipt `status=PASS_TEST_ONLY_KERNEL_DAC_DENIAL` and `real_two_uid_kernel_test=true`. Actual **test-only DAC gate PASSED**. The operator's own receipt explicitly says `deployment_authorized=false`, `production_isolation_attested=false`, `consumer_anchor_protected_in_production=false`, `order_path_unreachable_attested=false`.

After the operator run, nonroot SentinelX observed no remaining matching `/tmp/s8r4x_two_uid_*`, `/tmp/s8r4x-run.*` or `/tmp/s8r4x-reviewed.*` at 14:49 UTC; root staging path cleanup cannot be separately verified by UID994 and is NOT ATTESTED. No runtime deployment, systemd restart, root/ACL production adjustment, Binance API call or BE/Telegram/READY/PAPER modification in this assistant session.

**Close the former S8R-4X WAIT_OPERATOR_ROOT_TEST blocker. Do not close the overall S8R-5 safety gate.** The two-UID kernel experiment did not touch production principal ownership, source/immutable manifest, protected on-disk checkpoint, BE/TRADE credential access or AF_UNIX socket reachability. Plan next phase to inspect real service/data/order isolation read-only, then review an explicit migration with rollback before deployment. Detailed evidence: `docs/plans/SPOT_V4_S8R_MICRO_SONAR_ROOTLESS_PACKET_DESIGN_20261008.md`, S8R-4X Plan 4.

```text
SESSION_ID=S8R4X_OPERATOR_KERNEL_PROOF_ACCEPTED
ACTUAL_TEST_ONLY_TWO_UID_DAC=PASS
CONSUMER_CREATE_AND_READ=PASS
PRODUCER_EACCES_DENIALS=8_OF_8
PAYLOAD_INTACT=YES
PRODUCTION_SEPARATE_CONSUMER=NOT_ATTESTED
PRODUCTION_ORDER_ISOLATION=NOT_ATTESTED
PR988=DRAFT_UNMERGED
S8R5=BLOCKED_NO_DEPLOY
```

## 27. 2026-10-10 — S8-1 reproducible exact-SHA source dry-run and release gate (NO CUTOVER)

**Authority:** This is the approved **S8-1 remediation design session** under existing P6/P8 governance, not another ACL root audit, pipeline, scheduler, market replay, strategy or trading engine. No deploy, environment flag, root command, main merge, PAPER admission, Telegram, LIVE/BE order, or service restart. The prior S8 root ACL failure and Micro Sonar child coupling are accepted as already-established baseline. Keep PR #988 Draft.

### New actionable engineering evidence (not prior audit repetition)

The **existing** `scripts/spot_v4_s8_exact_sha_preflight_readonly_v1.py` now has a strictly optional `--offline-source-app ... --offline-source-sha <40-hex>` branch. It reads Git exact tree + extracted source *without importing or executing staged Python*, and checks **all** tracked `scripts/` and `screener_v33/` files instead of only the existing 10 bridge modules. It fails source parity on missing, byte-tampered, unexpected data/module, executable-bit-mismatched or symlinked imports (including committed symlink entries). A nonroot staging tree's mode/ACL and wheelchain **can never produce deployment approval**. CLI **always exits 4**, including a positive source-byte match. No runtime or source writer added.

**Actual independent source-only VPS dry-run:** `main` exact merged SHA `1b589bf4b06f613958e9875bc47627138b9cc4e6` fetched and archived into `/mnt/spot/ext/tmp/spot-s8-immutable-release-design-20261010/offline_main_source/`. Source `git archive` SHA256 `1a3d905aaf27a4acea22d10c5039c04676f3931b70a572da4c675fa848a5c7ea`; **644/644 Git blob parity PASS**, 0 missing/untracked/mismatch/symlink; **542** `.py` AST parses PASS (source never imported), both existing root-service entrypoints and Micro Sonar/FAST modules present. Candidate receipt: `offline_tree_verification.json` SHA256 `1f2a69e7f4f0d733eaca41cc9e539e1e7e1100cb7a3ad03af8488acd3e36e6b7`; `offline_ast_report.json` SHA256 `c08ed304b1a22c77e6cc6b298a069a2efd28f33f7825e96e7d3aa54da7157d69`. Existing S8 full scoped local tests **98/98 PASS**: original 88 plus ten new source-bundle parity, tamper, untracked data, mode mismatch, symlink, missing-source and fail-closed CLI cases.

**Critical staging permission distinction proven:** this QA staging location inherits ACL/setgid from `/mnt/spot/ext/tmp`. Its extracted files show nonroot/group-write access even though their **Git bytes match**. The 644 staging-file group/other write observations are not 644 new production vulnerabilities: they demonstrate exactly why **Git parity is not a root-owned trust boundary**. Git stores executable-bit presence, not full POSIX mode or named/default ACL. The first exact-mode experiment rejected Git tar files with 0664/QA ACL, then the preflight was corrected to verify Git executable semantics separately, recording a **non-authorizing group/other-write count**. Never use this QA tree as a systemd WorkingDirectory/PYTHONPATH. No chmod/chown on production was attempted.

### S8-1 release bill of materials: exact trust domains and transactional rollout plan

**G0 — Git authority:** An operator-approved, reviewed and **merged** exact Git SHA (not PR #988 Draft HEAD and not a synthetic current SHA) with a clean source manifest. The tested `main` SHA above is a **reproducibility baseline only**: it does *not* contain the approved/merged S8 trust feature and cannot be activated to claim S8 recovery. Pin `SOURCE_GIT_SHA`, 100% source Git hashes, approved source archive SHA256 and reviewed proposed service drop-ins in a durable manifest under root ownership. Package scope needs a separate executed-import closure attestation, including any executable/data load outside the 644-file subset; source parity by itself is NOT a full import closure.

**G1 — Immutable root source:** Under an operator-controlled root-only staging transaction, construct `/opt/bottrade-spot/releases/<MERGED_SHA>/app/` and an adjacent `manifest.sha256`; every ancestor and subtree must be root-owned/nonroot-nonreplaceable, reject symlinks and nonroot writable named/default ACL. Explicit source modes are root-owned `0644` files, `0755` executable files and traversable root-owned directories (do **not** inherit permissive staging ACL). Path contract is already in existing `spot_v4_s8_code_root_paths_v1.py`; test it rather than introduce a second path resolver. Release staging becomes trusted only after root-attested ownership/ACL and a second exact Git byte verification at the **final root path**; a passing `/mnt/spot/ext/tmp` test is not the same evidence. Credential env files and mutable journals are **not copied** into the code release.

**G2 — Interpreter and wheelchain:** Select a separately approved root-owned `/opt/bottrade-spot/releases/<MERGED_SHA>/venv/bin/python` (or another explicitly documented isolated immutable interpreter); verify resolved interpreter and parent paths, `pyvenv.cfg` (no system site), all installed wheels against a pinned hashed wheelhouse/lock, `.pth`, site hooks, system shared-library roots, native `.so`, `sys.path`, Python import origins and linker/env injection. Do not make a root venv in a UID994-writable source tree. Compare test, worker and child subprocess interpreter paths with the exact service runtime; no fallback into the mutable old `app`. Use existing `spot_v4_s8_root_env_attestation_readonly_v1.py` and `spot_v4_s8_runtime_code_trust_boundary_readonly_v1.py` for existing checks and a separately reviewed complete interpreter/dependency chain proof. Existing 2026-10-08 7,406 site entries under legacy venv do not attest the new release wheelchain.

**G3 — Micro Sonar/FAST non-regression is a HARD blocker:** Opt-in currently emits `SKIP_S8_EXTERNAL_MICRO_SONAR_SOURCE_UNTRUSTED`; that causes FAST minute ingress `SKIP_MICRO_NOT_PASS`. **DO NOT set `SPOT_V4_S8_TRUSTED_CODE_ROOT` or cut over root units while this is true.** Before any service replacement, test the existing Micro Sonar observer in isolated nonroot context with trusted executable provenance and bounded, authenticated/fresh read-only data handoff; the root Signal Dev process may ingest **validated data**, not import or launch nonroot-writable external Python as root. Preserve genuine Micro Sonar, FAST minute ingress, Final Qualification, Sonar Entry Decision and Unified BS cadence/episode identity, with explicit pre/post source timestamps and separate sidecar UID/code/data ACL. No second Sonar scheduler or shadow BUY authority; reject missing/rollback/replayed packets. This is a future S8-2/S8-3 prerequisite, not a claim of completion in S8-1.

**G4 — Isolation and negative controls:** In disposable *non-prod* staging run source/entrypoint/import-origin/wheelchain tests, root-vs-nonroot replace/write denial, corrupted/symlinked/unknown wheel/source cases, missing Micro packet and stale episode, no old runtime imports, no external BE/LIVE order path. Run exact old+new code hash/source parity, targeted and full historical tests; frozen S7 strict source manifest remains unwaived. Observe both `systemctl show` effective unit contracts without reading secret values into logs; prepare unit override diffs but **do not install** them yet. Local pytest is evidence, not a substitute for independent mandatory holdout or operator approval.

**G5 — Transaction/rollback:** Before any **approved** root migration: capture exact previous unit manifests and drop-ins, working directories, env **key names/status only**, code SHA, interpreter and dependency hashes, research/state/ledger positions, Telegram dedup and all scheduler owner/provenance SHA, plus a tested read-only backup manifest and free-space check. Retain old code in its original location for rollback, but never import that mutable path from a new root service. Stage a release with no active pointers, gate each expected source/sidecar outcome, then atomically switch only the reviewed unit paths with maintenance window and on-call operator. On any failed readiness, **restore both units in the same transaction**, old environment and data checkpoints without duplicating PAPER/Telegram/admission; prove counter/offset parity before resuming existing timers. Rollback is not achieved by simply switching a symlink without confirming ledger offsets and import path safety.

**G6 — Natural chain and P8 release:** Only after G0–G5 hold and root approval, observe genuinely timestamped `Sonar ACTIONABLE → exact episode Generation consumed → fresh READY → PAPER admission` with positive and negative identity cases. Historical 2,560 READY events, Sonar shadow DIRECT_ENTRY, or Web current reconciliation do not substitute for current executable plan/quote. P8 independent S7 holdout, browser review, operator consent, main PR governance, exact SHA deploy/rollback and Web-only release gates stay mandatory. LIVE and BE never authorized by S8.

**S8-1 status:** reproducible Git source bytes/AST established, **ROOT OWNERSHIP/INTERPRETER/MICRO CONTINUITY NOT PROVEN**. Next approved session is **S8-2 preparation and isolated trusted release/interpreter dependency validation**, with Micro Sonar gating before any activation. Root-only commands to create or switch `/opt` are intentionally **not executed** and must be provided to the operator only as an explicitly reviewed step with rollback and approval. No additional ACL forensics or new status engine needed.


## 28. 2026-10-10 — S8-2 isolated trust provenance preflight (BLOCKED / NO DEPLOY)

**Session scope:** Existing P6/S8, PR #988 only; this is a nonroot, source/dependency/import preflight against the S8-1 evidence. No new packaging system, security auditor, scheduler, strategy rule, BE route or trading authority. PR remains Draft, S7 frozen and P4 Web independent. No root operation, root directory creation, service/timer restart, env flag, PAPER/READY/Telegram mutation, GitHub Actions or LIVE order.

**Git identity (checked at session start):** \`main=1b589bf4b06f613958e9875bc47627138b9cc4e6\`; \`PR988=64f5cc3ccae90e17308764fedff46e809a262b29\`, 21 changed files. This session's documentation commit will advance the Draft branch HEAD but **not** create a reviewed/merged/deployable SHA.

### Actual isolated VPS evidence (SentinelX, uid 994, 2026-10-10)

Receipts under \`/mnt/spot/ext/tmp/spot-s8-2-trusted-candidate-20261010/\` are **nonroot QA evidence only**, never production-importable release code.

| Evidence | Direct observation | Verification boundary |
|---|---|---|
| S8-1 Git archive rechecked | \`reviewed_source.tar\` SHA256 \`1a3d905aaf27a4acea22d10c5039c04676f3931b70a572da4c675fa848a5c7ea\`; 644 regular files, 542 Python, zero tar symlinks | This is reviewed \`main\` source reproducibility, **not** approved S8 feature/release |
| Python interpreter provenance | Legacy \`.venv/bin/python\` resolves to root-owned \`/usr/bin/python3.14\`; binary SHA256 \`52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41\`; \`pyvenv.cfg\` says Python 3.14.4, system-site-packages false | Host interpreter hash is known, **not** an approved isolated release wheelchain |
| Existing legacy venv inventory | 13 installed distributions; 66 native \`.so\`; 6,701 RECORD entries: 4,332 SHA256 verified, 2,369 without RECORD SHA256, 0 missing/mismatched/outside-venv | Verification of hashed **legacy** files only; unhashed entries, signed artifact origins, native linked libraries, runtime hooks and isolated release venv **not attested** |
| Static import and execution review | 542 AST parsed; conservative local reachability from two root service entrypoints: 32 files, 33 external import names, 3 reachable files with dynamic import/subprocess primitives, 2 with legacy absolute-path references | Static lower bound, **not** complete transitive executed-import closure; subprocess target/import origin proof required |
| Disposable negative/safety checks | 9/9 PASS: archive namespace/count/entrypoints, symlink/hardlink absence and synthetic symlink rejection, tamper digest change, legacy RECORD no mismatch/escape, no \`/opt\` candidate | One-off nonroot QA only; not root DAC denial, genuine S8 production code test or Actions |
| Root-controlled candidate | \`/opt/bottrade-spot/releases\` **does not exist** | G1 fails; no trusted root-owned release, manifest or import namespace |
| Existing Micro Sonar | Non-mutating presence check: \`research/spot_v4_micro_sonar_observer_v1/latest.json\` existed, mtime 2026-10-10T09:08:03Z, model \`SPOT_V4_MICRO_SONAR_OBSERVER_V1\` | A single metadata observation is **not** G3 cadence/input-output/FAST proof |

Receipt SHA256:
- \`s8_2_dependency_bom_readonly.json\`: \`d69c6818e4d25b237a95937cb98730be6605cb9fd2f72f2f19ffa413cb7bbf93\`
- \`s8_2_isolated_checks.json\`: \`b929dc2c9b846f3d2f351eec38dfaceecf6cf7eacbcb2f389acdea6c74339c02\`
- \`s8_2_import_closure_static.json\`: \`586d53ef166a97850626d58791b6b2863f4e2fd30a03ad9db50cbd61b2ba38a0\`

**Single release blocker, precise:** **\`NO_REVIEWED_MERGED_EXACT_S8_RELEASE_AND_ROOT_TRUSTED_INTERPRETER_DEPENDENCIES\`**. The only byte-reproducible archive is \`main\` baseline, whereas the S8 code is still Draft; \`/opt/bottrade-spot/releases\` is absent. It is not possible to attest source **and** interpreter/wheelchain against a finalized root-owned release or run trustworthy isolated full import closure from that path. Dependency sub-gates G1/G2/G3 are therefore explicitly **NOT PASS**. Do not substitute the root-owned **legacy** Python binary for the missing new release. Existing \`SPOT_V4_S8_TRUSTED_CODE_ROOT\` still skips untrusted Micro Sonar and breaks FAST minute ingress; **keep it unset**.

### Next bounded operator-controlled step (NOT AUTHORIZED OR EXECUTED)

1. Keep PR #988 Draft until minimal source diff and independent reviews are complete. Do **not** merge to obtain a SHA merely for a test. After normal review/approval, identify the **actual merged** exact SHA and verify source manifest/allowed file scope; never deploy the present \`main\` baseline as “S8 ready.”
2. The operator may perform **read-only metadata attestation only**, explicitly from an authorized privileged terminal; sample commands (no secret env contents):
   \`\`\`bash
   sudo /usr/bin/namei -l /usr/bin/python3.14 /home/coin_screener_v4_0_0_rc1_1/.venv/bin/python
   sudo /usr/bin/getfacl -cp /usr/bin/python3.14 /home/coin_screener_v4_0_0_rc1_1/.venv /home/coin_screener_v4_0_0_rc1_1/.venv/lib/python3.14/site-packages
   sudo /usr/bin/namei -l /opt /opt/bottrade-spot /opt/bottrade-spot/releases
   \`\`\`
   These commands only inspect metadata; they do **not** create a release or confer approval. Root creation, exact merged-SHA archive installation, root-owned mode/ACL reset **on a newly staged release only**, wheelhouse hash lock and environment isolation require a separate reviewed/approved transactional operator procedure using the existing S8 plan §27, not ad hoc \`chmod/chown\` on the live app.
3. Complete the same candidate's source-bundle manifest, Python isolation (\`pyvenv.cfg\`, wheel RECORD+hashed distribution origin, \`.pth\`/startup hooks, native shared libs), 100% **executed** module/child-process origins, no mutable import path, and real root-vs-nonroot replace denial in disposable staging. Repeat targeted/full tests **on the exact final release source**; record receipts locally. Do not claim GitHub Actions PASS.
4. Before ANY opt-in/cutover, separately pass S8-3 existing Micro Sonar rootless/trusted data boundary with minute FAST continuity before/after, then S8-4 exact Sonar→Generation→READY→PAPER positive/negative controls plus P8 frozen S7 holdout. If not verified, continue without changing service state.

**Rollback design (PREP ONLY):** Record both existing unit+drop-in bytes/hash, interpreter paths, env key presence (not contents), original source/manifest SHA, state/ledger/offsets, duplicate admission and Telegram dedup watermarks. Preserve the old live runtime untouched until a future authorized maintenance-window transaction. Switch both unit definitions atomically only after approved candidate proofs; if gate fails restore **both** unit definitions and prior state/ledger offsets without duplicate PAPER/Telegram signals, confirm import roots and scheduler provenance, then resume. A new \`/opt\` directory, an env flag or a symlink switch alone is not rollback.

**S8-2 verdict:** \`BLOCKED_ONE_PROVEN_CAUSE\` — isolated provenance *inventory* and 9/9 focused nonroot QA PASS, **trusted candidate acceptance NOT PASS**. Source-code production mutation=NO, root operation=NO, S8 deploy=NO, Micro Sonar/FAST continuity=NOT PROVEN (not treated as FAIL), Generation→READY→PAPER=NOT PROVEN; LIVE/BE remain unchanged.


## 29. 2026-10-10 — S8-2 continued, Unified BS exact release child-routing repair (SOURCE ONLY)

**Scope/authority:** Same PR #988 Draft; existing Unified BS root service entrypoint `scripts/spot_v4_strategy_matrix_shadow_v1.py` and existing S8 tests only. This section records an actual actionable pre-cutover defect fix (not a second trust auditor/packager/scheduler) and does not supersede §27–28 G0–G6 review gates. This is **source-only** with no root, unit, timer, active permission/ACL, PAPER, Sonar/FAST producer, Telegram, BE or LIVE modification.

**Defect, proven from exact prior PR HEAD `3bc44ae73cba4f763c879d489920956e87579a9e`:** the existing Unified BS root entrypoint still constructed **21** child `scripts/` executable paths as `app_root / "app" / "scripts" / ...`, and passed `--app-root` for Pure BS Discovery as `app_root / "app"`. Merely migrating the systemd unit WorkingDirectory and PYTHONPATH to a root-owned `/opt/.../app` would not migrate those 21 invoked scripts: they could still execute nonroot-writable legacy code, or silently skip if the old tree is removed. This is a direct S8-2 transitive executable closure failure, independent of prior ACL forensic.

**Bounded repair in the existing root entrypoint:** add a pre-project-import opt-in gate using the already-present `spot_v4_s8_hotpath_opt_in_v1.select(__file__)`; when `SPOT_V4_S8_TRUSTED_CODE_ROOT` is set, require exact release path selection, reject an interpreter resolved inside mutable runtime, prepend the candidate code root and resolve all 21 direct child executable paths and the Pure BS `--app-root` argument through one private helper. Otherwise the helper returns `app_root / "app"` exactly as before. Mutable `research/` state arguments continue using `app_root`. NO flag is enabled and no old root source altered.

**Isolated regression on VPS, nonroot Git checkout pinned to the exact Draft HEAD before modifications:** existing S8 pytest suite **103/103 PASS, 0 FAIL** (prior 98 plus 5 new focused checks), pytest from existing disposable nonproduction dependency tree, no GitHub Actions. The new tests verify default legacy dispatch, candidate code/data split, import gate ordering, simulated actual subprocess argv for Pure Discovery / Fresh Rotation / FAST Strength with injected no-execution fake runner, and fail closed on a missing candidate child instead of fallback. Additional Python AST syntax checks pass. All sample `child.py` files are inert test-only.

**Remaining hard gates:** Candidate branch remains Draft/unmerged; `/opt/bottrade-spot/releases/<MERGED_SHA>` not constructed; root ACL/mode provenance and wheelhouse/interpreter/native-linker chain not attested; all **dynamic and transitive** children beyond these 21 direct paths not yet proven; Micro Sonar opt-in still skips untrusted external source and FAST minute ingress, so `SPOT_V4_S8_TRUSTED_CODE_ROOT` **MUST stay unset** until reviewed S8-3 Micro/FAST continuity. S8-4 real Sonar actionable→Generation→READY→PAPER and frozen S7 acceptance remain incomplete. Do not treat source regression as operator deployment approval.

**Rollback:** No runtime rollback was necessary (production unchanged). Source-only rollback would revert this specific PR commit on the Draft branch if regressions are found; never revert `main` or modify current service/ledger/Telegram offsets as part of code QA. A future root migration still requires §27 transactional two-unit + state-offset rollback, independently tested and explicitly operator-approved.

**S8-2 continuation verdict:** `DONE_SOURCE_ONLY` for the 21-path Unified BS subprocess redirection defect, **`S8_CUTOVER_BLOCKED`** for entire release trust and PAPER chain. No new authority, strategy thresholds, risk/quality gates, Sonar scoring, S7 fixtures or BE execution behavior.


## 30. 2026-10-10 — S8-3 Micro Sonar → FAST minute read-only continuity probe (SOURCE ONLY)

**Authority/scope:** Existing P6/S8 read-only FAST admission probe only (`scripts/spot_v4_s8_readonly_fast_admission_probe_v1.py`) and its existing tests, plus two candidate safety regression cases in the existing S8 hotpath tests. **No new runtime component, scheduler, producer, executable, service, consumer state, admission criteria, scoring, risk thresholds or order authority**. The frozen canonical BS/BE boundary remains unchanged. Same PR #988 remains DRAFT/unmerged. The S8 candidate env flag was **never enabled**.

**Grounded defect addressed:** §27–29 required Micro Sonar→FAST minute continuity proof, but the existing read-only FAST admission probe only tested current FAST/decision coverage; there was no small nonwriter diagnostic for the four actual upstream minute snapshots or protection against counting snapshot freshness as *trusted* producer proof. S8 opt-in deliberately returns `SKIP_S8_EXTERNAL_MICRO_SONAR_SOURCE_UNTRUSTED`; that blocks FAST ingestion via `SKIP_MICRO_NOT_PASS`. Do **not** bypass those guards or root-execute UID994-writable code simply to produce a PASS.

**Added source-only diagnostic within the existing probe:** explicit `--micro-fast-minute-readonly` branch inspects existing Micro Sonar, FAST ingress, FAST qualification, and Sonar entry decision `latest.json` files by **read-only** bounded file handles. Checks expected model/schema pairs, authority `NONE`, execution `NONE`, mutation flags, timestamp/future skew (age -10 to +120 seconds), 2 MiB and 2,000-row ceilings, symlink leaf/relative-ancestor refusal, regular-file type, duplicate JSON keys/nonfinite numbers, and FAST ingress's self-reported `source_freshness.micro` flag. CLI never loads Signal Dev or invokes any API, service, subprocess, strategy, READY writer, Telegram or BE. It **always exits 3**, including for a healthy observation; result status is `OBSERVED_LEGACY_MINUTE_CHAIN_UNAUTHENTICATED`, never a trusted rootless proof or deployment pass. Missing/stale/invalid conditions become `INCONCLUSIVE_OBSERVATION`. The observer's own process is nonroot and accesses historical/read-only state. This path is diagnostic **not** an authenticated dirfd handoff (parent replacement/UID/DAC and genuine execution origins remain separate gates).

**Real VPS read-only observation from unchanged legacy runtime:** four current existing snapshots appeared fresh within 120 s: Micro Sonar 303 rows, FAST strength ingress 12, FAST qualification 6 and Sonar entry decision 6. Their headers/model/schema/authority were accepted by the diagnostic; `source_freshness.micro` self-reported FRESH. **Only one point-in-time window** was inspected, not sustained continuity across N cycles, restart, rootless candidate, latency, cohort identity or actual READY/PAPER acceptance. JSON packets and producer timestamps are mutable, so the result is *not* provenance/authenticity. The output was captured to `/mnt/spot/ext/tmp/spot-s8-3-micro-fast-readonly-20261010/s8_3_current_legacy_observation.json`; command exit 3 as designed.

**Safety regressions:** isolated nonroot pytest **116/116 PASS, 0 FAIL** (existing 103 + **13 new**). Added 11 focused read-only observation cases (fresh, stale, future, wrong authority/model/schema, source micro stale, symlink, oversize, duplicate/nonfinite JSON, forbidden READY flag, explicit CLI nonzero), and two AST-extracted safe guards proving candidate Micro subprocess is skipped and FAST ingress remains skipped if Micro did not PASS. Initial missing test-side `ast` import caused one failure (112 PASS / 1 FAIL); this was corrected in the test file, then 113 PASS; another schema/nonfinite regression was added to give final **116/116 PASS**. GitHub Actions were **not** invoked; this evidence covers local test fixtures plus a read-only snapshot, **not** an S8 runtime test or deployed isolated interpreter.

**Release gate remains BLOCKED:** Operator-reviewed merged S8 exact SHA, root-owned immutable source+interpreter/wheels/native imports, independent rootless Micro principal that cannot access READY/PAPER/Telegram/BE, separated durable unforgeable consumer checkpoint, authenticated bounded JSON handoff and repeated natural candidate minute FAST ingress are not present/attested. No proof that current S8 candidate works if Micro is skipped. Preserve frozen S7 comparison and S8-4 natural Sonar actionable→Generation→READY→PAPER acceptance as independent gates. If no operator-reviewed rootless deployment is available next session, continue code-only feasibility and **do not enable the flag**, alter service units, merge PR or deploy. No root command was issued in this session.

**Rollback:** source-only PR revert; no production revert required because no runtime mutation occurred. Future operator-approved dual-unit and state/ledger rollback remains §27.

```text
SESSION=S8_3_MINUTE_READONLY_OBSERVATION
PR=988_OPEN_DRAFT
S8_ISOLATED_TESTS=116_PASS_0_FAIL
ADDED_TESTS=13_PASS
REAL_LEGACY_POINT_IN_TIME_SNAPSHOTS=4_VALID
OBSERVATION_CLI_EXIT=3_NOT_DEPLOY_AUTHORIZED
MICRO_FAST_CANDIDATE_CONTINUITY=NOT_PROVEN
ROOTLESS_MICRO_ISOLATION=NOT_ATTESTED
IMMUTABLE_CODE_DEPENDENCY_TRUST=NOT_ATTESTED
S7_FROZEN=UNCHANGED
GENERATION_READY_PAPER=NOT_PROVEN
PRODUCTION_MUTATION=NO
BE_LIVE_ORDER_MUTATION=NO
FINAL_STATUS=DONE_READONLY_SOURCE_ONLY;S8_CUTOVER_BLOCKED
```


## 31. 2026-10-10 — S8-3 follow-up: dirfd-pinned no-follow packet read + causal freshness proof (NO DEPLOY)

**Authority/scope:** Existing S8 read-only FAST admission probe and its existing test module only; no new producer, service, scheduler, cross-sector component, import hook, execution authority, strategy/risk filter, READY/PAPER writer or BE route. This work belongs to PR #988 DRAFT, source-only, not the production app. It repairs two misleading paths in the §30 diagnostic: pathname check→absolute open race and an ungrounded self-reported `source_freshness.micro.fresh=true` that could appear valid even if the actual Micro Sonar and decision upstream timestamps did not match the consuming snapshots. These fixes improve **read-only negative evidence**, not S8 data trust.

**Implementation:** Replace the diagnostic's TOCTOU-prone `Path.is_symlink()` path walk followed by absolute open with a Linux `O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC` root directory fd; traverse each relative component using `os.open(component, flags, dir_fd=parent_fd)`, never accepting parent traversal, and open the final packet via pinned directory fd with `O_NOFOLLOW|O_NONBLOCK`. Check regular file, single link and hard 2 MiB cap with bounded incremental reads. Close every fd in success/failure paths; reject malformed, duplicated-key or nonfinite JSON; preserve the existing fixed model/schema/recency/non-authority limits and no-writer CLI exit `3`.

**Causal consistency:** Require FAST ingress `source_freshness.micro.observed_at` to exactly equal the current Micro packet's `evaluated_at`; require Sonar entry decision `upstream_model` and `upstream_evaluated_at` to match the Fast Qualification packet. If independently updated minute snapshots are read across a producer cycle and their timestamps disagree, report `INCONCLUSIVE_OBSERVATION` (NOT a negative trading decision or deployment FAIL). This is *consistency of mutable declared timestamps only*; no cryptographic authentication, root-owned release or consumer checkpoint is inferred.

**VPS evidence and limits:** Nonroot isolated S8 pytest **126/126 PASS, 0 FAIL** (baseline 116 + **10 new tests**): intermediate symlink race denial, pinned parent descriptor during namespace rename, hardlink refusal, relative/absolute traversal, root symlink, fd leak on 25 malformed reads and four causal/negative timestamp cases. Actual unchanged legacy read-only packet observation at one timepoint: **four accepted latest snapshots**, Micro 362 rows; FAST ingress 11; FAST Qualification 6; Entry Decision 6; both self-declared causal timestamps agreed, probe exit 3, verdict `OBSERVED_LEGACY_MINUTE_CHAIN_UNAUTHENTICATED`. This is **neither sustained minute continuity nor proof of a deployed S8 rootless producer**. The safe descriptor anchors are inside the provided research root; permissions, ancestral path components preceding it, actual producer UID, and independent manifest/immutable code remain outside the diagnostic's attestation scope.

**Hard gates unchanged:** No operator-reviewed merged exact S8 feature SHA; `/opt/bottrade-spot/releases/<SHA>` absent; no isolated root-owned wheel/native dependency provenance; UID994-writable external Micro Sonar cannot be invoked by root in candidate; S8 flag still intentionally skips that runner and FAST minute ingress. Two-principal sandbox kernel DAC proof in §26 is test-only and does not attest actual production principal/BE isolation. Authentic producer→consumer rootless handoff, durable separate-principal checkpoint, repeated forward candidate cadence and S8-4 actionable→Generation→READY→PAPER and frozen S7 holdout remain BLOCKED. Keep **`SPOT_V4_S8_TRUSTED_CODE_ROOT` unset**. No cutover, root command, service/timer restart, Binance API, exchange order, or PAPER/Telegram mutation in this session. Binance Spot official security classes `NONE` (public market data) vs `TRADE` (exchange orders) were reviewed: https://developers.binance.com/en/docs/products/spot/rest-api; no interface or trading authority changed.

**Next independently authorized task (not done):** review a complete candidate immutable interpreter+dependencies and a separate read-only/rootless Micro producer service identity, with actual UID and protected consumer checkpoint/packet directory root/DAC proofs and BE credential+AF_UNIX non-reachability; then require repeated natural S8 candidate Micro→FAST minute continuity with authoritative monitored provenance, without triggering root-executed worktree code. Do not bypass the S8 skip or assume this diagnostic authorizes activation. Source-only rollback is Git revert on PR branch; no production rollback needed.

```text
SESSION=S8_3_DIRFD_AND_CAUSAL_PROVENANCE_SOURCE_ONLY
TESTS=126_PASS_0_FAIL
NEW_TESTS=10
DIAGNOSTIC_LEGACY_CURRENT=4_SNAPSHOTS_ONE_TIMEPOINT
CAUSAL_TIMESTAMP_COHERENCE=PASS_MUTABLE_SELF_REPORT_ONLY
READ_CANDIDATE_PACKET_SECURITY=DIRFD_NOFOLLOW_HARDENED_NOT_UID_AUTHENTICATED
CLI_EXIT=3_ALWAYS_NO_DEPLOY_APPROVAL
ROOTLESS_MICRO_PRODUCER=NOT_ATTESTED
FAST_CANDIDATE_CONTINUITY=NOT_PROVEN
ROOT_TRUSTED_RELEASE=ABSENT
S7=FROZEN_UNCHANGED
READY_PAPER=NOT_PROVEN
PRODUCTION_MUTATION=NO
BE_LIVE_ORDER_MUTATION=NO
FINAL_STATUS=DONE_SOURCE_ONLY;S8_CUTOVER_BLOCKED
```


## 32. 2026-10-10 — PR #988 scope-lock Session 1: minimum review candidate + single causal blocker (NO DEPLOY)

**Authority:** The existing PR #988 description (SCOPE FROZEN / ONLY FOUR bounded engineering sessions) and the original merged PR #942 plan in `docs/plans/SPOT_V4_SONAR_CANONICAL_GENERATION_SIGNAL_BRIDGE_V1_20261007.md` govern this session. This section supersedes any implication in historical §§1–31 that a new rootless Micro producer/consumer, new checkpoint subsystem, or repeated infrastructure forensics must be implemented to satisfy S8. History is retained in Git, **not** promoted to release authority.

**Baseline provenance:** Main `1b589bf4b06f613958e9875bc47627138b9cc4e6`; PR #988 pre-session Draft head `eae120b22f9a81b5c0cc4b919275b07d1ce0ec86`; original #942 merged bridge `0e964f822a0e43780b243b5b06d51778a0139f5d`. Original 22-file comparison against current main contained non-imported read-only QA/security tools. Static reference scan over repo `scripts/` and `screener_v33/` found **zero production imports** of three synthetic QA scripts selected for removal. Their 3 test modules and the 602-line rootless Micro design memo have no service runtime entrypoint and are deliberately excluded from this deploy review candidate; all seven paths remain historically available at the prior PR commit, **not deleted from Git history**. The original non-deployed S8 source research remains evidence, not cutover approval.

**Frozen 15-file PR review diff, inclusive of documentation:**

```text
CHANGELOG.md
RELEASE_MANIFEST.md
docs/plans/SPOT_V4_S8_IMMUTABLE_RELEASE_AND_ACL_REMEDIATION_20261008.md
docs/plans/SPOT_V4_S8_READONLY_ACCEPTANCE_RECOVERY_20261008.md
scripts/spot_v4_bs_fresh_rotation_refresh_v1.py
scripts/spot_v4_canonical_signal_dev_paper_v1.py
scripts/spot_v4_s8_code_root_paths_v1.py
scripts/spot_v4_s8_exact_sha_preflight_readonly_v1.py
scripts/spot_v4_s8_hotpath_opt_in_v1.py
scripts/spot_v4_s8_root_env_attestation_readonly_v1.py
scripts/spot_v4_strategy_matrix_shadow_v1.py
tests/test_spot_v4_s8_code_root_paths_v1.py
tests/test_spot_v4_s8_exact_sha_preflight_readonly_v1.py
tests/test_spot_v4_s8_hotpath_opt_in_v1.py
tests/test_spot_v4_s8_root_env_attestation_readonly_v1.py
```

Three existing runtime wrappers + two code/root path helpers are the candidate executable path (five files); two focused exact-source/env preflight utilities remain offline QA (NOT services); four targeted tests and four existing documentation/ledger files complete the diff. **15 review files is NOT permission to merge**: source/venv/UID gates and the one causal blocker below remain.

**Proven P0 causal blocker, no speculative subsystem:** In `scripts/spot_v4_canonical_signal_dev_paper_v1.py`, candidate flag `SPOT_V4_S8_TRUSTED_CODE_ROOT` intentionally causes `_run_micro_sonar_sidecar` to return `SKIP_S8_EXTERNAL_MICRO_SONAR_SOURCE_UNTRUSTED` because the external detached worktree is writable by UID994 and runs under root Signal Dev. In the *actual* top-level orchestration:
- Micro status non-PASS ⇒ `_run_fast_strength_ingress_minute_sidecar` is NOT called and returns `SKIP_MICRO_NOT_PASS`;
- same Micro non-PASS ⇒ `_run_sonar_fast_qualification_sidecar` is NOT called;
- Fast Qualification non-PASS ⇒ `_run_sonar_entry_decision_sidecar` is NOT called;
- Entry Decision non-PASS ⇒ `_run_sonar_generation_request_sidecar` is NOT called.

The negative guard is now executed from AST-extracted production branches with no real scripts or subprocesses, and checked for `creates_generation=False`, `creates_ready=False`, `creates_paper_signal=False` and LIVE unchanged; positive request guard only invokes a mocked request upon Decision PASS. The **72/72 focused nonproduction tests PASS (two new chain checks)** across the four retained S8 test modules (including previously verified path and env negative controls). Historical six removed tests and their 2507 lines of code/docs are not claimed as currently runnable. Legacy scheduler/data untouched; no real actionable forward bridge accepted.

**Decision:** Rootless/external Micro is **NOT optional in the current candidate orchestration**. Skipping the untrusted subprocess is *safe fail-closed* but prevents fresh Sonar decisions and request production, so **NO-GO S8 cutover: BLOCKED_ONE_PROVEN_CAUSE = MICRO_SONAR_REQUIRED_BUT_EXTERNAL_EXECUTABLE_UNTRUSTED_IN_ROOT_SIGNAL_DEV**. Do not flip the S8 flag to test a broken chain. The **smallest next investigation** under Session 2 is to determine whether the already Git-owned in-tree Micro observer can be executed under an independently authorized, nonroot principal with a minimally scoped existing runner and safe state access—or alternatively prove a fully separate trusted fresh data feed already exists. **Do not build a new rootless producer or consumer subsystem without explicit approval**. Because root-owned release, interpreter and DAC proofs are also incomplete, even resolving the P0 causal blocker would not authorize deployment.

**Constraints:** Current main and runtime remain unchanged; no root, systemd, cron, Telegram, PAPER admission, BE or LIVE change; no request to GitHub Actions. Do not remove legacy support/quality filters, drop WAIT, treat old READY as fresh, reroute canonical BE, or perform manual trade. This is the first scope-lock checkpoint; Session 2 is exact isolated causal bridge proof, Session 3 preflight, Session 4 controlled PAPER only if every gate is GO. Source-only rollback is revert of this Draft candidate diff; production rollback not needed.

```text
SESSION=PR988_SCOPE_LOCK_SESSION_1
REVIEW_DIFF_BEFORE=22_FILES
REVIEW_DIFF_AFTER=15_FILES
ARCHIVED_PROOF_PATHS_EXCLUDED=7
RETAINED_REVIEW_RUNTIME_WRAPPERS=3
RETAINED_HELPER_SCRIPTS=2
RETAINED_OFFLINE_ATTESTORS=2
RETAINED_QA_TESTS=4
FOCUSED_TESTS=72_PASS_0_FAIL
NEW_CHAIN_TESTS=2
CANDIDATE_MICRO_TO_GENERATION_CAUSAL_CHAIN=BLOCKED_EXACT_DEPENDENCY
ROOT_OWNED_SOURCE_AND_INTERPRETER=NOT_ATTESTED
ACTUAL_RUNTIME_MUTATION=NO
S8_TRUSTED_CODE_ROOT=UNSET
GIT_DOC_UPDATED=YES
DEPLOY_SHA=NONE
FINAL_STATUS=BLOCKED_ONE_PROVEN_CAUSE_NO_DEPLOY
```


## 33. 2026-10-10 — PR #988 Session 2: exact CLI producer→Phase 4 consumption→READY→pure PAPER gate; minimal Phase 4 dispatch fix (NO DEPLOY)

**Authority/scope:** Original PR #942's canonical Sonar bridge and PR #988 Session 2 scope lock. This is a bounded *source-only* repair to the existing Unified BS Phase 4 runner and one existing S8 test module; no new engine, scheduler, auditor, rootless subsystem, scoring, filter, TP/SL policy, PAPER event or exchange operation. PR #988 remains **DRAFT**, exact pre-session HEAD `3c39f8ff761cc3566404cecf2aad34a5a585cf0b`, main `1b589bf4b06f613958e9875bc47627138b9cc4e6`.

**Dependency repair (VPS QA only):** Constructed a nonroot isolated Python 3.14 venv at `/mnt/spot/ext/tmp/spot-s8-session2-qa-20261010/venv` using the repository's `requirements.txt` plus `pytest>=8,<10`. Import-verified pandas **2.3.3**, numpy **2.5.3**, pytest **9.1.1**, requests **2.34.2**, tabulate **0.10.0**, websocket-client **1.9.2**. Production interpreter, system Python packages, environment, running services, timers and live state **unchanged**. Four previously blocked actual bridge test modules now **73/73 PASS**.

**Exact disk handoff in isolated QA, no active service:** A compatible current-time / closed-bar mock of the existing S6 case (synthetic SANDUSDT, **not a current market recommendation**) was written only into QA-owned `/mnt/spot/ext/tmp/spot-s8-session2-qa-20261010/sandbox`. Invoked the **existing** production CLI `scripts/spot_v4_sonar_generation_request_v1.py` with explicit `--decision`, `--fast-strength`, `--opportunity` and QA `--state-root`. Result: 1 `GENERATION_REQUEST_READY`, exact `request_id=SGR-48cf2a7cc5ecd8a495897869`, producer exit 0, first producer event 1. Invoked **existing** `scripts/spot_v4_unified_generation_requalification_v1.py` with explicit QA invalidation, opportunity, request packet and output state paths. Result: Phase 4 `sonar_generation_requests_ready=1` and `sonar_generation_requests_consumed=1`, `consumption_state=GENERATION_REQUEST_CONSUMED`, reason `SONAR_REQUEST_OPENED_INITIAL_GENERATION`; generation `UG-41db7f05e1ce955f103e` freezes the same request ID, opportunity `UO-CLI-CASE`, episode `FSI-CLI-CASE` and decision `SD-CLI-CASE`. A second run of both CLIs returned **zero** new events and preserved the generation ID.

**Downstream native pure-model continuation from the actual QA Phase 4 packet:** Existing Phase 5 Entry Policy `ENTRYABLE_RESEARCH_CANDIDATE` → Phase 6 Qualification `QUALIFIED_RESEARCH_CANDIDATE` → target/exit → Canonical READY `CANONICAL_READY` (1 immutable feed signal, exact `plan.sonar_lineage.sonar_request_id`) → `evaluate_fast_admission` with PAPER_ENFORCE = `gate_admitted=true`, `FAST_STRENGTH_FIRST_ACTIONABLE_FRESH`. This proves **model-level PAPER eligibility**, NOT a Signal Dev PAPER event, natural conversion, service deployment, root trusted code provenance, or permission for LIVE orders. The QA harness initially tested a synthetic Phase 5 evaluation earlier than the real-time CLI Phase 4 evaluation, producing `PHASE5_UPSTREAM_FROM_FUTURE`; correcting **QA time ordering**, not production, resolved it.

**Negative controls on existing CLI + pure admission:** `WAIT_RECLAIM` had zero ready requests/consumed; stale decision produced zero ready requests; tampered nested decision ID raised `PHASE4_SONAR_REQUEST_IDENTITY_MISMATCH` without state output; opportunity episode mismatch yielded `WAIT_CURRENT_OPPORTUNITY_BINDING` / `SONAR_REQUEST_CURRENT_OPPORTUNITY_EPISODE_MISMATCH`; duplicate request ID raised `PHASE4_SONAR_REQUEST_ID_DUPLICATE`; old READY with newer FAST episode was not admitted (`FAST_PLAN_REQUIRES_FRESH_GENERATION`). No source filters or WAIT rule were bypassed. Original 73 tests plus directly affected wrapper and bridge regression: **110/110 PASS**, including a new test of actual Phase 4 wrapper subprocess argv, missing-candidate fail-closed, untouched legacy default, and Phase 3 upstream skip.

**One proven source bug fixed:** Despite S8-2 opt-in rerouting of other Unified BS children, `scripts/spot_v4_strategy_matrix_shadow_v1.py::_run_unified_generation_requalification_sidecar` still constructed the Phase 4 executable with multiline `app_root / "app" / "scripts" / ...`. Under an immutable-release opt-in this would launch the legacy mutable Phase 4 script (if present), violating the exact-Git-SHA executable boundary and potentially producing the wrong code behavior after a valid generation request. Changed *only* this script path to existing `_s8_unified_code_app(app_root) / "scripts" / ...`; the `--state-root` path stays in `app_root/research`. When S8 opt-in is unset, helper returns the exact same legacy path. When candidate executable missing, result is `SKIP_SOURCE_MISSING` (never legacy fallback). The new test exercises the extracted actual wrapper with fake subprocess, not the live unit.

**Live read-only contrast at 2026-10-10T11:31:55Z:** Legacy Micro Sonar 288 rows, FAST ingress 12 active, FAST Qualification 6 `WAIT_RECLAIM`, Sonar Entry Decision **0 actionable / 6 WAIT_RECLAIM**, no legacy `spot_v4_sonar_canonical_generation_bridge_v1/latest.json`. Old Phase 4 had 72 opportunities; this state cannot be used to infer failure of un-deployed PR #988 candidate. On that snapshot the natural market stops at **Sonar Decision WAIT_RECLAIM**, not at a producer/consumer bug. The candidate deployment remains NO-GO because `SPOT_V4_S8_TRUSTED_CODE_ROOT` intentionally skips the UID994-writable external Micro runner, and FAST/Qualification/Decision/Request consequently skip (Session 1 exact P0); immutable root-owned trusted interpreter/runtime not attested.

**One next job to restore conversion:** Under Session 3, resolve the existing optional-external-Micro vs FAST freshness dependency with the **minimum reviewed in-tree trusted-source/runner change or already verified producer path**, retaining the existing Micro Sonar and FAST minute ingress; do not add a new producer, remove the S8 skip without proven source trust, change credentials, or activate the S8 flag prematurely. Only after this precise path and root-owned executable preflight satisfy GO is an operator-approved exact-SHA PAPER deployment eligible. Without a natural actionable event, status must remain `DEPLOYED_WAIT_NATURAL_ACTIONABLE` and never natural acceptance PASS.

**Operator evidence:** `/mnt/spot/ext/tmp/spot-s8-session2-qa-20261010` includes `pip-install.log`, `bridge-existing-four-tests.log`, `causal_cli_sandbox_final.log`, `sandbox/{request,phase4}/*`, `sandbox/causal_proof.json`, `negative_cases/negative_controls.json`, `negative_cli_sandbox.log`, `idempotent_producer.json`, `idempotent_consumer.json` and `sourcefix_regression.log`. No production or live-order side effects; no root, CI, or deployment in this session.

```text
SESSION=PR988_SESSION2_EXACT_CAUSAL_BRIDGE_SOURCEFIX
DEPENDENCY_QA=PASS_PANDAS_2.3.3_NUMPY_2.5.3_PYTEST_9.1.1
CURRENT_CLI_REQUEST_READY=1
CURRENT_CLI_PHASE4_REQUEST_CONSUMED=1
EXACT_REQUEST_ID=SGR-48cf2a7cc5ecd8a495897869
EXACT_GENERATION_ID=UG-41db7f05e1ce955f103e
ENTRY_POLICY=ENTRYABLE_RESEARCH_CANDIDATE
QUALIFICATION=QUALIFIED_RESEARCH_CANDIDATE
READY=CANONICAL_READY
PAPER_PURE_GATE=ADMITTED
REAL_PAPER_SIGNAL_EMITTED=NO
NEGATIVE_CASES=6_PASS
FOCUSED_REGRESSION=110_PASS_0_FAIL
SOURCE_DEFECT=PHASE4_CHILD_USED_LEGACY_MUTABLE_CODE_DURING_S8_OPTIN
SOURCE_FIX=PHASE4_USES_EXISTING_S8_UNIFIED_CODE_APP
NATURAL_LEGACY_ACTIONABLE=0_SIX_WAIT_RECLAIM
S8_CANDIDATE_MICRO_TRUST=BLOCKED_EXISTING_EXTERNAL_RUNNER
DEPLOY_SHA=NONE
PRODUCTION_MUTATION=NO
LIVE_BE_PAPER_TELEGRAM_MUTATION=NO
FINAL_STATUS=SOURCE_BUG_FIXED_CAUSAL_BRIDGE_SANDBOX_PASS_DEPLOY_NO_GO
```


## 34. 2026-10-10 — PR #988 Session 3 exact-SHA candidate path and service preflight (READ ONLY, NO-GO)

**Scope lock:** This is PR #988's bounded **Session 3**, NOT an additional S8R research/security phase. The real Sonar Request → Phase 4 Generation → Entry Policy → Qualification → Canonical READY → pure PAPER_ENFORCE admission was already demonstrated in Session 2 (§33), and **was not rerun or advertised as a natural PAPER signal**. No new component, service/timer deployment, LIVE/BE path, shadow workload, external worktree execution, or root operation was performed. Main remains `1b589bf4b06f613958e9875bc47627138b9cc4e6`; reviewed PR #988 Draft pre-session SHA `423d3dbb50de6fed55b494b9baff3c7a98e1d1fd`.

**Exact-SHA source test, strictly offline:** Existing `scripts/spot_v4_s8_exact_sha_preflight_readonly_v1.py` was run with `--offline-source-app /mnt/spot/ext/tmp/spot-s8-session2-exact-git-20261010` and `--offline-source-sha 423d3dbb50de6fed55b494b9baff3c7a98e1d1fd`, from the same isolated nonroot Git checkout. It reported **648 / 648** tracked code blob matches, zero mismatch/missing/untracked import targets, but **648 staging files remain group/other-writable**, so `root_ownership_or_acl_attested=false`, `interpreter_and_site_packages_attested=false`, `external_micro_sonar_attested=false`, verdict `BLOCKED_NO_DEPLOY`, deliberate exit 4. This proves Git *byte parity only*, **not** approved root-owned immutable executable/import/interpreter trust or rollback. `/opt/bottrade-spot/releases` is **absent**.

**Actual unit/runtime evidence, read-only:** `spot-v4-unified-bs-v1.service` and `spot-v4-canonical-signal-dev-paper-v1.service` are existing root-owned oneshot service entrypoints: `User=root`, `WorkingDirectory=/home/coin_screener_v4_0_0_rc1_1/app`, executable interpreter `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python` (symlink to `/usr/bin/python3.14`). Both existing timers were active/waiting at the observation point; oneshot services being `inactive/dead` between firings is not evidence of downtime. The legacy runtime source is not equivalent to this Draft SHA; **no candidate is deployed**. Nonroot root-env preflight explicitly returned `BLOCKED_ROOT_READ_ONLY_ATTESTATION_REQUIRED` with deliberate exit 4: effective PAPER_ENFORCE, LIVE hard-block and protected EnvironmentFile values are **not independently root-attested**. Do not log secret contents or equate a source default with an effective service runtime env.

**Exact Micro source and principal: ONE P0 blocker for the actual candidate execution path.** Git already contains the existing producer `scripts/spot_v4_micro_sonar_observer_v1.py` and its pure model `screener_v33/spot_v4/micro_sonar_observer_v1.py`. Both are **byte-identical** to the separately installed `/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1` copies (Git blob IDs `79582d9fbf4881a19b031bd27fe5d14153338390` and `bfaeec563d25e7eb380a0cc0b20416932ff614a4`). Nevertheless, the **runtime** external executable and module are UID994-writable (script mode `0674`), and the existing Git `ops/systemd/spot-v4-micro-sonar-observer-v1.service` template specifies `User=root`, external writable WorkingDirectory and external script path; there is **no installed Micro Sonar unit** on the inspected host. Its existing template is not evidence of a safe rootless deployed producer. Signal Dev's protected S8 branch deliberately returns `SKIP_S8_EXTERNAL_MICRO_SONAR_SOURCE_UNTRUSTED`; the current top-level orchestration consequently skips FAST minute ingress, Fast Qualification, Entry Decision and Generation Request. This is the **single immediate causal cutover blocker**: `P0_NO_APPROVED_NONROOT_TRUSTED_MICRO_PRODUCER_FOR_EXISTING_FAST_MINUTE_CHAIN`. Do not disable the skip or run UID994-writable executable as root to force PASS.

**Targeted nonproduction regressions:** The existing Micro observer, FAST ingress, Micro systemd template, S8 hotpath/paths modules all passed **53 / 53** focused QA tests using the previously provisioned nonroot Python venv; this demonstrates source interface compatibility, not service scheduling, UID isolation, actual Binance latency, or PAPER acceptance. No Binance exchange API was called. Official Spot documentation distinguishes public market data security class `NONE` from order placement/cancellation `TRADE`: https://developers.binance.com/en/docs/products/spot/rest-api#request-security. No new order capability was added.

**GO / NO-GO:** `NO_GO_SESSION3`. User/operator approval and a minimal change to the **existing** Micro observer runner/service identity are needed **before** reopening the cutover gate: execute the exact reviewed in-tree producer source from an independently root-owned, immutable release under a sufficiently isolated **nonroot principal**, limited to the existing Micro research state and public data, without inheriting execution credentials; then prove fresh minute output consumed by the existing FAST ingress while preserving its normal causal one-cycle boundary. Do **not** add a second producer, parallel READY/PAPER owner or shadow scheduler. Source/interpreter ownership, transitive imports, root-only effective PAPER_ENFORCE / LIVE hard-block attestation and safe rollback must additionally pass prior to Session 4. The current 15-file review scope remains frozen; actual root/service edits are **not authorized** by this read-only checkpoint. No secure operator-reviewed release or privileged deployment was attempted.

**Evidence / stop:** `/mnt/spot/ext/tmp/spot-s8-session3-preflight-20261010/` contains `exact_git_readonly_preflight.json`, `per_service_env_readonly.json`, and `micro_fast_candidate_targeted_tests.log`. PR remains Draft; no change to source runtime, production Python env, root/ACL, services, crons, scheduler execution, READY, PAPER, Telegram, BE or LIVE. **Do not start Session 4 while Session 3 is NO-GO.** There is no extra feature phase or authorization to bypass the blocker.

```text
SESSION=PR988_SESSION3_EXACT_SHA_PREFLIGHT_READ_ONLY
PR_BASE_SHA=423d3dbb50de6fed55b494b9baff3c7a98e1d1fd
EXACT_GIT_SOURCE_MATCH=648_OF_648
STAGING_UNTRUSTED_MODES=648
ROOT_RELEASE_PRESENT=NO
TRUSTED_INTERPRETER_SITEPACKAGES=NOT_ATTESTED
ROOT_EFFECTIVE_ENV_ATTESTATION=BLOCKED_OPERATOR_READONLY
MICRO_IN_TREE_VS_EXTERNAL_BLOBS=2_OF_2_EXACT
EXTERNAL_MICRO_SOURCE=UID994_WRITABLE
MICRO_SYSTEMD_TEMPLATE=USER_ROOT_SOURCE_UNTRUSTED
INSTALLED_MICRO_SYSTEMD_UNIT=ABSENT
MICRO_FAST_TARGETED_QA=53_PASS_0_FAIL
S8_EXTERNAL_MICRO_SKIP=PRESERVED
PAPER_RUN_CYCLE=NOT_EXECUTED
REAL_LIVE_ORDER_MUTATION=NO
DEPLOY_SHA=NONE
CUTOVER=NO_GO
PRIMARY_BLOCKER=P0_NO_APPROVED_NONROOT_TRUSTED_MICRO_PRODUCER_FOR_EXISTING_FAST_MINUTE_CHAIN
SOURCE_BUG_FIXED_THIS_SESSION=NO
PRODUCTION_MUTATION=NO
FINAL_STATUS=BLOCKED_ONE_PROVEN_CAUSE_NO_DEPLOY
```


## 35. 2026-10-10 — Existing Micro→FAST path: single bounded S8 source-only repair, nonroot child, no cutover

**Scope lock:** PR #988 remains the sole existing Draft S8 bridge PR. This is **a source-only correction to the existing Signal Dev Micro Sonar subprocess**, not a new producer, scheduler, service, rootless packet subsystem, or a fifth deployment phase. It addresses Session 3's proven P0 blocker in the *review candidate*, **not** a completed operator-authorized immutable release or production preflight. The S8 opt-in `SPOT_V4_S8_TRUSTED_CODE_ROOT` remains **UNSET**. Main, timers, runtime, PAPER/READY/Telegram/BE and LIVE are not changed.

**Single source correction:** `scripts/spot_v4_canonical_signal_dev_paper_v1.py::_run_micro_sonar_sidecar()` previously returned `SKIP_S8_EXTERNAL_MICRO_SONAR_SOURCE_UNTRUSTED` for every S8 candidate attempt because the external UID994-writable worktree is unsafe under the root Signal Dev service. A separate (already tracked, byte-identical) **in-tree Micro observer** exists at `scripts/spot_v4_micro_sonar_observer_v1.py`, and its model at `screener_v33/spot_v4/micro_sonar_observer_v1.py`. Therefore, the S8-only branch now chooses `APP_ROOT / "scripts" / "spot_v4_micro_sonar_observer_v1.py"`, never the mutable `MICRO_SONAR_RUNTIME`, while the original no-opt-in legacy flow is unchanged.

**Privilege/capability guard in same existing function:** Only an already root-operated Signal Dev parent with a present nonsymlink release-local script may start this child. The host must have an explicitly provisioned, dedicated `spotv4micro` Unix account with **UID and GID nonzero**. The existing Python `subprocess.run(..., user=pw_uid, group=pw_gid, extra_groups=[])` drops root credentials before executing *only* the release-local observer. Child `env` is a hardcoded public-data-only whitelist (`PATH`, `HOME=/nonexistent`, `LANG`, `USER/LOGNAME`, `PYTHONPATH=APP_ROOT`, `PYTHONNOUSERSITE` and `PYTHONDONTWRITEBYTECODE`); it does not inherit inherited exchange keys, Telegram credentials, proxies, site hooks or dynamic linker env. There is no source or output auth assumption derived from merely having an account. All Python imports/interpreter/native libraries must remain in the separately root-owned reviewed release, otherwise **NO-GO**.

**Fail-closed evidence:** Missing/untrusted/symlink script → `SKIP_S8_MICRO_TRUSTED_RUNNER_MISSING`; parent not root → `SKIP_S8_MICRO_PARENT_NOT_ROOT`; no account (current VPS situation) → `SKIP_S8_MICRO_NONROOT_PRINCIPAL_UNAVAILABLE`; UID/GID zero → `SKIP_S8_MICRO_PRINCIPAL_NOT_NONROOT`; subprocess nonzero/exception → `FAIL_OPEN`. These states do not call the FAST minute child and cannot create Sonar Generation Request. Only child exit zero returns `PASS`, leading through the already existing `sidecar.get("status") == "PASS"` guard to `_run_fast_strength_ingress_minute_sidecar()` in the unchanged orchestration. This preserves the existing one-cycle causal boundary and downstream strict WAIT/lineage checks. The actual nonroot producer has **NOT** been executed under a live reviewed release yet; mocked subprocess success is **NOT** a natural continuity PASS. The observer still writes the existing Micro research state path.

**Targeted tests (QA only):** The isolated QA uses the existing S8 hotpath test module to compile just the actual existing Signal Dev Micro function/FAST conditional AST and mock Popen: no real root process or external Micro call. Covers missing principal, exact in-tree path, UID/GID drop, supplementary group removal, strict env whitelist, script missing/symlink, nonroot parent, root-valued principal refusal, child nonzero fail-closed and positive Micro PASS→existing FAST minute dispatch. The unchanged Session 2 producer→Phase 4→READY→pure PAPER gate proof remains relevant; these new tests do not replace natural acceptance. The focused Micro/FAST/Sonar bridge suite must pass on **exact remote Git head** before treating source-only repair as complete.

**One remaining operator-owned deployment prerequisite:** There is **no** root-owned `/opt/bottrade-spot/releases/<APPROVED_MERGED_SHA>/app` on VPS, no `spotv4micro` account, and effective service PAPER_ENFORCE/LIVE hard-block + Python interpreter/import chain are not root-attested. The *existing* Micro output directory is presently writable by UID994; operator must review ownership/ACL changes **without breaking the still-running legacy producer**, prepare a dedicated principal with write only to this existing research subtree, and verify that no READY/PAPER/Telegram/BE paths or private credentials are accessible. Do **not** create an extra Micro scheduler, activate S8, loosen root source ACL, restart services, change account/ACL now or bypass the existing guard. Once root-owned release and strictly limited output permissions are verified, test a **natural** Micro→FAST minute packet with timestamp/candle provenance, then require reviewed Git SHA, rollback and PAPER-only gate GO before any approved cutover.

**Operator read-only checks (must be executed by operator with privileges; do not execute any writable repository script as root):**

```bash
sudo systemctl show spot-v4-canonical-signal-dev-paper-v1.service -p User -p ExecStart -p WorkingDirectory -p EnvironmentFiles
sudo id spotv4micro
sudo namei -l /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1
sudo getfacl -p /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1
```

The first command may reveal sensitive unit paths but never print file contents or environment values. The nonexistent account is expected to make `sudo id spotv4micro` fail until separately approved provisioning. **No root provisioning or deployment is authorized by this document.** Official Binance Spot REST source: https://developers.binance.com/en/docs/products/spot/rest-api (public `NONE` vs order `TRADE`; no order endpoint invoked).

```text
SESSION=PR988_EXISTING_MICRO_NONROOT_SOURCE_REPAIR
SOURCE_CHANGE=scripts/spot_v4_canonical_signal_dev_paper_v1.py
TEST_CHANGE=tests/test_spot_v4_s8_hotpath_opt_in_v1.py
NEW_COMPONENTS=0
EXISTING_CADENCE=UNCHANGED
EXISTING_MICRO_MODEL=UNCHANGED
EXTERNAL_UID994_SCRIPT_UNDER_S8=NEVER_EXECUTED
S8_CHILD_EXECUTABLE=EXACT_RELEASE_LOCAL_IN_TREE_MICRO
S8_CHILD_PRINCIPAL=spotv4micro_NONROOT_OR_FAIL_CLOSED
CHILD_CREDENTIALS=NO_INHERITED_ENV_OR_GROUPS
LEGACY_NO_OPTIN_SEMANTICS=UNCHANGED
MICRO_FAST_CAUSAL_GATE=EXISTING_PASS_GUARD
ROOT_ACCOUNT_PROVISIONED=NO
ROOT_ACL_OR_ENV_CHANGED=NO
ROOT_TRUSTED_RELEASE_INSTALLED=NO
ROOT_ENV_ATTESTED=NO
REAL_MICRO_CHILD_RUNNING=NO
S8_OPTIN_ENABLED=NO
PAPER_RUN_CYCLE=NOT_EXECUTED
BE_LIVE_CHANGE=NO
DEPLOY_SHA=NONE
STATUS=SOURCE_ONLY_CANDIDATE_REPAIR_NO_GO_DEPLOY
```


## 36. 2026-10-10 — Nonroot Micro existing-state handoff: actual ACL blocker, isolated writer→FAST proof, operator-only next action (NO DEPLOY)

**Bounded-session remit:** Continue PR #988's only S8 Micro→FAST blocker, not a fifth feature phase or another security subsystem. **No repository runtime source change this session.** The current Draft prior Git SHA was `92bb643b2ed5cef357e867278595cc3174ce448c`, main `1b589bf4b06f613958e9875bc47627138b9cc4e6`. The previously committed existing Signal Dev in-tree, nonroot `spotv4micro` child implementation (§35) is retained **unchanged and UNDEPLOYED**, with `SPOT_V4_S8_TRUSTED_CODE_ROOT` still **UNSET**. This checkpoint narrows the next operator handoff, rather than adding an evaluator.

**Actual runtime DAC fact (nonroot, read-only):** `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1` is owned by UID 994 (`sentinelx`), group 982, mode `0775`, and has an explicit `user:sentinelx:rwx` ACL plus default ACL. The existing `state.json` and `latest.json` are owned `root:root`, mode `0664`, *also* with explicit `user:sentinelx:rwx` ACL (effective writable). `namei -l` showed parent traversal accessible. The account and group `spotv4micro` are **absent** (`getent` both returned nonzero); `/opt/bottrade-spot/releases` is absent. Creating a new UID alone would neither grant it the correct bounded state access nor remove existing UID994 data-write authority. Changing ACL now while legacy runtime uses this subtree risks disrupting the running observer and ops access: **not performed**.

**Dependency import under sanitized environment:** Executed only imports, no network call or producer execution, using the *existing root-owned runtime Python* `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python` and `env -i` whitelist matching the candidate child; source resolved into exact prior Git checkout, not legacy Python modules. Imports PASS: pandas **2.3.3**, numpy **2.5.2**, requests **2.34.2**, `BinancePublicClient` and `build_live_snapshot` resolved within the exact Git tree; eight whitelist env keys and no Binance/Telegram keys inherited. This is **not** root-owned full release/transitive import trust, proof of effective systemd environment, or account-level file access.

**Concrete data-only path proof, nonroot QA:** Ran the **existing** Micro script's actual `main()` file writer 4 times with the `STATE_ROOT` object redirected **in memory to a dedicated QA-only directory** and synthetic `build_snapshot` outputs (NO network/Binance live call). The original `atomic_json` writer generated state/latest files for four increasing minute observations, reaching `AAAUSDT: EARLY_ARMED` at the fourth sample. The existing in-tree `build_fast_strength_ingress` model then consumed that actual latest JSON with a synthetic current Sonar row: `counts.active=1`, stable `FSI-* ` episode and reason codes `MICRO_EARLY_ARMED`, `MICRO_PERSISTENCE_UP_5M`, `SONAR_CURRENT_STRENGTH_ACTIVE`. This specifically proves writer→on-disk model payload→FAST entry-interface compatibility without mutating a live runtime file. It does **not** prove a real `spotv4micro` execution, root-owned trusted release, natural market cadence, sustained continuity, or downstream PAPER event.

**Natural legacy read-only snapshot at 2026-10-10T12:31:42Z:** Existing two service timers active; Micro 259 rows (~40s age), FAST ingress 6 rows/6 active (~35s age); Sonar Decision 6 rows, **0 actionable** (`CHASE=1`, `WAIT_RECLAIM=2`, `WAIT_RETEST=3`). This is a legacy snapshot, not a candidate acceptance. Binance Spot official general REST `NONE` = public market-data access; `TRADE` = placing/canceling orders; no order endpoint invoked: https://developers.binance.com/en/docs/products/spot/rest-api.

**Exact operator handoff, two separate gates:**

1. **Optional, operator-approved safe preparation only:** Provision the missing dedicated Unix group/user with no login/home. These are the only root mutations suitable to perform *ahead of cutover*, and are **NOT** executed by the assistant. They do not change Micro output permissions or scheduling; safe to defer until approved:

```bash
getent group spotv4micro || sudo groupadd --system spotv4micro
getent passwd spotv4micro || sudo useradd --system --gid spotv4micro --home-dir /nonexistent --no-create-home --shell /usr/sbin/nologin spotv4micro
id spotv4micro
```

2. **Do NOT run these as a preconditionless quick fix:** A separate operator-reviewed exact merged root-owned release and interpreter/import trust must exist before changing actual Micro state ownership/ACL. The handoff must remove `sentinelx`-writable ACLs on BOTH directory AND existing `state.json`/`latest.json`, avoid recursive `chmod -R`/`chown -R`, preserve root legacy writes and rollback, and make the directory writable to `spotv4micro` but not UID994. Snapshot/restore current individual ACLs under root-only access, then check effective `getfacl` and use a genuine separate-UID process to prove writable existing Micro state and read-only/no-execute on READY/PAPER/Telegram/BE/private credentials. Changes to the live ACL or unit, code release install, the S8 flag, root process, and PAPER cutover require a **separate explicit operator approval** and fail-closed plan. This section **does not grant that approval**. No new parallel producer/service is needed.

**What to do NEXT once the account is safely provisioned:** Operator-reviewed immutable exact-SHA release and a tightly scoped Micro output handoff (root-only procedure, not executed here); then nonroot actual Micro→FAST minute continuity and root-only effective PAPER/LIVE control + rollback must PASS before Session 4 can be considered. If any gate remains unproven, stop with `NO_GO`. Source and strategy/READY/PAPER/Telegram/BE/LIVE remain unchanged this session.

**VPS evidence directory:** `/mnt/spot/ext/tmp/spot-s8-nonroot-readiness-20261010` contains `isolated_imports.txt`, `existing_micro_writer_to_fast_sandbox.py`, `existing_micro_to_fast_qa.log`, `existing_micro_to_fast_qa_result.json` and session receipt.

```text
SESSION=PR988_MICRO_EXISTING_STATE_ACL_HANDOFF_PREP_20261010
EXACT_PRIOR_PR_HEAD=92bb643b2ed5cef357e867278595cc3174ce448c
PRODUCTION_SOURCE_CHANGED=NO
QA_SANITIZED_IMPORTS=PASS
QA_EXISTING_MICRO_ATOMIC_WRITER_CYCLES=4
QA_MICRO_STATE=EARLY_ARMED
QA_FAST_STRENGTH_ACTIVE=1
QA_LIVE_MARKET_SOURCE=FAKE_NOT_BINANCE
ACTUAL_NONROOT_DEDICATED_UID_PROVEN=NO
SPOTV4MICRO_USER_GROUP=ABSENT
MICRO_STATE_DIR_OWNER_UID=994
MICRO_STATE_DIR_AND_JSON_SENTINELX_ACL_WRITABLE=YES
ROOT_RELEASE_EXISTS=NO
ROOT_ACL_MUTATION=NO
ROOT_ACCOUNT_CREATED=NO
S8_FLAG_ENABLED=NO
PRODUCTION_READY_PAPER_TELEGRAM_BE_LIVE_CHANGE=NO
DEPLOY_SHA=NONE
GO_NO_GO=NO_GO_PENDING_OPERATOR_EXACT_STATE_HANDOFF
```


## 37. 2026-10-10 — Operator account created: UID980/GID974 confirmed, separate state ACL still unapproved (NO DEPLOY)

**Operator action:** The user ran the §36 dormant-account bootstrap and reported `uid=980(spotv4micro) gid=974(spotv4micro) groups=974(spotv4micro)`. SentinelX nonroot independently verified `getent passwd`, `getent group` and `pwd.getpwnam("spotv4micro")`: UID 980, GID 974, home `/nonexistent`, shell `/usr/sbin/nologin`. Account creation is **PASS**, but NOT a candidate release or service GO.

**Observed filesystem blockers, no mutations:** Active Micro state dir `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1` is owned UID994:GID982 mode `0775`, with explicit `sentinelx:rwx` and default ACL. Root-owned `state.json` and `latest.json` are mode `0664` with explicit UID994-writable ACL. No UID980 write was granted. The root-owned immutable release `/opt/bottrade-spot/releases/<MERGED_SHA>/app` is still absent. The legacy app root does not contain the Micro observer in-tree script/model; QA Git worktree under `/mnt/spot` cannot be traversed by UID980 and is not a trusted release. Attempting the S8 candidate Micro subprocess now still cannot produce a durable packet; do not turn the flag on or bypass the guard.

**Safe user-operated test from the existing root shell, read-only only:**

```bash
id spotv4micro
STATE=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1
sudo -u spotv4micro -- /usr/bin/test -r "$STATE/state.json" && echo MICRO_STATE_READ=YES || echo MICRO_STATE_READ=NO
sudo -u spotv4micro -- /usr/bin/test -w "$STATE" && echo MICRO_STATE_WRITE=YES || echo MICRO_STATE_WRITE=NO
sudo -u spotv4micro -- /usr/bin/env -i PATH=/usr/bin:/bin HOME=/nonexistent LANG=C.UTF-8 USER=spotv4micro LOGNAME=spotv4micro PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 /home/coin_screener_v4_0_0_rc1_1/.venv/bin/python -c 'import os,pandas,numpy,requests; print("UID",os.geteuid(),"PANDAS",pandas.__version__,"NUMPY",numpy.__version__,"REQUESTS",requests.__version__)'
```

Expected BEFORE the handoff: `UID=980`, `MICRO_STATE_READ=YES`, `MICRO_STATE_WRITE=NO`, import PASS; this is not a license to change ACL early. These commands do not read secrets, execute mutable Python project source, access Binance, or alter active state.

**Single next operator-governed action:** Exact PR review/merge and an independently root-owned immutable source and dependency chain, then a separately approved, rollback-backed existing Micro state permission transition removing UID994 write from both directory and JSON while granting only the dedicated UID980 the minimum write authority. Do not recursively chmod/chown, install a parallel producer, modify the active legacy files early, or proceed to Session 4 until real separate-UID minute Micro→FAST continuity and effective PAPER-only/LIVE hard-block have passed. This session changed **documentation only**, not source, unit, timer, ACL, Python packages, READY/PAPER/Telegram, BE, or LIVE.

```text
SESSION=PR988_MICRO_UID980_OPERATOR_ACCOUNT_VERIFIED
ACCOUNT=spotv4micro
UID=980
GID=974
SHELL=/usr/sbin/nologin
ACCOUNT_VERIFIED_ON_VPS=YES
MICRO_DIR_UID=994
MICRO_DIR_UID994_WRITE_ACL=PRESENT
MICRO_JSON_UID994_WRITE_ACL=PRESENT
MICRO_UID980_WRITE_NOT_GRANTED=YES
IMMUTABLE_RELEASE=ABSENT
ACTUAL_UID980_MICRO_EXECUTION=NOT_PERFORMED
SOURCE_MUTATION=NO
ROOT_OPERATION_BY_ASSISTANT=NO
PRODUCTION_ACL_SERVICE_MUTATIONS=NO
S8_FLAG_ENABLED=NO
PAPER_READY_TELEGRAM_BE_LIVE_MUTATION=NO
DEPLOY_SHA=NONE
FINAL_STATUS=UID980_CREATED_CONFIRMED_CUTOVER_NO_GO
```


## 38. 2026-10-10 — Exact Git source bundle parity and extracted import proof (source-only candidate package; NO MERGE/DEPLOY)

**Session timebox:** One bounded preparatory session under PR #988's frozen **15-file scope**, not an extra feature or renewed S8-1/2/3 forensic audit. User had previously confirmed UID980 reads Micro state, cannot write it, and imports pandas 2.3.3 / numpy 2.5.2 / requests 2.34.2 as nonroot; those tests were *not* repeated. The pre-session GitHub Draft head is `4c847e6008c7f4a51b266aaff76ebc8843ee7a30`, base main `1b589bf4b06f613958e9875bc47627138b9cc4e6`, and account `spotv4micro` UID980/GID974 exists. The root-controlled `/opt/bottrade-spot/releases` directory remains **absent**.

**What was actually constructed, QA only:** Nonroot SentinelX used `git archive --format=tar --prefix=app/ HEAD` on the exact Git SHA above, with a deterministic extracted source layout at:
`/mnt/spot/ext/tmp/spot-s8-release-review-20261010/untrusted-qa-extract/app`.
The tar archive is:
`/mnt/spot/ext/tmp/spot-s8-release-review-20261010/source-4c847e6008c7f4a51b266aaff76ebc8843ee7a30.tar`
and its SHA-256 is `078056dc0359491ea30b2b728327b31017d84e7eb6e2d16396c79c749d7103db`, size **35,010,560 bytes**. A Python stdlib tar reader compared every regular member against `git ls-tree -r -z HEAD` using exact Git blob IDs (including blob-length framing): **2,584 / 2,584 tracked blobs MATCH**, zero unexpected/missing files, zero symlink entries. Git tree SHA `5858a2b29e4d5acc738755279359768c5a06d6f9`. Source files were extracted under a *nonroot-writable QA directory* only. Neither the archive nor its extraction is an attested immutable release; **never feed it to a root service as code**.

**Causal import smoke from the extracted bundle (no network/no production writes):** Launched the existing root-owned production Python virtualenv with `env -i` and candidate-only `PYTHONPATH` pointing to QA `.../untrusted-qa-extract/app`. Imported `BinancePublicClient` and seven existing Micro/FAST/Generation Request/Phase4/Canonical READY/admission callables; all eight `inspect.getfile` paths resolved underneath the extracted exact-SHA app, not the mutable legacy runtime. Runtime packages: **pandas 2.3.3**, **numpy 2.5.2**, **requests 2.34.2**. No API, Binance or Telegram request was executed. The first QA-only import harness mistakenly requested nonexistent `build_registry` from Phase 4 and was corrected to the actual `build_generation_registry`; no production source bug or change arose from this QA typo.

**Authoritative status:** `SOURCE_ARCHIVE_REPRODUCIBLE=PASS` and `EXTRACTED_IMPORT_SMOKE=PASS`. However, `RELEASE_TRUST=NOT_ATTESTED`, root-owned interpreter/transitive dependency ACL not independently attested under an exact release, effective systemd PAPER_ENFORCE/LIVE block and rollback not attested, and protected Micro state ACL handoff to UID980 not approved or executed. The archive is from a **DRAFT, UNMERGED** SHA; do not promote it into `/opt` or point either root systemd unit to it. Binance Spot documentation confirms public data security class `NONE` versus order placement `TRADE`; source: https://developers.binance.com/en/docs/products/spot/rest-api#request-security. This is informational scope only; no order endpoint involved.

**Next single operator decision (not silently approved):** Complete a *review of PR #988 and explicit merge/release authorization*, then have a root operator independently fetch the **merged** commit from the authenticated Git remote into a root-controlled staging directory, validate full blob manifest + symlink/ACL policy and dependencies against that merged SHA, and only then stage `/opt/bottrade-spot/releases/<APPROVED_MERGED_SHA>/app` under root-owned 0755/0644 with an approved manifest. Run the dedicated Micro child as UID980 only after its existing state directory ownership/ACL handoff has a recorded rollback and no UID994 write path; confirm natural FAST minute continuity and real effective PAPER-only protections before any accepted cutover. **None of these root/install/ACL/merge/cutover steps was executed in this session.**

**QA artifacts:** `/mnt/spot/ext/tmp/spot-s8-release-review-20261010/{archive_exact_git_blob_manifest.json,extracted_candidate_import_smoke.txt,source-4c847e6008c7f4a51b266aaff76ebc8843ee7a30.tar,source-4c847e6008c7f4a51b266aaff76ebc8843ee7a30.tar.sha256}` and the session receipt in the same folder.

```text
SESSION=PR988_EXACT_SHA_IMMUTABLE_RELEASE_QA_PREP_20261010
SOURCE_DRAFT_SHA=4c847e6008c7f4a51b266aaff76ebc8843ee7a30
GIT_TRACKED_BLOB_PARITY=2584_OF_2584_PASS
GIT_SYMLINK_ENTRIES=0
ARCHIVE_SHA256=078056dc0359491ea30b2b728327b31017d84e7eb6e2d16396c79c749d7103db
EXTRACTED_IN_TREE_IMPORTS=8_OF_8_PASS
BINANCE_OR_OTHER_NETWORK_REQUESTS=NONE
SOURCE_CODE_CHANGED=NO
ROOT_OWNED_IMMUTABLE_RELEASE=NOT_INSTALLED
PR_MERGED=NO
SPOTV4MICRO_PRINCIPAL=UID980_GID974_PRESENT
MICRO_STATE_UID980_WRITE=NOT_GRANTED
ROOT_ENV_AND_ROLLBACK_ATTESTED=NO
TRUSTED_S8_FLAG_ENABLED=NO
PAPER_READY_TELEGRAM_BE_LIVE_CHANGE=NO
DEPLOY_SHA=NONE
FINAL_STATUS=QA_RELEASE_ARCHIVE_AND_IMPORT_PROOF_PASS_DEPLOY_NO_GO
```


## 39. 2026-10-10 — PR #988 final-roadmap alignment and current main merge rehearsal (QA only, NO SOURCE MUTATION, NO DEPLOY)

**Decision authority:** Canonical `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md` supersedes older speculative plans. This work remains inside **existing** group #2 Unified Discovery & Early Detection / FAST Strength + Sonar, #6 Causal Setup & Generation, #9 Canonical READY, and #10 Signal Dev PAPER. End-to-end acceptance stays the single documented #942/#988 conversion: actionable current Sonar decision → exact request → Phase 4 consumed → new generation → entry/qualification/target → immutable READY → fresh episode admission → PAPER. BE owns exchange execution separately. **No new component, new scheduler, new model, new API, additional lane, rule loosening or separate PAPER owner was created.**

**Fresh Git reconciliation, not production acceptance:** This session started with PR #988 Draft SHA `e6a17425abd43ec52eae91796caaba13300e3166` (15 files; no recorded PR review; GitHub combined status check list empty). The then-current `main` was `6ddcbed40edcdc3bb77249f5d097839a904dd3f9`, 7 commits ahead of the PR's common ancestor `1b589bf4b06f613958e9875bc47627138b9cc4e6`. Its twelve changed files involved the current Macro/UI system, **no overlapping path** with the 15-file S8 PR diff. A separate **nonproduction worktree** was created from the exact new `main`, then a `git merge --no-commit --no-ff` of the exact PR head succeeded with **zero unresolved paths**. No merge commit/push, branch update, runtime modification or service activation occurred.

**Roadmap-specific composite regression:** Ran the combined `main + PR` working tree with isolated QA virtualenv and inherited S8 flag unset: existing S8 hotpath/exact-source/root-env path regressions, Micro observer, FAST Strength ingress, Sonar Generation Request, Phase 4 requalification, full S6 Sonar→Canonical Generation→READY replay, FAST admission, plus two new Macro/UI regression modules. **172/172 PASS**, zero failures, `PYTHONNOUSERSITE=1` and no pytest cache writes to production. This validates candidate code coexistence with current Git main **only**; it does **not** establish a real actionable market event, a production PAPER event, natural FAST minute continuity as UID980, or a root-owned release.

**Single unresolved owner decision:** The user has authorized bounded **QA and code repair** but has not explicitly approved merging this Draft PR or changing root-owned production code, service environments, the Micro state ACL, or PAPER/LIVE. Stop extending engineering scope in the absence of a specific failing acceptance. The accountable next stage is **human review of the actual 15-file PR diff and explicit exact-SHA merge/release decision**, then root-operator staged trusted release, rollback, protected UID980 Micro state handoff and independent PAPER-only environment proof. If the review exposes an existing producer/consumer defect, fix it in those existing modules with causal regression; do not restart S8-1/S8-2/S8-3 audits or add more subsystems. **NO-GO / PR DRAFT / DEPLOY NONE** until these gates pass.

**Evidence:** `/mnt/spot/ext/tmp/spot-s8-roadmap-alignment-20261010/`, especially `main_new_files.txt`, `pr_files.txt`, `merge_current_main.log` and `current-main-pr988-focused-regression.log`. Binance official security contract remains public `NONE` vs exchange order `TRADE`: https://developers.binance.com/en/docs/products/spot/rest-api#request-security; no exchange order operation was invoked.

```text
SESSION=PR988_ROADMAP_COMPATIBILITY_CURRENT_MAIN_20261010
FROZEN_ARCHITECTURE=ALIGNED
MAIN_LATEST_AT_CHECK=6ddcbed40edcdc3bb77249f5d097839a904dd3f9
PR_PRE_SESSION_SHA=e6a17425abd43ec52eae91796caaba13300e3166
COMMON_ANCESTOR=1b589bf4b06f613958e9875bc47627138b9cc4e6
MAIN_COMMITS_AHEAD_OF_BASE=7
MAIN_PR_DIFF_PATH_OVERLAP=0
QA_DRY_MERGE_CONFLICTS=0
FOCUSED_MAIN_PLUS_PR_REGRESSION=172_PASS_0_FAIL
PR_REVIEW_SUBMISSIONS=0
GITHUB_COMBINED_HEAD_STATUS_CONTEXTS=0
NEW_COMPONENTS_OR_SCHEDULERS=0
SOURCE_FIX_REQUIRED_FROM_MERGE_QA=NO
PRODUCTION_PAPER_EVENT=NO
LIVE_BE_CHANGE=NO
MERGE=NO
DEPLOY_SHA=NONE
FINAL_STATUS=ROADMAP_ALIGNED_QA_MERGE_AND_REGRESSION_PASS_DEPLOY_NO_GO
```


## 40. 2026-10-11 — PR #988 minimal Phase-3 trusted-release path fix (causal blocker; source-only NO DEPLOY)

**Roadmap authority and scope:** Verified `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md` and PR #988's original #942 completion contract. This narrowly repairs **existing** Unified BS Phase 3 `_run_unified_invalidation_sidecar` execution path; no additional logical component, scheduler, producer, strategy, indicator, READY owner or PAPER owner was introduced. Preserves Sonar→Generation exact identity, anti-chase, WAIT and #865/#916 rules. BS owns plan; BE execution remains separate.

**Source defect reproduced before fix:** `scripts/spot_v4_strategy_matrix_shadow_v1.py::_run_unified_invalidation_sidecar(app_root, upstream_status)` constructed the child script unconditionally from `{app_root}/app/scripts/spot_v4_unified_invalidation_research_v1.py`. This is **not** the S8 exact-release root when `SPOT_V4_S8_TRUSTED_CODE_ROOT` is opted in. In a controlled AST-extracted real-function test with *both* candidate and old-script fixture paths present, the runner dispatched to the mutable **legacy executable**, not the trusted candidate. If the legacy script is missing, it instead returns `SKIP_SOURCE_MISSING`. The actual existing main orchestration (lines ~1493–1502) feeds Phase-3 status into Phase-4 Generation via `upstream_status=str(invalidation_sidecar.get("status") or "")`. Thus the path bug directly blocks/misroutes the **canonical generation** chain, not only research telemetry. This was not caught by earlier broad tests because the script path was built across multiline `app_root / "app"` tokens, outside the simple static assertion.

**One-line-path source repair:** Replaced the fixed `app_root / "app" / "scripts"` fragment in **only that existing Phase-3 helper** with `_s8_unified_code_app(app_root) / "scripts"`, the same existing helper already used by the Phase-4 child (§33) and Phase 2. Under S8 candidate opt-in the path resolves to the exact trusted release, state remains in the unchanged mutable `{app_root}/research/spot_v4_unified_invalidation_research_v1`, and no legacy fallback is allowed. With S8 opt-in **unset**, the helper resolves to the exact original `{app_root}/app/scripts` path, preserving deployed legacy semantics. No Phase 3 algorithm, cadence, timeout, public API, READY/PAPER/Telegram, or BE behavior changed.

**Causal regression added to existing S8 tests:** `tests/test_spot_v4_s8_hotpath_opt_in_v1.py::test_unified_bs_phase3_invalidation_uses_release_code_and_legacy_state` compiles the *actual* existing Phase-3 function AST and mocks only the subprocess. The precise unmodified function failed first by selecting the mutable legacy fixture (saved QA failure log); after the fix it passes (a) release-local script when opt-in is enabled, (b) unchanged mutable state root, (c) no fallback when the candidate release file is missing, (d) unchanged legacy location when opt-in is off, and (e) upstream-not-PASS short-circuit. All tests are synthetic, no executable child run, no actual exchange call and no root invocation.

**Acceptance and next gate:** Focused S8 source/paths/root-env, Micro, FAST, Sonar Request, Phase-4, causal S6 bridge, FAST admission regression **165/165 PASS** in the nonroot exact-source QA worktree. Source-only PASS is **NOT** runtime PAPER acceptance. PR remains Draft and frozen 15-file scope; root-owned merged release, UID980 isolated Micro state ACL, root-environment/PAPER/LIVE effective controls, exact deployment receipt and natural actionable→PAPER outcome remain **PENDING**. Only proceed to operator-reviewed merger/release decision once source tests and documentation governance are checked on the exact remote Git SHA. Do not enable opt-in/modify root, ACL, service or LIVE as part of this session.

**Evidence:** `/mnt/spot/ext/tmp/spot-s8-phase3-trusted-release-path-20261010/phase3_verified_pre_fix_failure.log` (expected FAIL selecting the old source), `focused_regression_postfix.log` (165 PASS), plus exact remote SHA tests to be recorded in the receipt.

```text
SESSION=PR988_PHASE3_TRUSTED_CHILD_PATH_SOURCE_FIX
OWNER=EXISTING_UNIFIED_BS_PHASE3_INVALIDATION
EXACT_OLD_CHILD_PATH_UNDER_S8=MUTABLE_LEGACY_PROVEN_BY_FAILING_TEST
REPAIR=REUSE_EXISTING_S8_UNIFIED_CODE_APP_HELPER
STATE_ROOT=UNCHANGED_RUNTIME_RESEARCH
S8_CANDIDATE_MISSING_RELEASE=SKIP_NO_MUTABLE_FALLBACK
NO_OPTIN_LEGACY_MODE=UNCHANGED
PR_SCOPE_FILE_COUNT=15
SOURCE_CHANGE=ONE_EXISTING_PHASE3_EXECUTABLE_RESOLUTION
TEST_CHANGE=EXISTING_S8_HOTPATH_TEST_MODULE
NEW_COMPONENTS_OR_SHADOWS=0
SPOT_V4_S8_TRUSTED_CODE_ROOT=NOT_ENABLED
REAL_PAPER_S8=NOT_ACCEPTED
ROOT_STATE_ACL_SERVICES=NOT_MODIFIED
DEPLOY_SHA=NONE
STATUS=SOURCE_REPAIR_READY_FOR_CODE_REVIEW_NOT_DEPLOY
```


## 41. 2026-10-11 — Existing Unified BS research executable root parity under S8 (three proven path defects; NO DEPLOY)

**Exact task and scope:** This session continues S8 source provenance acceptance, not a strategy revision. The architecture is still `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, and PR #988's 15-file Draft scope remains unchanged. After §40 fixed existing Phase-3 core dependency, a **targeted scan of existing Unified BS subprocess source paths only** identified three residual `app_root / "app" / "scripts"` executable paths. They are **existing** calls, not new components: `_run_lane_parent_thesis_lifecycle_sidecar` (MEDIUM/SWING canonical parent-thesis evidence), `_run_lane_regime_remaining_move_sidecar` (existing regime/room research), and `_run_p4_fast_pullback_holdout_sidecar` (existing P4 holdout/research). **FAST entry, strategy, TP/SL, historical observation, admission and WAIT logic are unchanged.** Phase-7 FAST path continues to bypass MEDIUM/SWING parent-timing evidence as already documented in the source; do not count these ancillary calls as a new FAST failure or READY improvement.

**Reproduced defect and narrow correction:** A parametrized AST compile of the actual three helper functions, mocking their subprocess but using both release-local and legacy fixture scripts, yielded **3 expected FAIL** before the correction: under S8 opt-in, the actual functions chose the UID994-writable legacy executable from `{runtime}/app/scripts` rather than the trusted release source. Their subprocesses run under the existing root-owned Unified BS service; executing legacy code under a trusted-release opt-in violates the source trust boundary. Replaced **only each executable path** with the already deployed-in-PR internal helper `_s8_unified_code_app(app_root) / "scripts" / <existing_filename>`. The helper maps to `{runtime}/app` with opt-in **unset**, so existing production behavior remains unchanged, and to `{approved_release}/app` under opt-in, without mutable executable fallback. All existing state roots, subprocess args, timeouts, gating and research/promotion authority are unmodified.

**Regression:** The three new parameter cases are added inside the **existing** `tests/test_spot_v4_s8_hotpath_opt_in_v1.py` module, not a new test pipeline. For each function verify (1) candidate runs trusted source only, (2) research state remains in mutable runtime as before when applicable, (3) missing candidate file skips without executing legacy, (4) no-opt-in uses exact legacy path, and (5) upstream status non-PASS does not execute child. The focused source S8/Micro/FAST/Sonar Request/Phase4/S6 replay/Admission suite is **168/168 PASS** in a nonroot QA worktree. Combined current-main tests are recorded separately after exact remote Git SHA verification. No real subprocess child, private exchange credential, trusted root-owned source, PAPER, BE, LIVE, ACL, service or scheduler is exercised.

**Gate:** This is *one code-root parity repair* across three existing ancillary subprocess consumers, **not** permission to merge/cut over. There is still **no** approved reviewed/merged exact SHA release under `/opt/bottrade-spot/releases`, no authorized UID980 protected Micro state ownership handoff, no root-only effective service environment proof, and no natural Sonar actionable→Generation→READY→PAPER receipt. Keep PR Draft, no source execution as root from QA worktree. Human code review and explicit release approval remain the next decision.

**Evidence directory:** `/mnt/spot/ext/tmp/spot-s8-followup-release-child-path-20261011`; specifically `research_child_prefix_pre_fix.log` (three expected FAIL selecting mutable executables), `pr_source_tests.log` (168/168 PASS), plus exact-SHA CI-equivalent local tests/receipt in the same QA root.

```text
SESSION=PR988_S8_THREE_EXISTING_RESEARCH_CHILD_CODE_ROOT_REPAIR
SOURCE_OWNER=EXISTING_UNIFIED_BS_ORCHESTRATION
PATH_PROBLEMS_REPRODUCED=3
SOURCE_FIX=REUSE_EXISTING_S8_UNIFIED_CODE_APP_HELPER_FOR_THREE_EXECUTABLES
TRADING_STRATEGY_RULE_CHANGE=NO
FAST_GENERATION_READY_GATES_CHANGE=NO
MEDIUM_SWING_RESEARCH_LOGIC_CHANGE=NO
ROOT_RESEARCH_STATE_ROOT_CHANGE=NO
OPTIN_EXECUTABLE=RELEASE_LOCAL_OR_SKIP
UNOPTED_EXECUTABLE=LEGACY_UNCHANGED
NEW_ENGINE_SCHEDULER_OR_SHADOW=0
EXPECTED_NEGATIVE_QA=3_FAILURES_BEFORE_FIX
POSITIVE_QA_SOURCE=168_PASS
PR_SCOPE=15_FILES
S8_FLAG=NOT_ENABLED
PRODUCTION_MUTATION=NO
PAPER_READY_TELEGRAM_BE_LIVE_CHANGE=NO
ROOT_RELEASE=NOT_INSTALLED
CUTOVER=NO_GO
```


## 42. 2026-10-11 — FINAL MERGE REVIEW P6/S8 PR #988 + CHIP as-of-T0 (READ ONLY; NO MERGE/DEPLOY)

**Authority/target:** Final architecture freeze 2026-10-09 prevails. Only existing groups Discovery/FAST/Sonar → Generation → Canonical READY → Signal Dev PAPER; BE separate. This is the user-requested **final merge review** not a new engineering phase, source audit, strategy change or deployment. MBL 10 Oct 12:21 WIB and STRK 10 Oct 21:28 WIB remain P7-deferred WAIT/continuation comparisons; no post-hoc change to their WAIT.

**GitHub exact review candidate before documentation checkpoint:** `0bd7e0da34cc6ca04230fc01a54933cebb236ce7`, PR #988 OPEN/DRAFT, **15 changed files** matching frozen inventory. They consist of CHANGELOG and RELEASE_MANIFEST, 2 existing S8 plans, 3 existing runtime script modifications (Fresh Rotation, Unified BS, Signal Dev PAPER), 4 S8 source-trust/preflight scripts, and 4 S8 test modules. Seven edited script modules pass Python AST parse; no BE or LIVE order source modified. Previously executed **exact-SHA 168/168 PASS**, QA-only no-commit merge against `main 6ddcbed40edcdc3bb77249f5d097839a904dd3f9` **0 conflicts**, and combined **176/176 PASS**. These are source/QA claims, not runtime acceptance. No rerun of settled audit was needed.

**Merge policy:** GitHub reports `mergeable=true` / `mergeable_state=clean`; repository compare PR versus main: **228 commits ahead, 7 behind**, **15 changed paths**; avoid confusing history counts with diff size. **0 review submissions**, **0 check runs**, **0 commit status contexts**. Main branch metadata `protected=false` and required contexts empty; detailed branch protection returned 403 (integration permission), and ruleset query returned 403 (feature/permission); full governance therefore **NOT independently verified**. GitHub metadata does not replace explicit owner code review/approval.

**Source trust and release blocker:** No root-owned exact **merged** SHA release under `/opt/bottrade-spot/releases`. Dedicated `spotv4micro` UID980/GID974 exists; reads Micro state and imports Python packages but cannot write production state. Legacy Micro state directory and existing JSON have UID994 named write ACL. Release code/interpreter/import chain, effective PAPER-only/LIVE block for actual services, narrow state ACL transition with rollback, natural Micro→FAST minute continuity and actionable Sonar→Generation→READY→PAPER receipt remain **NOT VERIFIED / NO-GO**. Never root-execute the UID994-writable QA worktree; do not turn on S8 or merge automatically.

**CHIP independent legacy journal evidence, at 2026-10-11 00:31–00:35 WIB (= 2026-10-10 17:31–17:35 UTC):** FAST CHIP episode `FSI-47e4e2dc5cafea639444` / seq295 opened 00:17:07 WIB and has no close event **as of** T0. Sonar transition events:
- 00:31:15 WIB WAIT_RECLAIM → BREAKOUT_CONFIRMATION, decision `SD-c5acda4fc356e13369d9`.
- **00:33:13 WIB BREAKOUT_CONFIRMATION → DIRECT_ENTRY**, decision `SD-79093cbb8344644212d3`.
- 00:35:15 WIB DIRECT_ENTRY → WAIT_RETEST, decision `SD-b935d1275f6fa0935fa7`.

Existing legacy Generation and Canonical Plan event journals contain **zero CHIP events** between 00:31:00–00:35:59 WIB. CHIP generation lifecycle before T0 at 00:20:49 WIB records opportunity `UO-0d254cfddbe2cddf08de`, `generation_id=null`, `WAIT_RETEST_CANDIDATE`; Canonical Plan at 00:20:59 WIB: `WAIT_TARGET_EXIT_PLAN`, `plan_hash=null`. These earlier records are **NOT proven joined** to the 00:33 Sonar decision. Sonar transition does not include an FSI episode foreign key: precise Sonar↔FAST join **UNKNOWN**. `event_at` (distinct from `observed_at`), historical candle-close times, room/flow/entry risk/qualification at T0, exact Request ID and created/consumed state, T0 Opportunity/Generation IDs, T0 plan hash, READY and PAPER admission all **UNKNOWN/NOT PROVEN**. Bridge Request output directory is absent in legacy runtime; this does not prove failure of unmerged candidate S8. No future high, +19.54% after T0 or lookahead data used. Exact-input causal replay remains **NOT EXECUTED**.

**Evidence file:** `/mnt/spot/ext/tmp/spot-s8-final-merge-review-20261011/chip_0031_0035_asof_evidence_index.json`, SHA256 `0a0f58a04ae5f14656917f68992921088a0cc5bdd2cd70b9cd2d12b62809a890`. Official Binance Spot REST security documentation distinguishes public `NONE` from order `TRADE`: https://developers.binance.com/en/docs/products/spot/rest-api. No order API call.

**Decision:** `TECHNICALLY_COMPATIBLE_FOR_OWNER_MERGE_REVIEW` / `MERGE_NOT_APPROVED` / `DEPLOY_NO_GO`. Next owner action: review frozen 15-file diff and confirm applicable branch rules via GitHub UI, then explicitly approve or reject an **exact Git SHA** merge; do not merge via automation. Following approval only, prepare independently attested immutable merged-SHA root release and rollback, narrow UID980 state ownership/ACL handoff, effective PAPER-only protection, and separate CHIP exact-input + natural causal acceptance. Any missing gate => NO-GO.

```text
SESSION=PR988_FINAL_MERGE_REVIEW_CHIP_ASOF_20261011
PR_SOURCE_SHA_AT_REVIEW=0bd7e0da34cc6ca04230fc01a54933cebb236ce7
MAIN_SHA=6ddcbed40edcdc3bb77249f5d097839a904dd3f9
PR_DIFF_FILES=15
GITHUB_AHEAD=228
GITHUB_BEHIND=7
PR_MERGEABLE_CLEAN=YES
PR_REVIEW_COUNT=0
COMMIT_STATUS_CONTEXTS=0
CHECK_RUNS=0
BRANCH_PROTECTION_DETAIL=403_UNVERIFIED
RULESET_DETAIL=403_UNVERIFIED
EXACT_SOURCE_QA_PREVIOUS=168_PASS
MAIN_PLUS_PR_QA_PREVIOUS=176_PASS
CHIP_DIRECT_ENTRY_DECISION_ID=SD-79093cbb8344644212d3
CHIP_FAST_EPISODE_ASOF=FSI-47e4e2dc5cafea639444
CHIP_EXACT_CAUSAL_JOIN=UNKNOWN
CHIP_NEW_GENERATION_AND_READY_EVENTS_T0=0
CHIP_REPLAY=NOT_EXECUTED
MBL_STRK=P7_DEFERRED
SOURCE_CODE_CHANGED=NO
MERGE=NO
DEPLOY=NO
ROOT_ACL_PAPER_BE_LIVE_CHANGE=NO
VERDICT=REVIEW_REQUIRED_DEPLOY_NO_GO
```


## 43. 2026-10-11 — Postmerge exact-source release preparation; root operator packet + frozen S7 gate (NO DEPLOY)

**Authority:** Follow approved P6/S8 roadmap and merged PR #988; do not repeat source review, alter strategy/WAIT/CHASE, add scheduler, or touch BE/LIVE. GitHub main `bc7bef47f64a710dc2cb8c73bcea1e856446fc14` is a docs-only child of merged exact feature `be283fa96341a3cee5fc2bfcd6877699e547f0b3` (merge parents `6ddcbed40edcdc3bb77249f5d097839a904dd3f9` and `9368c84ef2bc870a0311a1884734cd24feab4760`). **Release source identity is be283fa**, not the later documentation HEAD.

**G0 PASS — reproducible source:** Nonroot, read-only `git archive` of the merged feature SHA yields **2,591/2,591 exact Git blob IDs**, zero missing/unexpected entries and **0 symlinks**; tree `be8979f24a2b2aaaa066134cd6e9f85b9a1add58`; tar **35,082,240 bytes**, SHA-256 `c60263c0860dc6b9a0de64c13190886afed41b8a127c3d820c25403a66be68e8`. Seven existing Micro/FAST/Sonar Request/Generation/READY/admission and Binance public client callable source origins matched the extracted exact merged Git tree in sanitized **QA-only** imports. This extraction remains UID994-writable and is not a trusted root release.

**Actual operational blocker:** The root path `/opt/bottrade-spot/releases` is **absent**; both existing timers still run and both service entrypoints currently select legacy `/home/coin_screener_v4_0_0_rc1_1/app`. SentinelX `sudo=true` returned `sudo: I'm sorry sentinelx. I'm afraid I can't do that`. A root-controlled release therefore **was not installed**; never describe this session as a deploy. Dedicated `spotv4micro` UID980/GID974 exists but active Micro output has not been transitioned.

**One root operator packet, installation and guarded source-only rollback:** An independent root-fetch, source-only shell packet was assembled at `/mnt/spot/ext/tmp/spot-s8-postmerge-trusted-release-20261011/root_operator_source_install_paste_only.sh`, SHA-256 `4bbb0f6aa445edfd894d07efe5a92878dde174baadd909b3d1b619e9802e95b1`, `bash -n` PASS. **Never sudo-execute this UID994-writable path directly.** From a trusted root terminal, copy it into an ephemeral root-only directory, verify the exact SHA-256 on the *private copy*, and only then execute it. Packet independently clones `git@github.com:Shingiwoo/bottrade-spot.git` using strict SSH host-key checking, proves merged SHA, parents and postmerge ancestor, tree and 2,591 regular blobs, checks archive hash, creates only root-owned temporary `/opt/bottrade-spot/releases/.stage-*`, applies 0755/0644-ish non-writable DAC, generates per-file SHA256 and atomically renames into `/opt/bottrade-spot/releases/be283fa...`. Existing exact release is reverified and never overwritten (idempotent). It does **not** install Python deps, adjust ACL, change systemd, invoke source or enable S8. `S8_SOURCE_ACTION=rollback` reuses the packet but refuses removal when systemd references or a running process CWD points to the release, then quarantines only the inert exact source release. The root packet was **prepared but NOT executed**. Rollback of runtime/ledger remains separately required before an eventual cutover; packet quarantine is not a full runtime rollback.

**G2 interpreter/import trust still BLOCKED:** System `/usr/bin/python3.14` is root-owned, but it cannot import **pandas** or **numpy**. Existing legacy venv imports pandas 2.3.3 / NumPy 2.5.2 / requests 2.34.2, yet resides under mutable legacy runtime and is forbidden as an S8 candidate interpreter. A separately root-owned `<MERGED_SHA>/venv` with audited wheel RECORD hashes, native library/.pth/site hooks and transitive import origins remains unprovisioned. No runtime trust claim.

**Frozen S7 — causal outcomes preserved but strict fixture parity FAIL:** On exact merged `be283fa` source, targeted S7 Entry Quality, S7 Ready Starvation replay, Parent Thesis and Lane Timing controls yielded **40 PASS, 1 FAIL**. The failing `test_s7_ready_starvation_replay_regenerates_exactly` differs *only* in `source_manifest`: SHA256 values for `canonical_bs_plan_ready_v1.py`, `final_qualification_research_v1.py`, `final_target_exit_plan_research_v1.py`, and the frozen PR916 S6 evidence SHA. Model, all 11 `required_outcomes`, no-future-data guard and WAIT/healthy controls still PASS. The three model blobs, replay source, and fixture files are **identical** between premerge main `6ddcbed` and merged feature `be283fa`; thus the manifest drift **predates S8** and was not introduced by PR #988. Do **not** auto-regenerate/overwrite frozen fixtures. Correct disposition is `FROZEN_S7_GATE=NO_GO_UNRECONCILED_MANIFEST_DRIFT` until historical manifest/version authority is proven and formally reconciled. Trading strategy/READY controls must not be relaxed.

**Next mandatory gates:** First the operator executes the verified root **source-only** packet, then independently attest root-owned interpreter/deps and effective PAPER-only/LIVE-block and rollback; separately reconcile the frozen S7 manifest mismatch; then safe UID980 Micro state ACL handoff + rollback and natural minute Micro→FAST continuity; only after ALL these PASS perform controlled S8 PAPER opt-in and CHIP 00:31–00:35 WIB exact-input causal acceptance. MBL/STRK P7 deferred. Binance Spot REST: public market-data `NONE` versus order `TRADE`; no order calls in this session: https://developers.binance.com/en/docs/products/spot/rest-api.

**VPS evidence:** `/mnt/spot/ext/tmp/spot-s8-postmerge-trusted-release-20261011/postmerge_release_gate_preparation_receipt.json` (SHA-256 `113d4e41c7fb3d3f552d6d3ae5f86a9d06ad2ddce45acee7e481d1d31782d58b`), `merged_source_git_blob_manifest.json`, `exact_merged_import_origin_qa.txt`, `s7_frozen_offline_regression.txt`, root operator packet listed above.

```text
SESSION=SPOT_S8_POSTMERGE_G0_G1_PREP_20261011
MERGED_SOURCE_SHA=be283fa96341a3cee5fc2bfcd6877699e547f0b3
POSTMERGE_DOC_SHA_AT_START=bc7bef47f64a710dc2cb8c73bcea1e856446fc14
SOURCE_BLOB_PARITY=2591_OF_2591_PASS
QA_IMPORT_SOURCE_ORIGIN=7_OF_7_PASS
ROOT_PACKET=PREPARED_SHA256_VERIFIED_SYNTAX_PASS
ROOT_INSTALL_EXECUTED=NO_SENTINELX_SUDO_DENIED
TRUSTED_RUNTIME_PYTHON=NO
FROZEN_S7=40_PASS_1_SOURCE_MANIFEST_FAIL_PREEXISTING
MICRO_UID980_ACL_CUTOVER=NO
NATURAL_MICRO_FAST=NOT_RUN
CHIP_NATURAL_PAPER=NOT_RUN
LIVE_BE_ORDER_MUTATION=NO
DEPLOY_SHA=NONE
FINAL_STATUS=G0_PASS_OPERATOR_ROOT_SOURCE_INSTALL_PENDING_G2_AND_S7_NO_GO
```


## 44. 2026-10-11 — G1 installed root source independently PASS; G2 QA wheel-hash PASS (NO DEPLOY)

**Canonical roadmap:** Postmerge feature SHA be283fa96341a3cee5fc2bfcd6877699e547f0b3, no new subsystem/scheduler, no strategy/WAIT/CHASE/PAPER/BE/LIVE modification. Existing timers/services remain on legacy runtime. Binance official Spot REST documentation was checked again: public market data NONE vs exchange orders TRADE; no exchange/order call: https://developers.binance.com/en/docs/products/spot/rest-api

**G1 actual installed source independently verified:** Operator installed root-owned /opt/bottrade-spot/releases/be283fa96341a3cee5fc2bfcd6877699e547f0b3/app. Verified source provenance exact feature SHA/tree/archive SHA256; 2591/2591 full file SHA256 PASS. Recursive metadata proves UID994 can write ZERO objects, 0 nonroot owners, 0 group/other writable, 0 extra POSIX ACL, 0 symlink/special object. 168/168 focused S8 tests pass against real root-owned release source, using nonroot QA Python. This is G1 source provenance PASS, not a runtime deploy.

**G2 Python trust is still pending privileged installation:** System Python3.14.4 lacks pandas/numpy. Legacy venv deviates from historical requirements.lock.txt for NumPy 2.5.1 vs 2.5.2, charset-normalizer 3.4.9 vs 3.5.0, certifi 2026.6.17 vs 2026.7.22, pytz 2026.2 vs 2026.3.post1, and missing pytest; requirements.txt requests websocket-client which was missing from both historical lock and legacy venv. Do not promote/copy legacy interpreter.

**Fresh isolated dependency QA:** Resolved 18 compatible PyPI binary wheels with SHA256 each: 13 existing lock pins, 4 extra pytest transitive pins (pluggy 1.6.0, iniconfig 2.3.1, packaging 26.3, Pygments 2.21.0), plus separate websocket-client 1.9.2 per requirements.txt. External QA hash-lock file pip_closure/s8_python314_wheels.require_hashes.txt SHA256 b43ece6f9468cc95f0573b1a3900b80c02331e57c3e68992e9338d7a7c4b8847; 18 binary wheels fetched from PyPI in nonroot QA, 32653102 bytes total, new QA Python3.14.4 venv built with --copies and --require-hashes --no-deps, pip check PASS, seven exact-release project import origins PASS, all 168 S8 source regressions PASS. The normal venv lib64-to-lib symlink was removed as a tested trust normalization. QA environment is UID994 writable and NOT trusted root runtime. Source repo requirements files were not silently rewritten.

**Privileged G2 operator packet prepared, not executed:** /mnt/spot/ext/tmp/spot-s8-postmerge-trusted-release-20261011/root_operator_hashed_venv_install_paste_only.sh SHA256 5a501efaca253fdc114829b4c7aec006b5c8a628a507f2a4a5a62204214a1e09. Bash syntax PASS. Operator must copy file to a root-private directory and verify exact SHA256 before executing (NEVER sudo-execute UID994-writable copy). Installer independently fetches the exact pinned wheel hashes from PyPI, creates root-owned <FEATURE_SHA>/venv, checks pip dependencies, module origins, .pth startup, native maps, and applies non-writable DAC. Supports S8_VENV_ACTION=rollback for guarded venv-only quarantine. No source, service, state ACL, S8 flag or order change. Root installation and independent trust attestation still PENDING.

**Separate frozen S7 hard blocker:** Exact-source strict replay remains 40 PASS / 1 preexisting historical source_manifest hash mismatch; 11 causal/WAIT/no-lookahead outcome controls PASS. Same mismatched code blobs and fixture are unchanged from premerge main; no fixture rewrite authorized. G2 alone cannot allow S8 cutover until S7 lineage is reconciled. PAPER-only/LIVE-block effective root environment remains NOT_ATTESTED; Micro UID980 state ACL unchanged; natural Micro-to-FAST and CHIP exact T0 to Generation/READY/PAPER not executed. MBL/STRK remain deferred P7.

**Evidence:** /mnt/spot/ext/tmp/spot-s8-postmerge-trusted-release-20261011/g1_source_verified_g2_hash_wheel_qa_receipt.json SHA256 b242be87c0154a37a2639daac04551e134ff77c99c9bae7ec414bb4a11262974. Operator packet and hash lock as above.

    G1_SOURCE=2591_OF_2591_PASS
    G1_UID994_WRITABLE=0
    G1_REGRESSION=168_PASS
    G2_QA_PIP_CHECK=PASS
    G2_QA_WHEELS=18_WITH_SHA256
    G2_QA_REGRESSION=168_PASS
    G2_ROOT_VENV=NOT_INSTALLED
    EFFECTIVE_PAPER_LIVE_GUARD=NOT_ATTESTED
    FROZEN_S7=40_PASS_1_STRICT_MANIFEST_FAIL
    S8_OPTIN=NO
    PRODUCTION_DEPLOY=NO
