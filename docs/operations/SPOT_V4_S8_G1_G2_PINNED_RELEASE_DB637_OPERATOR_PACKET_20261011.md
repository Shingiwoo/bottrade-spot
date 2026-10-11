# S8 G1/G2 — Exact source release G3 candidate (2026-10-11)

Status: **QA_PREPARED — ROOT_OPERATOR_INSTALL_PENDING — S8 NO-GO**

## Context and immutable commit selection

After PR #1073 merged its protected Micro→FAST source handoff, Web UI merge(s) subsequently advanced `main`. Verified `origin/main` at preparation: `db63782bb5658ef19440df016475489493fd12c3`, containing the G3 code and Web documentation/executables. This is the **pinned candidate commit**. The operator installers committed after this SHA deliberately install that exact Git commit, not a moving HEAD or unverified UID994-writable code; further Git documentation commits do not silently change this release identity.

G1 immutable source source-of-truth:
- `SHA=db63782bb5658ef19440df016475489493fd12c3`.
- `TREE=11908d25028884a3f06e904004f54435e2f275a6`.
- `COUNT=2703` regular tracked Git blobs, only mode 100644/100755, **zero symlinks**.
- `ARCHIVE_SHA256=49fc1344495e562e03483d78e57a85a601e9cfafaeb65c9feb76fa8273e15277`, size 36,321,280 bytes.
- Git archive extracted to nonprod `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/qa_extract/app`; exact Git blob parity **2703/2703 PASS** (all file bytes verified against Git object IDs).
- `G1 SOURCE QA` receipt: `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/g1_source_qa_manifest.json`, SHA256 `eb79001dcac40e18aed43e6f4258abd30b8f3ecbf7a59e44817c744390d956b7`.

The target `/opt/bottrade-spot/releases/db63782bb5658ef19440df016475489493fd12c3` did **not** exist at preflight. The old immutable source `be283fa96341a3cee5fc2bfcd6877699e547f0b3` and its venv remain untouched.

## Source-backed validation

- Existing exact G2 root venv interpreter was used **for non-production QA only** to test current Git code from the disposable source extract. The 19 dedicated S8/Micro/FAST/Sonar/admission suites passed **272/272**, 0 fails (no root release cutover or external market calls).
- QA test log: `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/g3_latest_19suite_regression.log`; SHA256 `1399949f9affdc896a0bfb05105a3ea32e6cf5e6ac2067324195d8d9bd34ddcb`.
- New Git `requirements.txt` exactly equals the old root release requirements bytes; SHA256 for each `5e9153df5c7b24f119fabf4f88210a98c517c4cdfb4bfcba533190a20ab9f23e`.
- G2 reuses *only* the prior reviewed 18-package **hash-locked package list**; its lock file commentary was updated to the new source SHA, yielding exact embedded lock SHA256 `b03cc94bb9425cce98bb2d7ec76f881d918c69b7712b25ae8a87117dcaecdff1`. A new venv must be provisioned under the new root release (do not copy old runtime or trust old G2 attestations by implication).

## Root-only guarded scripts (NOT EXECUTED AS ROOT)

| Mode | Git source | Staged VPS path | SHA256 |
|---|---|---|---|
| G1 source | `scripts/ops/spot_v4_s8_g1_root_source_install_db637_20261011.sh` | `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/root_operator_s8_g1_source_install.sh` | `51dfb969029f877c777dfed86918c5a006c9e00b2e62afd889b241dee53e655f` |
| G2 venv | `scripts/ops/spot_v4_s8_g2_root_venv_install_db637_20261011.sh` | `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/root_operator_s8_g2_venv_install.sh` | `fc4acf7ea5b8f47d08670169a18812a0ed8ee5d287a56e6b0d36cd49e48047ac` |

Root operator **must** copy both scripts to a private root temporary directory, then sha256-check each private copy before execution. The scripts stored in `/mnt/spot/ext/tmp` are UID994-writable QA artifacts; **do not execute them directly as root**.

G1: independent fresh HTTPS clone from GitHub (anonymous public read validated on VPS) into a root-private workspace. Requires candidate commit to be ancestor of `origin/main`, pins exact commit/tree/archive/count and excludes unsafe Git file modes, then atomically creates a new root-owned source release under `/opt`. Generates `source_provenance.txt` and `app_files.sha256` and verifies every byte. **No active service or legacy source modified.** Rollback quarantines an unreferenced dormant release only; refuses when a venv is still attached.

G2: checks exact G1 provenance + all source hashes, creates Python3.14.4 `--copies` venv, installs only hash-pinned 18 binary distributions in isolation using `--no-deps --require-hashes`, verifies installed distributions, clean `.pth`/hooks, app import origins, native mapper, root ownership, modes, `pip check`. Rollback quarantines a dormant unreferenced venv separately.

**Root scripts QA:** both `bash -n` PASS, both nonroot invocation rejected before modification; 18 embedded pinned lock lines and SHA verified, exact tree/blob/archive values independently checked; root execution is still pending.
- Operator packet receipt: `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/g1_g2_operator_packet_qa.json`
- Receipt SHA256 `6244dc1970931d99b4648b2d64f6dde347bc26a878fbd27afcd42980974794e6`.

## Change control & release gates

- Owner: Existing S8 root release preparation (not BS strategy or BE execution).
- Change type: new **inactive** exact-SHA source + venv; current root release and services remain.
- Input/output contracts: no JSON schema, trading parameters, or signal state mutation.
- READY/PAPER/Telegram/BE/LIVE: **NO CHANGE**.
- Root privileges required: **YES** — scripts delivered for operator terminal; SentinelX nonroot cannot install root-owned immutable release.
- New Git commit of installers/docs after `db63782...`: intentional; do not select moving HEAD at root. Pin exact SHA above and confirm it is still an ancestor of Git `main`.
- No scheduler, second Micro producer, or automatic activation; protected state remains dormant under UID980 ACL.

### Mandatory next steps AFTER root operator run

1. Independently check `/opt/bottrade-spot/releases/<SHA>/app_files.sha256` parity, `source_provenance.txt`, effective root owner/modes, UID980 inability to write code and venv but ability to read/execute them, exact interpreter/stdlib/wheel RECORD + import origin.
2. Independently verify `spotv4micro` UID980 can read and write protected Micro state. **Do not run a second live producer simultaneously with the legacy minute producer**; a disposable state and mocks may be tested first.
3. Revalidate natural Micro→FAST causal packets at minute cadence with verified single owner, no stale, swapped or symlinked packet fallback; then test PAPER/LIVE effective guards and rollback preflight.
4. S7 frozen/PR916 source lineage must be reconciled against this exact new commit. GitHub-hosted Canonical Governance/Documentation Sync prior jobs failed before steps; **CI success not assumed**.

**Current final status:** `S8_G1_G2_PINNED_SOURCE_AND_VENV_OPERATOR_PACKETS_QA_PASS_ROOT_INSTALL_PENDING_S8_NO_GO`.

## GitHub-hosted CI / exact QA evidence

The PR branch workflow runs were **not successful**: Documentation Sync run `38105605199` job `114370374807`, and Canonical Governance run `38105605182` job `114370374869`, both returned failure with **zero executed steps**. Do not label these CI PASS; the 272 tests documented above were actually executed independently on VPS disposable source using the previously pinned S8 Python environment.

Source installer and venv installer source bytes were compared directly Git vs VPS: **2/2 parity PASS**. Their SHA256 values above were rechecked; the operator must verify SHA256 of private root copies again before any privileged execution. No root copy has yet been installed.

G1 rollback checks for a referenced live release and refuses rollback if the release already contains a venv, requiring separate G2 rollback first. The scripts are root-only and are not scheduled. Final governance decision to opt into S8 is reserved until all outstanding safety/effective-runtime/natural-continuity gates pass.

## Post-merge Git closure

PR #1075 merged as **`3a531f18f1f7b477f7e4a26026eb011b5278f8db`**. Root release source remains deliberately pinned to the previously verified immutable **`db63782bb5658ef19440df016475489493fd12c3`**; a later metadata-only/installer Git commit is not silently adopted into G1.

Immediately after merge, SentinelX UID994 confirmed both staged operator scripts retained their exact checked SHA256 values; the intended new release directory under `/opt` **did not exist**; the old release was present; both live unit ExecStarts still referenced the legacy Python interpreter. Thus PR merge was *documentation/installer only*, not root install or S8 cutover.

**Operator root copy and SHA-verified invocation pending.** Root checks and new G2 interpreter provenance MUST be independently attested after the operator installs them.

**Status:** `MERGED_PINNED_G1_G2_ROOT_OPERATOR_PACKET_READY_NO_NEW_ROOT_RELEASE_S8_NO_GO`.
