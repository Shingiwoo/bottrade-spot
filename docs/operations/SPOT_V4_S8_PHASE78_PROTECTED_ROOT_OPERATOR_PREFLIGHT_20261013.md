# S8 Phase 7–8 — root-only protected-state preflight operator (2026-10-13)

**Status:** SOURCE-ONLY / ROOT COMMAND PREPARED / NOT EXECUTED / NO DEPLOYMENT  
**Change owner:** existing Unified BS S8 Phase 7–8 recovery; PR #1175  
**Boundary:** read-only protected BS metadata; writes *one sanitized audit receipt only*.  
**Last confirmed VPS:** S8 candidate 5 services inactive/disabled; legacy 3 timers active; paper approval absent. SentinelX is nonroot and cannot inspect BS protected state.

## Scope and reason

Root operator must prove protected state prerequisites from the actual S8
namespace without weakening `ProtectHome=yes` or granting extra ACL.
The existing source is pinned as a **SHA256-verified operator helper**.
It is not a new scanner, stage, scheduler, decision engine, READY path, or
PAPER integration.

The helper checks 15 explicit allowlisted state inputs, including Phase 1,
Market, Generation, Phase 6, optional Target/Exit evidence,
Parent, Timing, Regime, Final Plan, Strategy Forward `preregister.json`,
private authority and Phase9 consumer state. It reports file presence,
JSON-object validity, observed mtime, evaluated_at age and context count
**without exporting symbols, generation IDs, credentials, trading content,
raw stderr or whole state objects**.

Missing or stale historical files should not be automatically labeled
pipeline regression: the natural cycle has been rolled back and the current
snapshot might not contain the old stage outputs. Required inputs for the
**next** cycle must be proven at execution time.

## Root operator: execute manually, once, on control-plane

First review the PR and exact probe source:
`scripts/ops/spot_v4_s8_phase78_protected_state_probe_readonly_v1.py`.
Use SSH terminal, not SentinelX nonroot escalation. Do NOT alter permission,
service, timers, PAPER or exchange access.

```bash
sudo bash -euo pipefail <<'S8_ROOT_PREFLIGHT'
WORK="$(mktemp -d /root/s8-phase78-readonly.XXXXXX)"
trap 'rm -rf "$WORK"' EXIT
git clone --quiet --depth 10 --branch fix/s8-phase7-8-protected-inputs-20261013 \
  https://github.com/Shingiwoo/bottrade-spot.git "$WORK/repo"
SCRIPT="$WORK/repo/scripts/ops/spot_v4_s8_phase78_protected_state_probe_readonly_v1.py"
printf '%s  %s\n' \
  '2866672701709e5309d08ccfc4c9215e0ece0606f30975063a4ff4348b125a33' \
  "$SCRIPT" | sha256sum --check --status
python3 "$SCRIPT" --report-id S8_PHASE78_ROOT_PREFLIGHT_20261013_R1
S8_ROOT_PREFLIGHT
```

**Root trust:** the checkout is newly created under root-only `/root`;
the operator's exact audit source is pinned by SHA256 **before** execution.
If the branch, network, checksum, output directory or existing receipt
differs, fail without running the probe. The helper refuses nonroot runs,
untrusted/symlink paths and repeat report IDs. It reads only a fixed S8
path allowlist and never evaluates/parses secret/environment values.

The single permitted write is the new sanitized receipt:
`/mnt/spot/ext/tmp/s8-diagnostics/S8_PHASE78_ROOT_PREFLIGHT_20261013_R1.json`.
The helper uses exclusive create; it never overwrites receipts.

## Independent SentinelX readback

When the operator command returns success, read the above exact path through
SentinelX. The report must be reviewed for required Generation and
Qualification inputs, `preregister.json`, optional owner/authority states,
freshness and JSON validity. **Do not infer child exception merely from
file presence/absence.** Historical child stderr was not exported in old
receipt.

## Before any merge/deployment

PR #1175 source tests, S7/S8 isolation, canonical governance, documentation
sync and exact source have to remain PASS. A new immutable release must be
staged only after its own QA, then tested through a **new one-shot BS-only
operator** with rollback receipt. Historical c4ede/b8fc operators must not
be reused. Parent → Timing → Target/Exit → Canonical Plan downstream results
and exact same-cycle Generation must be verified independently. Subprocess
exit zero is not equivalent to Canonical READY. L3/L4 Stage/Pattern and UI P1–P3
remain separate gates.

**Provisional decision: root preflight pending; no deploy/PAPER/BE/LIVE.**

## Actual receipt — executed and read back (2026-10-13 00:42:08 UTC)

The operator returned `SANITIZED_READ_ONLY_RECEIPT_CREATED`, 15 paths.
SentinelX then successfully read
`/mnt/spot/ext/tmp/s8-diagnostics/S8_PHASE78_ROOT_PREFLIGHT_20261013_R1.json`.

- Present JSON: Opportunity, Market Context, Generation, Final Qualification,
  Qualification Evidence.
- Generation and Qualification each have **63 contexts** and are **486+ minutes
  stale** relative to this probe, hence cannot be reused for new admission.
- Qualification Evidence has **0 contexts**; Phase6 source selects
  `ENTRYABLE_RESEARCH_CANDIDATE` rows only, which is not a proof that all 63
  opportunity/qualification rows failed or that there is a crash.
- Parent and Target/Exit latest absent; Timing/Regime/Native/Canonical paths
  and Strategy Forward preregister parent absent or untrusted (not conclusively
  classified as individual file missing).
- Market Context uses top-level `observed_at`, while the generic probe
  inspects only `evaluated_at`; its timestamp flag `ABSENT_OR_INVALID`
  must not be interpreted as missing source freshness metadata.
- Output confirms `natural_ready_verified=false`,
  `runtime_mutation=false`, `secret_exported=false`,
  `paper_be_live_access=false`.

**Updated status:** `ROOT_READONLY_PREFLIGHT_PASS / FRESH_NATURAL_BS_ONLY_PENDING`.
Do not reissue this fixed report ID or reuse old consumed operators. The
remaining step is a reviewed, new immutable release and a separately guarded
fresh BS-only natural acceptance, not ad-hoc Phase7/8 replay.
