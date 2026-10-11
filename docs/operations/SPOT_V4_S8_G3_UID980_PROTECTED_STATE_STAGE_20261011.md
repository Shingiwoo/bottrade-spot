# P6/S8 G3 — UID980 protected Micro state staging (11 October 2026)

**Objective:** establish a **root-controlled protected Micro state target** without changing the currently running legacy Micro→FAST sidecar before cutover. This is a staged handoff within the existing Micro Sonar component, **not a new producer or scheduler**.

## Current verified runtime facts

- Git `main` at start: `8da16117b4f2e185f7844cd96b281389e01a6ed6`.
- Trusted S8 source release and G2 venv: `/opt/bottrade-spot/releases/be283fa96341a3cee5fc2bfcd6877699e547f0b3/{app,venv}`. G1/G2 previously passed.
- Dedicated Micro account: `spotv4micro`, UID **980**, GID **974**, nologin.
- **Active legacy state**: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1/`; directory UID994/GID982, mode 0775 and named/default `user:sentinelx:rwx`. `state.json` and `latest.json` are root-owned 0664 with UID994 write ACL and were recently updated. Source parent `research/` itself remains UID994-writable, allowing directory replacement independently of child-file ACL.
- Both systemd service ExecStarts still reference legacy Python. Legacy `spot_v4_canonical_signal_dev_paper_v1.py` runs the pinned external Micro runner in its existing paper-cycle path (as the root service); S8 candidate introduces an alternate release-local UID980 subprocess **only after S8 opt-in**.
- Therefore **changing only the active child's ACL is NOT safe or sufficient**, and revoking writes while the legacy feed runs risks Micro/FAST interruption.
- Protected parent `/opt/bottrade-spot` is root-owned 0755 and not writable by UID994. `/opt/bottrade-spot/state/` did not exist at inspection.

## Minimum reviewed operation

`scripts/ops/spot_v4_s8_g3_uid980_protected_state_stage_v1.sh`

Stages a separate, **dormant destination** (not parallel execution):
`/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1`.

Modes:
- `G3_ACTION=preflight`: read-only; pin UID980/GID974, root-owned source/venv, both legacy ExecStart paths, original state path/file existence, and root-ancestor ACL and permissions.
- `G3_ACTION=stage`: **operator root only**; create root-controlled `/opt/bottrade-spot/state`, copy precisely two JSON state files **as UID980** to prevent privileged symlink race against UID994-controlled legacy directory, compare both files twice to reject changed/torn pair; root-own the bootstrap bytes; grant minimum named/default UID980 ACL on the new target; reject UID994 write to directory and files using actual `runuser` access checks. Promote by atomic directory rename; preserve legacy state and services **unchanged**.
- `G3_ACTION=rollback`: **operator root only, before cutover**; if frozen staged snapshot hash and provenance match and neither unit references target, quarantine the dormant staging directory rather than deleting contents. If it has been modified or referenced, fail closed; no data deletion.

All modes **do not** restart services, change `/home/.../research` ACL, modify Telegram/paper ledgers, alter READY/PAPER/BE/LIVE authority or enable S8. No source from UID994-writable legacy worktree is executed. The historical snapshot is bootstrap **untrusted state data**, not a trading authority or causal proof.

**Reviewed Git / staged operator packet (exact byte parity required):**
- Git path: `scripts/ops/spot_v4_s8_g3_uid980_protected_state_stage_v1.sh`
- VPS staged path: `/mnt/spot/ext/tmp/spot-s8-postmerge-trusted-release-20261011/spot_v4_s8_g3_uid980_protected_state_stage_v1.sh`
- **SHA256:** `1a48e409ed89cef2a97aa8b425bbf102104449eef584725a797254a1988421a6`.

The staged file is writable by the tools account; operator MUST copy it to a private root temporary directory, verify its SHA256 **after copying**, and execute the private copy. Do not directly execute the writable staging copy as root.

## Validation / acceptance

Nonroot SentinelX on `vmi3305168`:
- `bash -n`: PASS.
- Read-only `preflight`: PASS; output `G3_PREFLIGHT=PASS`, `LEGACY_MICRO_STATE_ACTIVE_AND_UNMODIFIED=YES`, `PROTECTED_STAGING_ALREADY_EXISTS=NO`, `G3_APPLY=NOT_EXECUTED S8_OPTIN=NO`.
- Negative control: `G3_ACTION=stage` under UID994 returned **40, `G3_BLOCKED=ROOT_REQUIRED`**. No write made.
- **Root staging action not yet executed/verified.** This is not a passing ACL mutation test.

## Operational risk / exact pending handoff

The **S8 release-local Micro observer script still embeds the legacy absolute `STATE_ROOT`**, and Unified/FAST currently consume legacy `research/.../latest.json`. This staged protected directory is intentionally NOT used by those execution paths yet. A later strictly controlled handoff must: (a) prove the release-local Micro writer UID980 uses the protected target, (b) preserve latest public-data / FAST reader continuity, and (c) verify root process/handoff isolation before **any** S8 opt-in. Such a change may require a separately reviewed exact Git SHA and new root-release attestation. **Do not silently point production source or symlink legacy path here.**

The current root units are legacy and the natural Micro state continues to update. This staging operation alone does **not** satisfy G3 end-to-end or S8 PAPER cutover. Frozen S7 test repair was previously merged and QA passed; effective PAPER/LIVE and rollback checks remain pending.

## Operator stage command

Use the exact V2-style SHA-pinned private copy pattern. Set `G3_ACTION=stage` **only** when conducting this isolated state stage; see assistant-supplied pinned one-time command.

**Rollback** (dormant, unmodified stage only) via the same exact script with `G3_ACTION=rollback` and the same SHA validation.

**State before operator root staging:** `G3_READONLY_PREFLIGHT_PASS_ROOT_STAGE_PENDING_S8_NO_GO`.

No unrelated architecture, new service or shadow collector was added.

## Root stage attempt — UID980 access assertion failed (2026-10-11 UTC)

Operator executed original SHA-pinned stage script (`1a48e409ed89cef2a97aa8b425bbf102104449eef584725a797254a1988421a6`). Result:

```text
G3_BLOCKED=UID980_DIR_WRITE_DENIED
```

**Independent VPS evidence (SentinelX UID994, read-only):**

- `/opt/bottrade-spot/state` was created root:root, mode 0755, no named ACL.
- The failed transient directory was **quarantined**, not promoted, to `/opt/bottrade-spot/state/.micro-failed-20261011T002907Z-1494623`.
- The normal target `/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1` **does not exist**.
- Quarantined directory ACL: owner root; mode `0770`; named `user:spotv4micro:rwx`, ACL mask `rwx`, default UID980 `rwx`, other `---`. UID994 cannot read the quarantined directory, consistent with intended DAC denial.
- Root ancestry `/`, `/opt`, `/opt/bottrade-spot`, and `/opt/bottrade-spot/state` is root-owned, mode 0755. Filesystem `ext4 rw`; `runuser` and `/usr/bin/test` are root-owned executable commands and `spotv4micro` exists as UID980/GID974.
- Both systemd units still reference legacy Python; **no cutover**. The source Micro state has not been altered by this staging action, per script scope.

**Diagnostic conclusion:** the printed error is the result of `runuser -u spotv4micro -- /usr/bin/test -w "$tmp"` returning nonzero. From the preserved ACL, absence of directory write permission is **not independently demonstrated**. Possible remaining causes include runtime `runuser` credential/sandbox behavior or an access decision at the time of verification. No speculative ACL widening or bypass is authorized.

**Next hard gate: read-only root credential/access triage first.** Use an operator privileged terminal to inspect `id`, `runuser` return codes for `/usr/bin/id`, `/usr/bin/test -x`, `/usr/bin/test -w` on the exact quarantined directory, `namei -om`, and `getfacl -cp`. Never print the Micro JSON contents or inherit exchange/API credentials. Only after these results can the root-only script be corrected safely and re-tested in disposable protected staging. Do **not** rerun `G3_ACTION=stage` unchanged and do **not** cut over S8.

**Status:** `G3_STAGE_FAIL_CLOSED_QUARANTINED_CREDENTIAL_ACCESS_DIAGNOSTIC_PENDING_S8_NO_GO`.

## Focused G3 probe repair (source branch, no root re-execution yet)

The failed transient directory's preserved ACL explicitly grants effective UID980 `rwx`, despite the first `runuser ... /usr/bin/test -w` result. This does **not** establish whether the UID980 process could actually create files at failure time; there is no privileged process trace for that attempt.

The revised *same* staging script now **requires actual filesystem operations**, not a `test -w` proxy:
- `runuser -u spotv4micro -- touch <private-staging-directory>/.g3_uid980_permission_probe_<PID>` **must succeed**, followed by UID980 `rm` of that probe;
- UID980 `touch` of the root-owned staged `state.json` **must succeed** (mtime only, preserves bytes);
- UID994 `touch` of a new probe file **must fail**, and UID994 `touch` of the staged root-owned `state.json` **must fail**.
- On UID980 failure, print the exact staging ACL (no JSON contents), quarantine staging and stop. UID994 success still rejects promotion. No use of `chmod 777`, blanket ACL widening, root writer fallback or skipped verification.

**Patch principle:** a positive proof of actual UID980 create/unlink + root-owned file-write permission is **stronger** than the previous `access(2)` check. It avoids approving inaccessible state and does not ignore a real failure. It is not a claim that the root write probe already passed.

**Revised V2 packet staged in VPS:** `/mnt/spot/ext/tmp/spot-s8-postmerge-trusted-release-20261011/spot_v4_s8_g3_uid980_protected_state_stage_v1.sh`

Revised **SHA256**: `0e2c097193767dbdb8dcf442ab8ba3690639874e5ee06babd6a801cc98d1da99`.

Revalidation using SentinelX UID994:
- `bash -n` **PASS**.
- `G3_ACTION=preflight` **PASS**, protected target absent.
- Negative `stage` and `rollback` from UID994 both rejected with exit 40 `G3_BLOCKED=ROOT_REQUIRED`.
- Git staged source and VPS source bytes must be independently compared again before any operator action.
- Revised root staging action **NOT RUN**; success/rollback not claimed.

Old packet SHA256 `1a48e409ed89cef2a97aa8b425bbf102104449eef584725a797254a1988421a6` is **superseded; do not rerun it**. The failed quarantined directory is preserved for forensic inspection. Neither the directory nor live Micro source should be deleted or altered.

**Status:** `G3_OLD_STAGE_FAIL_CLOSED_V2_ACTUAL_WRITE_PROBE_QA_PASS_ROOT_RETEST_PENDING_S8_NO_GO`.
