# S8 Phase 7–8 — immutable release and fresh BS-only natural acceptance

**2026-10-13 | State: MERGED / IMMUTABLE STAGED / NATURAL BS-ONLY EXECUTED ONCE / CANONICAL_PENDING / NO PAPER CUTOVER**  
**Existing sector:** Unified BS, Phase 7/8 compiler/sidecars. No new scanner, scheduler, decision owner or BE path.  
**Operator status:** BOTH old exact-SHA staging and natural once-only commands are CONSUMED. **DO NOT execute either again**. See actual natural-cycle result section.

## Proven prior evidence

- Previous immutable source `c4ede52ea40b041528158a6e33daccfefe4b7c70` exists in `/opt/bottrade-spot/releases`, root-owned. Earlier natural BS receipt reports 9/9 early stages PASS and rollback verified; Parent and Target/Exit downstream independently FAIL_OPEN. **Canonical READY was never verified**.
- 2026-10-13 00:42 UTC protected state read-only receipt:
  `/mnt/spot/ext/tmp/s8-diagnostics/S8_PHASE78_ROOT_PREFLIGHT_20261013_R1.json`.
  Opportunity, Market, Generation (63 contexts), Qualification (63 contexts) and Evidence (0 contexts) are JSON objects; Generation and Qualification are 486+ minutes stale. Parent and Target/Exit outputs ABSENT; many optional downstream parents absent/untrusted.
- Current Candidate services are disabled/inactive and 3 original Spot timers remain active. The S8 PAPER approval marker is absent.
- This release replaces **code only in a new immutable path**. S8 BS mutable state continues to live under `/var/lib/bottrade-spot-s8/bs`. No direct Phase7/8 replay of old contexts is allowed.

## Operators

1. `scripts/ops/spot_v4_s8_phase78_immutable_stage_20261013.py`:
   isolated exact HEAD Git archive, full SHA1 Git blob and root mode parity,
   release tree unchanged invariants, reviewed file allowlist, safe copy of
   previous root-owned venv, BS/PAPER **--help only** import smoke. Stages an
   inert release; **does not activate any systemd service or pointer**.
2. `scripts/ops/spot_v4_s8_phase78_bs_only_once_20261013.py`:
   separate root-gated one-shot natural BS cycle, 17-minute systemd runtime
   cap, broker via bounded UNIX socket, `spotv4bs` nonroot transient with
   `ProtectHome=yes`, `PrivateNetwork=yes`, `AF_UNIX` only and
   `BLOCK_LIVE_ORDER=true`. Preserves all PAPER/Telegram/BE/LIVE.
   Archives previous stage-receipt directory by an exclusive new name and
   creates fresh receipts. After the cycle, stops broker/transient, removes
   only its two scoped drop-ins, and verifies **all** original pointers,
   candidate inactiveness, three legacy timers and no PAPER activation.
   Cycle receipt is exclusive-create at
   `/mnt/spot/ext/tmp/s8-diagnostics/S8_PHASE78_NATURAL_BS_20261013_R1.json`.
   Old b8fc/c4ede once-only helpers are **never rerun**.

Both helpers require a 40-hex source SHA in CLI; neither may be called as
`--source-sha main`. Natural helper requires its actual executing script
to reside inside the newly published immutable release.

## Historical stage operator — ALREADY EXECUTED, DO NOT REPEAT

Only when the exact PR merge has been independently verified with GitHub,
replace `<EXACT_MERGED_40_HEX_SHA>` below with the **actual, immutable merge SHA**.
The placeholder must never be run literally.

```bash
sudo bash -euo pipefail <<'S8_PHASE78_STAGE'
umask 077
SHA='<EXACT_MERGED_40_HEX_SHA>'
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || exit 2
WORK="$(mktemp -d /root/s8-phase78-stage.XXXXXX)"
trap 'rm -rf "$WORK"' EXIT
git clone --quiet --branch main https://github.com/Shingiwoo/bottrade-spot.git "$WORK/repo"
test "$(git -C "$WORK/repo" rev-parse HEAD)" = "$SHA"
python3 "$WORK/repo/scripts/ops/spot_v4_s8_phase78_immutable_stage_20261013.py" \
  --repo-root "$WORK/repo" --source-sha "$SHA"
test -d "/opt/bottrade-spot/releases/$SHA/app"
S8_PHASE78_STAGE
```

This command is an **inert stage**, not natural acceptance. No root execution
was performed by this assistant. If the exact HEAD has moved, the operator
fails closed; do not relax the source pin. Do not execute it against a Draft PR.

## Actual root staging acceptance — 2026-10-13 01:18 UTC

**New exact immutable source:** `0e90dfb0889684d185f97d5e8097c054d04e7258` (PR #1175 merged). This release SHA remains the natural-cycle pin even if `main` receives newer documentation-only commits.

User root-stage receipt was independently cross-checked through nonroot SentinelX:

- `result=PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT`;
  `source_blob_parity=2888`, `candidate_started=false`,
  `candidate_units_changed=false`, `prior_release_unchanged=true`,
  `paper_cutover=false`, `telegram_sent=false`, `be_live_change=false`.
- Immutable release directory `/opt/bottrade-spot/releases/0e90dfb0889684d185f97d5e8097c054d04e7258`: `root:root 755`,
  `app` and `venv` also root-owned; BS runner and one-shot operator SHA256
  match Git source.
- Five candidate services remain `inactive/disabled`; three legacy timers
  `active/enabled`; PAPER cutover marker absent.
- Exact original pointers:
  BS `1dfe2c311d9a24af351d9370028224529be1340f`,
  market broker `3b433d6758c152d1a01166e0ae2fd08971e51303`,
  PAPER `51f13dc2d670b1c47974a1bd7d33e6bdf897aa46`.
- Expected new natural-cycle report
  `S8_PHASE78_NATURAL_BS_20261013_R1.json` **absent** at verification.
- Post-merge merged SHA tests: **32 contract tests PASS** (7 staging,
  6 natural operator, 10 Phase7/8 bindings, 9 root probe).
  First isolated shallow Git clone test failed due to missing historical
  base SHA; exact same tests passed after deepening Git history, with
  no code change. This is not production or runtime-stage acceptance.

**Acceptance:** `PASS_INERT_STAGE_VERIFIED / NATURAL_CYCLE_NOT_STARTED`.
Run only the **natural acceptance** section below using the immutable
SHA above, in a separate bounded 20-minute session, after root preflight.
Do not re-run the exclusive immutable stage command. No READY/PAPER/BE/LIVE
activation is authorized.

## Historical natural operator — ALREADY EXECUTED ONCE, DO NOT REPEAT

This root operation is **already completed** and MUST NOT be repeated. The following is historical command documentation only. It may reach
the bounded systemd limit of 1020 seconds. Perform only if the staged source
passed exact-blob parity, all candidate services are still off, legacy timers
are on, broker and credential boundaries are intact, and source-specific
frozen S7 / rollback prerequisites are cleared.

```bash
sudo bash -euo pipefail <<'S8_PHASE78_NATURAL'
SHA='<EXACT_MERGED_40_HEX_SHA>'
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || exit 2
OP="/opt/bottrade-spot/releases/$SHA/app/scripts/ops/spot_v4_s8_phase78_bs_only_once_20261013.py"
test -f "$OP" && ! test -L "$OP"
python3 "$OP" --source-sha "$SHA" --preflight
python3 "$OP" --source-sha "$SHA" --run
S8_PHASE78_NATURAL
```

Operator must not be invoked more than once because new drop-ins/archive/receipt
are exclusive. Do not overwrite a failed receipt or manually remove evidence.

## Actual natural-cycle acceptance — 2026-10-13 01:31–01:36 UTC

**Release exact Git SHA:** `0e90dfb0889684d185f97d5e8097c054d04e7258` (already staged inert and unchanged). The authorized operator executed its **new**, non-replayable, root-only once-cycle; the resulting sanitized report was independently read by SentinelX:

`/mnt/spot/ext/tmp/s8-diagnostics/S8_PHASE78_NATURAL_BS_20261013_R1.json`

Proven from the actual report:

- `preflight=PASS`, `cycle_exit=0`; **all 13 required sidecar stage receipts** are exactly `PASS` and `returncode=0` with cycle timestamps, including the previously broken Parent Thesis, Lane Timing, Final Target/Exit, and Canonical BS Plan.
- The verified Phase8 output is fresh at `2026-10-13T01:36:16.391573Z`, with status `PASS_CANONICAL_PENDING_FRESH`, `canonical_ready_independently_verified=false`, `paper_activation=false`.
- `s8_bs_natural_cycle=PHASE1_TO_8_SUBPROCESS_PASS_READY_UNVERIFIED` and `result=PASS_BS_ALL_STAGES_READY_UNVERIFIED`. These statements certify **subprocess-stage and pending-artifact recovery**, **not Canonical READY**.
- `terminal_reached=true`, yet `P4_FAST_PULLBACK_HOLDOUT_SIDECAR=SKIP_UPSTREAM_NOT_PASS` at 01:36:23Z. Existing source calls P4 with `upstream_status=str(strategy_forward_validation_sidecar.get("status") or "")` and skips unless this status is exactly `PASS`. Thus the terminal's direct upstream Strategy Forward was **not PASS**, but its exact current status and prerequisite availability are **not in this summarized natural receipt**.
- Source `_run_strategy_forward_validation_sidecar` checks both the Git code script and protected S8 `research/spot_v4_strategy_forward_validation_v1/preregister.json`; when either is absent, its status is `SKIP_SOURCE_MISSING`. Earlier 00:42 root read-only probe reported the preregistration parent absent/untrusted; **do not transfer that previous state uncritically to the new cycle**.
- `rollback_verified=true`, scoped pointers rolled back, BS network isolation `CONFIG_ENFORCED`; no PAPER cutover, Telegram message, BE or LIVE change.
- Independent post-cycle SentinelX `systemctl show` confirms **five S8 candidate services inactive/disabled**, three legacy timers active/enabled, approval guard absent and both scoped transient drop-ins absent. Pointer identities restored: BS `1dfe2c31...`, broker `3b433d67...`, PAPER `51f13dc2...`.

**Decision: `PASS_S8_PHASE7_PHASE8_NATURAL_SOURCE_RECOVERY / HOLD_TERMINAL_STRATEGY_FORWARD / CANONICAL_PENDING_NO_READY`.**

### Optional root-only status check (NO replay, no state mutation)

Because the Strategy Forward stage receipts live under BS-protected state,
nonroot SentinelX cannot independently read their content. The command below
only prints validated scalar stage fields and preregistration **file-type**
metadata. It never exports the preregistration contents, RAW logs, plan,
signals, generation IDs, API keys or environment.

```bash
sudo python3 - <<'PY'
import json
from pathlib import Path
import stat
import datetime as dt

BASE=Path("/var/lib/bottrade-spot-s8/bs/research")
S=BASE/"spot_v4_s8_bs_stage_receipts_v1"
RELEASE="/opt/bottrade-spot/releases/0e90dfb0889684d185f97d5e8097c054d04e7258"
names=("STRATEGY_FORWARD_VALIDATION_SIDECAR", "P4_FAST_PULLBACK_HOLDOUT_SIDECAR",
       "CANONICAL_BS_PLAN_READY_SIDECAR")
start=dt.datetime.fromisoformat("2026-10-13T01:30:00+00:00")
end=dt.datetime.fromisoformat("2026-10-13T01:38:00+00:00")

for name in names:
    p=S/(name.lower()+".json")
    try:
        if p.is_symlink():
            raise ValueError("symlink")
        st=p.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_uid != 979 or st.st_nlink != 1 or not 2 <= st.st_size <= 4096:
            raise ValueError("metadata")
        obj=json.loads(p.read_bytes())
        at=dt.datetime.fromisoformat(str(obj.get("time_utc","")).replace("Z","+00:00"))
        if (obj.get("model")!="SPOT_V4_S8_BS_STAGE_RECEIPT_V1"
            or obj.get("stage")!=name or obj.get("source_release")!=RELEASE
            or at.tzinfo is None or not start <= at <= end):
            raise ValueError("provenance")
        status=obj.get("status")
        rc=obj.get("returncode")
        if not isinstance(status,str) or not status.isupper() or not isinstance(rc,(int,type(None))):
            raise ValueError("status")
        print(name,"STATUS="+status,"RC="+str(rc))
    except (OSError,ValueError,TypeError,KeyError):
        print(name,"STATUS=UNVERIFIED")

p=BASE/"spot_v4_strategy_forward_validation_v1/preregister.json"
try:
    st=p.lstat()
    state="PRESENT_REGULAR" if stat.S_ISREG(st.st_mode) and st.st_nlink==1 and not p.is_symlink() else "UNTRUSTED"
except (FileNotFoundError,NotADirectoryError):
    state="MISSING_OR_PARENT_ABSENT"
except OSError:
    state="UNVERIFIED"
print("STRATEGY_FORWARD_PREREGISTER",state)
PY
```

This status check is **not** permission to generate a synthetic `preregister.json`, start PAPER, activate READY or replay the consumed natural operator. A future Strategy Forward validation must have a legitimate preregistered owner, real post-cutover canonical READY signals, and permitted PAPER lifecycle evidence before it can perform meaningful forward outcome evaluation. If the current status is SKIP_SOURCE_MISSING, document it as an **unavailable downstream research prerequisite**, not a Phase7/8 failure.

### Root scalar follow-up actual result — 2026-10-13 (verified operator output)

The operator ran the documented root **read-only** status check for
the **same 2026-10-13 01:30–01:38 UTC** natural release cycle; output:

```text
STRATEGY_FORWARD_VALIDATION_SIDECAR STATUS= SKIP_SOURCE_MISSING RC= None
P4_FAST_PULLBACK_HOLDOUT_SIDECAR STATUS= SKIP_UPSTREAM_NOT_PASS RC= None
CANONICAL_BS_PLAN_READY_SIDECAR STATUS= PASS RC= 0
PREREGISTER MISSING
READY_FEED PRESENT_REGULAR
```

These are operator-supplied read-only findings, matched against existing
source code and the independently verified natural sanitized receipt.
No raw protected Strategy state was exported through SentinelX.

**Causal classification and scope:**

1. Existing Unified BS `_run_strategy_forward_validation_sidecar`
   requires both its checked-in script and
   `BS/research/spot_v4_strategy_forward_validation_v1/preregister.json`.
   This specific preregistration path is confirmed **MISSING**. The observed
   `SKIP_SOURCE_MISSING` is therefore an expected fail-closed gate, **not**
   evidence that the completed Phase 7/8 subprocess chain regressed.
2. `_run_p4_fast_pullback_holdout_sidecar` checks
   `upstream_status == "PASS"` from Strategy Forward. It therefore returns
   `SKIP_UPSTREAM_NOT_PASS` without running the P4 holdout. This is a
   dependent research terminal skip, **not** a failure of the 13 required
   natural acceptance stages.
3. `ready_feed.json` is `PRESENT_REGULAR` by root file metadata, **not
   verified `CANONICAL_ACTIVE`**; existence alone is not an authority
   assertion. The verified Phase8 artifact from this cycle remains
   `CANONICAL_PENDING`. The forward validator requires a legitimate
   `forward_validation_preregister` gate (fixed cohort thresholds,
   permitted review cells, no historical backfill or automatic promotion)
   **and** a canonical feed with `authority_mode=CANONICAL_ACTIVE`.
   Do not infer that supplying the missing file would make validation pass.
4. Both one-shot BS root operators remain **consumed**. No source fix,
   permissions bypass, synthetic preregistration, paper signal generation,
   CANONICAL_ACTIVE activation or re-run is authorized by these facts.

**Final root-cause statement:**
`PHASE78_NATURAL_PASS / STRATEGY_FORWARD_PREREGISTER_MISSING /
 P4_DEPENDENCY_SKIP_EXPECTED / READY_FEED_AUTHORITY_UNVERIFIED /
 CANONICAL_PENDING_NO_READY / ROLLBACK_PASS`.

**Next real engineering work** is a separate governance-approved change
for legitimate forward cohort source/preregistration ownership and READY
authority transition prerequisites **only if** policy and real post-cutover
evidence justify it. Phase8 causal candidate rows and rejection reasons
can first be audited independently read-only to determine actual READY
starvation. Avoid conflating Strategy Forward research validation with
canonical admission or adding a second READY owner.

### Remaining handoff

- Validate Phase8 candidate rows and exact Opportunity/Generation causal identities independently **without exposing trade payloads**. A canonical `CANONICAL_PENDING` artifact can exist with **zero READY**; this cycle did not prove READY.
- Terminal/Strategy Forward research branch remains a separate gate. Verify its exact stage receipt and legitimate preregistration source; do not fabricate research cohorts.
- UI P1–P3 (L3/L4 Movement Stage/Pattern, Blocker/WHY/NEXT, FAST/MEDIUM/SWING) remain unverified by these 13 sidecar process-PASS signals and require own production-data provenance acceptance.
- No further root cycle or release rollback is required solely to establish that Phase7/8 source-path recovery passes. All old once-only operator IDs and reports must remain immutable.


## Acceptance truth table

| Gate | Pass requires |
|---|---|
| Early pipeline | All nine Phase1–6 stage receipts PASS, verified fresh source identity |
| Parent Thesis | Same-cycle PASS and new `latest.json` |
| Lane Timing | Same-cycle PASS and new `latest.json` |
| Final Target/Exit | Same-cycle PASS and new `latest.json` |
| Canonical Plan | Same-cycle PASS and fresh `latest.json` with exact model and `authority_mode=CANONICAL_PENDING` |
| Non-activation | No `ready_mutation`, ready_registry empty, PAPER/BE/LIVE false |
| Rollback | Scoped systemd pointer restore PASS, candidate inactive, legacy timers remain active/enabled |
| UI P1–P3 | NOT COVERED by Phase7/8 subprocess or compiler PASS; requires separate Stage/Pattern/Lane generation-keyed causal evidence |

Do **not** assert Canonical READY or paper profitability from subprocess
returncode=0, empty/zero evidence rows, or terminal receipt presence alone.
Strategy Forward preregistration was confirmed **MISSING** by the later
root-only scalar follow-up. No synthetic preregistration or READY promotion.

**Required after operator:** use SentinelX to read the new sanitized receipt
and check runtime-stage provenance. If any stage fails, keep PR/release HOLD
and debug that stage without bypassing canonical or broker safety.
