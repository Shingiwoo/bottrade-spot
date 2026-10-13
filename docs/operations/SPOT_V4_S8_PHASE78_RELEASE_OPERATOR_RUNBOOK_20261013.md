# S8 Phase 7–8 — immutable release and fresh BS-only natural acceptance

**2026-10-13 | State: SOURCE-ONLY / RUNBOOK PREPARED / NOT MERGED OR DEPLOYED**  
**Existing sector:** Unified BS, Phase 7/8 compiler/sidecars. No new scanner, scheduler, decision owner or BE path.  
**Root trigger:** only after *exact* Git source merge, release QA, safe operator preflight and independent review.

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

## Stage operator: separate root session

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

## Natural acceptance operator: **new separate session**, after stage proof

This is a **separate** root operation, not bundled into staging. It may reach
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
Strategy Forward preregistration remains absent/untrusted; it cannot be
invented to promote research.

**Required after operator:** use SentinelX to read the new sanitized receipt
and check runtime-stage provenance. If any stage fails, keep PR/release HOLD
and debug that stage without bypassing canonical or broker safety.
