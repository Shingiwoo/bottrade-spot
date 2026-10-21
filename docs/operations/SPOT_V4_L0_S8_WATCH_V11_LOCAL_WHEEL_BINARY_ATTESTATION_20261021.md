# L0/S8 — Original WATCH v1.1 actual wheel byte integrity

Date 2026-10-21 (Asia/Jakarta). Source-only proof PASS; executable release HOLD. The original Unified BS/Signal Dev/Bottrade Web remain unchanged, original native WATCH producer schema 1.0.0, Web 8877 original native reader v1.0, Webanalisa 8866 disabled.

## Provenance and results

Historical S8 G2 installer scripts/ops/spot_v4_s8_g2_root_venv_install_db637_20261011.sh reviewed SHA256 fc4acf7ea5b8f47d08670169a18812a0ed8ee5d287a56e6b0d36cd49e48047ac contains 18 package wheel SHA256 declarations; embedded wheel-lock digest b03cc94bb9425cce98bb2d7ec76f881d918c69b7712b25ae8a87117dcaecdff1. All 13 direct original requirements.lock versions covered (file SHA256 13de446ef6ff286600a21b1201cb64a32bc9a856c1f44f79437babd52596917e). This installer binds HISTORICAL G2 release db63782bb5658ef19440df016475489493fd12c3, and must NOT be executed as a WATCH v1.1 installer.

The previous PR #1393 source-only checker correctly recorded 0 wheel binaries inspected at that time. A new read-only search subsequently discovered an existing P2A G1B micro candidate folder containing 18 wheel archives, root-owned mode 0400, with root-owned, no-group/other-writable ancestor and wheel directories (wheel directory 0500):

/mnt/spot/research/ops_audit_receipts/root/staging/p2a_g1b_micro_candidate_20261019T101000Z/wheels/

New offline, explicit-hash gate scripts/ops/spot_v4_l0_s8_watch_local_wheel_artifact_gate_v1.py checks original historical wheel declarations and the non-authoritative 21-file inert source-only WATCH v1.1 overlay, then verifies:
- EXACT 18 actual wheel archive SHA256 byte values match all 18 reviewed historical declared SHA pins, no missing/extra/symlinked wheel files.
- ZIP CRC, safe archive member names (no path traversal or symlinks), bounded file sizes/compression ratios, metadata Name/Version, wheel tag compatibility with Python 3.14 x86_64 and wheel metadata agreement with filename.
- Each zip .dist-info/RECORD lists the archive files and their internal cryptographic digests/lengths. REAL result: **4,360 verified internal RECORD file hashes**, 18 self-RECORD rows appropriately exempt.
- NO imported wheel code, package install, pip, new virtualenv, market request, trading, service mutation, or activation. This is an on-demand read-only source/audit tool.

Real protected receipt (mode 0600):
/mnt/spot/research/ops_audit_receipts/root/l0_s8_watch_v11_actual_18_wheel_full_record_20261021T0900Z.json

Result PASS_18_LOCAL_WHEEL_BINARIES_SOURCE_REVIEW_ONLY: 18/18 actual wheel SHA256, 18/18 ZIP+metadata+Python tag verification, 4360 internal file hashes PASS, release_approved=false. Files remain in their existing P2A protected staging folder; no copy or modification.

11 new hermetic stdlib tests PASS: positive 18-wheel binary verification, external byte tamper, forged wheel inner RECORD, wrong package identity, dangerous archive traversal, incompatible interpreter ABI, extra/missing wheels, unsupported target Python, untrusted temporary ancestor, and no-install/network/no-systemctl assertion. The tests generate tiny synthetic wheels, not actual Binance traffic or trading credentials.

Official Python Packaging wheel specification for METADATA, WHEEL tags, RECORD: https://packaging.python.org/en/latest/specifications/binary-distribution-format/

## Remaining independent gates

These hashes prove the presence and bounded integrity of 18 matching historical wheel binary files, NOT publisher signing, reproducible PyPI provenance, vulnerability-free code, third-party permissions or an approved S8 executable release. The wheel bytes were sourced from a separate P2A audit candidate; no permission to activate that candidate or its runtime was inferred.

Future separately reviewed L0/S8: write new exact source-and-final-release-path-bound installer using preverified offline wheel artifacts (pip --no-index --find-links with --require-hashes, never a re-run of historical db637 script); verify complete installed dependency and Python 3.14 native/ELF provenance, correct shebangs and pyvenv.cfg, S8 credential and network/AF_UNIX isolation, immutable original source boundary, full rollback. Coordinate native Web 8877 dual-schema 1.0/1.1 reader FIRST; do not enable Webanalisa 8866. Only subsequently can original WATCH v1.1 produce natural causal source reasons for CUP_AND_HANDLE and SYMMETRICAL_PENNANT. L3 movement-stage and L4 FAST/MEDIUM/SWING remain independent next stages. No trading authority change.

Terminal L0/S8 EXECUTABLE HOLD, L2 natural evidence PARTIAL. No production service, release, active venv, source ledger or Binance action altered.


## 2026-10-21 — Source-pinned offline PLAN produced (not installation)

The 18 verified actual wheel files and original-preserving 21 Python files now feed a reviewed Git HEAD-pinned offline installer PLAN only, with new exact 18-hash requirements file and separate deterministic candidate ID. Ten focused tests PASS; no pip/venv or active runtime mutation. Runbook docs/operations/SPOT_V4_L0_S8_WATCH_V11_SOURCE_PINNED_OFFLINE_INSTALL_PLAN_20261021.md. Future actual offline installer and full S8 release gate remain separate.
