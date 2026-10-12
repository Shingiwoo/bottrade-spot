# Shared audit receipts — SentinelX readable (BOTTRADE-SPOT)

Date: 2026-10-12  
Change ID: `BOTTRADE_SPOT_SHARED_AUDIT_RECEIPT_STORE_V1`  
Scope: **read-only auditing/report storage**, not a trading release.

## Outcome: operator runs one command, replies "sudah", ChatGPT reads receipts

Avoid copying full terminal output into chat. Capture **only reviewed, non-secret audit evidence** in a stable VPS directory; ChatGPT can then inspect the files via SentinelX, validate SHA256 and report concise DONE/PENDING/BLOCKER findings. The folder is intentionally **not** `/tmp` and must not depend on ephemeral tool workdirs.

Canonical storage:

```text
/mnt/spot/research/ops_audit_receipts/
  root/       # root-produced sanitized operator receipts, root-write only
  agent/      # SentinelX/nonroot sanitized audit reports, group-write
```

Existing VPS facts checked on 2026-10-12: SentinelX runs as UID **994** with supplementary group `bottrade-data`; `/mnt/spot/research` exists as `root:root 0755`, is traversable by SentinelX but not writable by it. This parent prevents the agent from renaming the root-owned receipt directory. **The new store requires one root provisioning command before claiming READY.** The root/agent split preserves ownership provenance: the agent cannot edit root-authored receipts.

## One-time root operator setup — exact command

Human operator runs this once on VPS as an interactive privileged action. The script uses only literal local OS commands, **does not execute repo/agent-writable code as root**, does not restart services, enable timers, access credentials or change trading state. It refuses an existing store rather than silently altering its permissions.

```bash
sudo bash -lc '
set -euo pipefail
B=/mnt/spot/research/ops_audit_receipts
test -d /mnt/spot/research && test ! -L /mnt/spot/research
getent group bottrade-data >/dev/null
id -nG sentinelx | tr " " "\n" | grep -qx bottrade-data
if test -e "$B" || test -L "$B"; then
  echo "AUDIT_STORE_ALREADY_EXISTS_REVIEW_REQUIRED"
  exit 3
fi
install -d -o root -g bottrade-data -m 2750 "$B" "$B/root"
install -d -o root -g bottrade-data -m 2770 "$B/agent"
umask 027
printf "AUDIT_STORE_PROVISION=PASS\nROOT_ROLE=root-write-only\nAGENT_ROLE=sentinelx-write\n" > "$B/root/setup.receipt"
chown root:bottrade-data "$B/root/setup.receipt"
chmod 0640 "$B/root/setup.receipt"
stat -c "AUDIT_DIR=%U:%G:%a:%n" "$B" "$B/root" "$B/agent"
echo "AUDIT_RECEIPT_STORE_ROOT_SETUP=PASS"
'
```

Expected directories: base `root:bottrade-data 2750`; `root/` `root:bottrade-data 2750`; `agent/` `root:bottrade-data 2770`. SentinelX has **read/execute** on both and **write** on `agent/` only. Permissions are scoped to this new directory; do **not** `chmod -R 777`, publish HTTP, grant access to `/root`, `.env`, Telegram credentials, Binance API keys, PAPER ledgers, or secrets.

**After running the command, the operator should only reply "sudah".** ChatGPT MUST then use SentinelX to independently check: `stat` for these three paths, root receipt readable, an agent-side harmless write/read/hash test, and no unexpected permission changes. It reports `AUDIT_RECEIPT_STORE=READY` only if access truly works. If SentinelX is offline, report `PENDING_READBACK` rather than asking for pasted full logs.

## Standard non-secret receipt flow

Source helper: `scripts/ops/spot_v4_audit_receipt_store_v1.py`. In a trusted, reviewed Git checkout (ordinary nonroot process):

```bash
python3 scripts/ops/spot_v4_audit_receipt_store_v1.py --check

# Run only an approved, NON-SECRET audit/QA command. The helper does not run it:
approved_sanitized_audit_command 2>&1 |
  python3 scripts/ops/spot_v4_audit_receipt_store_v1.py --save --label example-audit
```

The helper accepts up to 8 MiB UTF-8, rejects common credential/token patterns rather than pretending automatic redaction guarantees safety, uses exclusive no-symlink creation, saves as `0640`, prints **only receipt path + SHA256 + bytes**, and never executes arbitrary shell commands. Use `set -o pipefail` when a command is piped into it, so a failed audit is not hidden by a successful save. For operator-root scripts, the reviewed root-owned operator action should output a **sanitized receipt** into `root/` (mode 0640, group `bottrade-data`); do not invoke a helper from a mutable nonroot checkout as root.

Examples of admissible evidence: bounded test counts, source/merge SHA, unit enabled/active **states** without EnvironmentFile contents, sanitized failure category, canonical stage counts, hash/check receipts, source timestamp, and applied/not-applied flags. A full console log is admissible **only after verifying it cannot include secrets or sensitive data**. If the raw output is unsafe, save just a separate sanitized JSON/text summary; leave raw privileged diagnostics in their original restricted location. Do not pipe entire `env`, arbitrary `journalctl`, private Telegram payload, paper position content, signing data, `systemctl cat` containing secret references/values, HTTP authorization headers, or SSH material.

Every long-running audit/repair session: write `summary.txt` or a bounded receipt containing `UTC`, repo and source SHA, changed/read-only scope, test counts, `PASS|FAIL|WAIT`, one proven blocker, file paths/hashes, next action. If multiple detailed files are safe to share, put them inside that role-owned directory, never in anonymous `/tmp`. Avoid new schedulers and unnecessary duplicate captures.

## ChatGPT readback procedure (ALL Chat A/B/C)

1. Use SentinelX on `control-plane`. Do not assume the result from a user's "sudah" alone.
2. Check metadata and `setup.receipt` in `/mnt/spot/research/ops_audit_receipts/root/`, with no secret reads.
3. List only the targeted files under `root/` and `agent/`, prefer the most recent receipt for the named task; verify SHA256, origin and timestamp, check freshness against current Git/runtime SHA.
4. Read the relevant sanitized receipt (or a bounded tail/range). Avoid pasting large raw logs into chat. Report at most the key output, evidence file path, hash, and remaining blocker.
5. Do not interpret `AUDIT_RECEIPT_SAVED=PASS` as QA passing or trading runtime deploying. It only proves saved evidence. Preserve canonical R0/R1/R2 permissions, S7/S8 security, PAPER epoch, Telegram dedup, BE/LIVE boundaries.
6. If the path is missing, inaccessible or contains sensitive material: `READBACK_BLOCKED`, one targeted remediation; do not loosen root/home ACL or print sensitive logs to work around it.

**Retention:** limit receipts to <=8MiB each; archive/prune on explicit operator maintenance (no new cron and no automatic deletion of provenance). Root directory is authoritative operator evidence; group-writable agent directory is observational and should not be accepted as root approval or cryptographic authority by itself.

## Test boundaries and rollback

- Provisioning is a one-time **root operator** action; Git merge alone does not provision it.
- Safe rollback for new empty folders: operator reviews whether receipts must be preserved, then removes only the new store after archiving; no blanket rm/permission changes.
- Git rollback: revert the README, runbook and optional receipt helper/test. No service cutover or trading state change.

References: [GitHub Merge Access & Safe Handoff](GITHUB_MERGE_ACCESS_AND_SAFETY_HANDOFF_20261012.md), [Fast Deployment](SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_20261012.md), [Canonical Change Control](../canonical/CHANGE_CONTROL.md).
