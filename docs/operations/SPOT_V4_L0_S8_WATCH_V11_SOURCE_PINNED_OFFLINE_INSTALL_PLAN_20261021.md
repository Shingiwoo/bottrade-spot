# L0/S8 — WATCH v1.1 source-pinned offline installation plan, no installation

Date 2026-10-21, Asia/Jakarta. Decision: PASS_OFFLINE_INSTALLER_PLAN_ONLY_NO_EXECUTABLE_RELEASE. Release HOLD.

## Frozen source chain

Reviewed initial Git main db4b5768814ccc320e873f1244cd3eda417f0c61; original active BS Stage bridge SHA 72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542 still runs immutable original WATCH v1.0 release ae933d84a15888a24151c02f83310042b1e15a3d. Current Bottrade Web 8877 native reader is v1.0, Webanalisa 8866 remains OFF.

Inert 21-file Stage source-only overlay manifest:
/mnt/spot/research/ops_audit_receipts/root/staging/l2-watch-v11-overlay-20261021T1518WIB/SOURCE_ONLY_MANIFEST.json
WATCH v1.1 source SHA 23612687888b6337fcb365c793fcae9e221993f30a0a5b9af9a9a99f1d791f7e; all 20 other local imported Python sources byte-identical to original immutable release. Original reviewed WATCH commit d50b5921cdd12744a3e12494ebdf8bdfd39a2755.

Historical S8 installer SHA fc4acf7ea5b8f47d08670169a18812a0ed8ee5d287a56e6b0d36cd49e48047ac binds OLD db637 release, not WATCH v1.1 and must not be executed for the new cohort. Original requirements.lock SHA 13de446ef6ff286600a21b1201cb64a32bc9a856c1f44f79437babd52596917e. Real prior P2A protected staging has 18 actual read-only wheel binaries, 18/18 verified against historical SHA declarations, 4360 valid inner RECORD cryptographic hashes. No publisher signing or runnable Stage release is implied.

## Source-only implementation

Added scripts/ops/spot_v4_l0_s8_watch_v11_offline_installer_plan_v1.py. It requires exact explicit source SHA and reviewed local Git HEAD (read-only rev-parse, never fetch), rehashes all original-preserving 21 local Python overlay bytes, and reruns the earlier strict 18 real wheel archive/RECORD audit. A deterministic NEW 40-hex candidate release identity is computed from pinned WATCH SHA, source manifest SHA and independently generated 18-wheel requirement hash list SHA. It does not create a directory under /opt or run pip. Its only output is a new exclusive root-owned mode 0700 staging directory, with a 0600 18-package hash requirements file and 0600 non-executable JSON plan.

First audited plan:
/mnt/spot/research/ops_audit_receipts/root/staging/l0-s8-watch-v11-install-plan-20261021T1710WIB/
- Candidate identity b6834f67acda092a53fa57bb9180762a8ad8f3fa, planned final root /opt/bottrade-spot/releases/b6834f67acda092a53fa57bb9180762a8ad8f3fa, ABSENT on VPS.
- s8-wheel-requirements.hashes.txt SHA 23349bddfed5ded94158d7887417f47ecd2dc43a5fd9f81c9f46c689bd3ff921.
- Reviewed wheel archive count 18, inner RECORD file hash count 4360, future source hash SHA-pinned.
- Proposed future pip args only (never executed): Python -I -m pip --isolated install --no-index --find-links PROTECTED_WHEEL_DIR --only-binary=:all: --require-hashes --no-deps --no-cache-dir -r FINAL_SOURCE_PINNED_REQUIREMENTS.
- no-deps means every installable requirement is explicit, but it requires independent evaluation of the complete PEP 508 dependency/marker graph before installer execution. No implied S8 permission.
- pip_executed false, venv_created false, deployment_authorized false, production_modified false, orders_created false and Webanalisa_activated false.

Ten focused hermetic unit tests PASS including exact one-source/18-wheel plan, wrong Git HEAD, changed WATCH source, changed local dependency source, forged original overlay authority, failed wheel binary audit, output overwrite, forbidden production target, missing SHA pin and no installation action. Tests use a temporary fake Git repo and a mocked SUCCESS result from the already independently tested wheel binary gate. The REAL protected VPS plan reruns the actual wheel archive bytes and was separately verified.

References: https://pip.pypa.io/en/stable/topics/secure-installs/ and https://pip.pypa.io/en/stable/cli/pip_install/ and https://docs.python.org/3/library/venv.html . Pip supports offline --no-index and --find-links, all-hash --require-hashes and only binary wheels. Python virtualenv launchers contain path-specific shebangs and are not portable between immutable releases.

## Required L0/S8 next gates

1. Separately review and implement an actual final-path root-owned offline executable installer pinned to approved future Git source and exact 18 wheel hashes; reattest wheel/source bytes at execution time, verify resolved package constraints and interpreter/native libraries. The present code is a PLAN, not the installer.
2. Independently prove clean final Python 3.14 venv prefix, matching launcher shebangs and pyvenv.cfg, trusted installed package/ELF provenance; do not copy old live venv or execute old db637 installer.
3. Complete original parent runtime budget, AF_UNIX broker/public-only market credential/network isolation, S8 OS and separately tested transactional rollback; no changes to READY/PAPER/BE/LIVE or Binance orders.
4. Release approved Bottrade Web 8877 native v1.0/v1.1 compatible reader FIRST; leave Webanalisa 8866 disabled. Later Stage native WATCH v1.1 publication may collect real natural CUP_AND_HANDLE and SYMMETRICAL_PENNANT reasons; L3 movement stage and L4 FAST/MEDIUM/SWING remain separate.

All original BS/Signal Dev/Web runtime files and active source ledgers remain untouched. Terminal L0/S8 executable HOLD, L2 PARTIAL.


## 2026-10-21 — Declared default wheel dependency graph PASS (not installation)

A new read-only PEP 508 metadata graph gate has reattested all 18 binary wheel SHA256, 4360 internal RECORD file hashes, the existing source-only install plan SHA and all 128 Requires-Dist declarations. For CPython 3.14.4/Linux/x86_64 with no requested extras, 13 active required dependencies have no missing packages or version conflicts (17 new focused tests PASS). This does NOT upgrade the plan to an actual installer or executable release. New runbook docs/operations/SPOT_V4_L0_S8_WATCH_V11_PEP508_DEPENDENCY_CLOSURE_20261021.md.


## 2026-10-21 — Separate VENV-only operator implementation: read-only preflight HOLD

An explicit root-only new VENV operator was implemented after the source-only plan. Its default preflight verifies fully staged app source, new release ID, 18 wheel pin hashes and independent VENV-only/no-cutover operator approval. The actual new FULL app release and approval remain ABSENT, so preflight returns HOLD and did not run pip (15 synthetic tests PASS). Runbook docs/operations/SPOT_V4_L0_S8_WATCH_V11_VENV_ONLY_OPERATOR_INSTALLER_20261021.md.
