# L0/S8 WATCH v1.1 — Historical S8 wheel lock declarations gate

2026-10-21 Asia/Jakarta. SOURCE ONLY; NO INSTALL OR RELEASE.

Active BS Stage native WATCH immutable writer is schema 1.0, release ae933d84a15888a24151c02f83310042b1e15a3d, untouched. Bottrade Web port 8877 current reader v1.0 remains active. Webanalisa 8866 remains inactive and disabled.

Prior PR #1388 produced root-only inert WATCH v1.1 source overlay with 21 original imported Python source modules and exactly one changed WATCH module, but NO executable virtualenv. The separately verified original venv has 12 script launchers pointing to a past release 3b433d67 and may NOT be reused as-is.

## Original source evidence

Historical Git S8 G2 installer scripts/ops/spot_v4_s8_g2_root_venv_install_db637_20261011.sh, SHA256 fc4acf7ea5b8f47d08670169a18812a0ed8ee5d287a56e6b0d36cd49e48047ac (Git source main 053183bfc95337b410a1df7ebacc12d0278c38f3), explicitly binds executable release ID db63782bb5658ef19440df016475489493fd12c3, NOT the new v1.1 source overlay reviewed Git d50b5921cdd12744a3e12494ebdf8bdfd39a2755.

The embedded heredoc wheel-lock SHA256 is b03cc94bb9425cce98bb2d7ec76f881d918c69b7712b25ae8a87117dcaecdff1, containing 18 unique exact package versions and declared PyPI SHA256 wheel hashes. The active original requirements.lock SHA256 is 13de446ef6ff286600a21b1201cb64a32bc9a856c1f44f79437babd52596917e. All 13 original direct requirement versions are included in the declared 18 hashes. Five additional declarations are iniconfig, packaging, pluggy, pygments, websocket-client. pip bootstrap is separate.

## Implemented offline verification

Added scripts/ops/spot_v4_l0_s8_watch_wheel_lock_reuse_gate_v1.py, an explicit-input fail-closed source-only checker. It verifies exact installer and requirement-file SHA pins, the literal heredoc and its LOCK_SHA, 18 unique version/hash rows, exact coverage of 13 lockfile versions, and root-protected inert source overlay manifest with no deployment authority. It does NOT execute the shell installer, pip or any trading source, download wheels, perform market requests, write orders, or mutate original systemd/venv/release/bridge.

Natural protected audit mode 0600:
 /mnt/spot/research/ops_audit_receipts/root/l0_s8_watch_v11_wheel_lock_declaration_review_20261021T0900Z.json

Result PASS_DECLARED_WHEEL_HASHES_COVER_LOCK_HISTORICAL_INSTALLER_HOLD, 18 declared hashes, 13 versions covered, actual wheel artifact binaries independently verified = 0, release_approved = false, pip_executed = false. Ten focused hermetic unit tests PASS, including valid pin case, installer/lock SHA mutations, duplicate or hashless wheel line, embedded lock SHA drift, wrong direct requirement version, forged overlay authority, symlink input and no-execution properties.

## Remaining release gates

Do not execute the old G2 installer for the new WATCH cohort. Need a separately reviewed, exact-source-bound installer with externally verified actual binary wheel bytes and Python 3.14 compatibility, full trust and transitive package manifest, new venv built at its final path (correct launcher shebangs and pyvenv.cfg), root-owned dependency/interpreter/ELF security, no LIVE credentials/direct network capability under L0/S8, complete rollback and signed original ledger continuity. Web Bottrade 8877 needs independently approved v1.0/v1.1 read-model release FIRST, before any original Stage writer v1.1 cutover. Keep Webanalisa 8866 off.

Resource distinction: free disk observed approximately 115.4 GiB during this source-only review. The 120 GiB cutoff in separate Capital Rotation D1 operator documentation is NOT automatically a minimum for S8 venv installation. The eventual new S8 installer needs its own independently reviewed resource gate; none was run.

Official Binance Spot REST documentation checked on 2026-10-21: https://developers.binance.com/en/docs/products/spot/rest-api . No Binance API request, signed TRADE action or endpoint change was made.

Roadmap remains L0/S8 executable HOLD, L2 natural geometry reasons PARTIAL, followed by L3 movement stages and L4 FAST/MEDIUM/SWING under exact canonical identity.


## 2026-10-21 — Later real wheel binary review

The earlier source-only review's zero actual wheel bytes verified has now been superseded by a separate read-only protected audit discovering existing 18 actual wheel archives. All 18 SHA256 ZIP files and 4360 internal RECORD file hashes match and pass integrity checks (11 new tests). Still no installer, pip, runtime source or Web cutover. The historical G2 installer remains bound to db637 and is NOT authorized for WATCH v1.1. Full evidence docs/operations/SPOT_V4_L0_S8_WATCH_V11_LOCAL_WHEEL_BINARY_ATTESTATION_20261021.md.
