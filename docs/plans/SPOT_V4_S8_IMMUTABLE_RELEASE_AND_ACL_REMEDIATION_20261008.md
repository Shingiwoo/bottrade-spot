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
