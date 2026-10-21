# L0/S8 — WATCH v1.1 executable venv launcher trust / rollback HOLD

2026-10-21 Asia/Jakarta. Verdict: HOLD_VENV_STALE_RELEASE_LAUNCHERS. Source-only safety audit, NO production release or service modifications.

## Original immutable source

Original Unified BS Stage native WATCH remains on schema 1.0.0, bridge SHA256 72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542, immutable release ae933d84a15888a24151c02f83310042b1e15a3d. Active Web native WATCH reader on Bottrade port 8877 is also schema 1.0-only. PR #1388 created an inert local 21-file source-only v1.1 overlay without executable venv; no Stage promotion has happened.

Pinned audited existing release interpreter SHA256: 52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41. Existing app/requirements.lock.txt SHA256: 13de446ef6ff286600a21b1201cb64a32bc9a856c1f44f79437babd52596917e. Direct execution of original release venv/bin/python read-only reports Python 3.14.4 and sys.prefix at the CURRENT immutable release, not the previous release. It does not test all third-party imports.

## Native dependency and root ownership audit

New on-demand, offline, no-pip source-only verifier: scripts/ops/spot_v4_l0_s8_watch_venv_trust_gate_v1.py. It requires exact reviewed Python and requirements lock SHA pins, scans original release VENV file metadata for root owner and group/other writability/symlinks, reads package METADATA, compares version pins, and verifies wheel RECORD SHA256 digests/lengths using correct base64 decoding, including legitimate zero-byte files. It creates an exclusive protected JSON report mode 0600. It never executes pip, imports third-party libraries, reads credentials, calls Binance or Telegram, mutates any source, starts/stops systemd or authorizes S8/READY/PAPER/BE/LIVE.

Corrected real VPS report:
 /mnt/spot/research/ops_audit_receipts/root/l0_s8_native_watch_venv_verified_record_20261021T0845Z.json (0600)

Results: 5907 venv filesystem entries, root ownership/writability anomalies 0, symlink anomalies 0. Nineteen installed Python distributions, thirteen locked top-level requirement pins exactly matching installed versions. Six other installed distributions are iniconfig, packaging, pip, pluggy, pygments, websocket-client; the package RECORDs are not independently signed supply-chain attestations. 4843 hashed wheel RECORD file entries verified, 0 hash/size/metadata mismatches, 430 un-hashed metadata entries, no missing RECORD. These are original installed RECORD internal-consistency facts only, not signed PyPI wheel provenance.

**Actual executable trust blocker:** all 12 command wrappers in existing venv/bin have interpreter shebangs hardcoding PREVIOUS immutable release 3b433d6758c152d1a01166e0ae2fd08971e51303 rather than the active ae933d84... release. Affected: f2py, idna, normalizer, numpy-config, pip, pip3, pip3.14, py.test, pygmentize, pytest, tabulate, wsdump. The pyvenv.cfg command creation history also points to prior release. Thus running these wrappers may execute another release environment. This does NOT establish the native Stage is broken because its bridge launches the correct direct current Python binary, and original signed v1.0 WATCH continues.

Initial exploration wrongly counted 196 legitimate zero-byte wheel files as invalid; another exploratory checksum check truncated decoded hash bytes and falsely suggested 19 mismatches. Those exploratory numbers are SUPERSEDED by the corrected SHA-preserving read-only report, with ZERO actual RECORD mismatches. Do not infer package tampering from the superseded observations.

## Security and rollback decision

Eleven new stdlib isolated regression tests PASS: empty zero-byte valid RECORD entries, bad hashes/size, SHA digest trailing zero, path-spoofed/stale shebangs, requirement normalization, invalid pin and read-only scope. No full repo pytest or candidate executable smoke claimed.

An older root-owned protected checkpoint exists at /root/.spot-s8-p012b (mode 0700), and prior release 3b433d67... remains available. Existence alone is NOT a tested rollback or consent for switching services. No rollback was executed. Other S8 OS hardening, trusted wheels/native binaries, credentials, UDS and immutable release activation controls remain independently gated.

**Next release policy:** Never modify the active VENV, repair launchers in place or copy old VENV unreviewed into a new immutable executable release. A separate authorized immutable candidate requires exact final-location rebuilt venv, independently SHA-pinned wheels and complete transitive dependency provenance, correct shebangs and pyvenv.cfg, native-extension/interpreter trust checks, original BS/ledger and rollback continuity. Compatible Bottrade Web 8877 native WATCH v1.0/v1.1 reader must be governed and accepted BEFORE Stage v1.1 writer is promoted. Keep Webanalisa.service port 8866 disabled. Only future original v1.1 natural reason receipts can support closure of CUP_AND_HANDLE / SYMMETRICAL_PENNANT L2 evidence; L3/L4 remain separate.

Session result: L0/S8 HOLD, L2 PARTIAL; original BS, Signal Dev, Bottrade Web runtime and Webanalisa unchanged; NO source/venv/release/bridge/systemd/order changes.


## 2026-10-21 — Historical 18-wheel lock source audit

Historical S8 G2 has 18 exact wheel hash declarations (embedded SHA verified), which cover the active 13 requirements versions. But the old installer binds db637 and does not authenticate or deploy new WATCH v1.1 source, and no real wheel binary bytes were independently verified. Ten new tests PASS; no pip or release execution. See docs/operations/SPOT_V4_L0_S8_WATCH_V11_HISTORICAL_WHEEL_LOCK_REUSE_GATE_20261021.md.
