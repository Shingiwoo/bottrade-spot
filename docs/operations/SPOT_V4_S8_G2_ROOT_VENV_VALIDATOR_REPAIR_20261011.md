# S8 G2 isolated root venv — validator repair, 2026-10-11

**Objective:** complete G2 trusted Python environment installation without relaxing import/manifest/order safety. This is an installer-only repair; **no S8 activation**.

## Observed incident

- Approved source: merged PR #988 `be283fa96341a3cee5fc2bfcd6877699e547f0b3` (root-owned source at `/opt/bottrade-spot/releases/<SHA>/app`).
- Previous root installer SHA256: `5a501efaca253fdc114829b4c7aec006b5c8a628a507f2a4a5a62204214a1e09`.
- Root attempt: 18 hash-pinned Python wheel packages installed; `pip check` printed "No broken requirements found"; `PY_VERIFY` failed at `assert len(pins)==18`.
- Root rollback trap quarantined the incomplete venv to `/opt/bottrade-spot/releases/be283fa96341a3cee5fc2bfcd6877699e547f0b3/.failed-venv-20261010T234607Z`. Original target `venv` absent after failure; no unit cutover.
- Exact defect: a comment line `# Additional declared requirements.txt package: websocket-client==1.9.2.` was incorrectly counted as a dependency due to unconditional `'==' in line` parsing. This falsely produces 19 pins from a genuine list of 18.
- Root systemd unit declarations remained pointed at the legacy `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python`; S8 opt-in and UID980 ACL untouched.

## Smallest correction

New reviewed file: `scripts/ops/spot_v4_s8_g2_root_venv_installer_v2.sh`.

One-line change within the embedded `PY_VERIFY`: parse only nonempty, noncomment requirement lines.

```python
if line.strip() and not line.lstrip().startswith('#') and '==' in line:
```

All hash pins, `len(pins)==18`, app import-origin verification, no legacy/native `/proc/self/maps`, root permission checks, source checksum gate, quarantine/rollback, and `S8_OPTIN=NO` semantics are retained.

Source-equivalent staged copy for root operator:
`/mnt/spot/ext/tmp/spot-s8-postmerge-trusted-release-20261011/root_operator_hashed_venv_install_v2_comment_filter.sh`

**Staged patched file SHA256:** `d303e1b49bb3cbe780f99c0f8f8bb306b3a992ebd9dce930d3f3784f742f07d3`.

## Tests / limitation

- Original file hash validated against recorded SHA; V2 patch confirmed as exactly one changed line; `bash -n` PASS.
- Quarantined failed venv observed; no active `venv` target.
- QA validator using pinned QA venv: 18 wheels / 7 application module origins PASS. QA-only substitutions were necessary to point to QA's wheel lock and allow QA's legitimate `/mnt/spot` library mappings; **the production V2 installer leaves the stringent maps check unchanged**.
- **Root install of V2 not yet performed/accepted**. Do not claim root G2 PASS from QA alone.
- Frozen S7 remains `40 PASS / 1 strict source_manifest FAIL`, although decision payload parity and 11 required controls were PASS in read-only replay. G3, Micro→FAST continuity, and PAPER S8 cutover all remain NO-GO.

## Operator steps

1. Compare repo V2 source with staged copy and verify SHA256 above; ensure exact source tree is still `be283fa...`, old venv target is absent and services remain legacy.
2. Use a temporary private root copy (never execute directly from mutable staging) and verify its **SHA256 after the copy and immediately before execution**, then run with `S8_VENV_ACTION=install`. Use controlled root terminal; no changes via SentinelX sudo.
3. Require `ROOT_VENV_IMPORT_ORIGIN_AND_PIN_CONSISTENCY=PASS`, `ROOT_VENV_PROVISIONED=...`, `S8_OPTIN=NO`, no service changes. Independently attest root ownership, pins, Python binary, ACL and PAPER/LIVE service declarations.
4. If installation fails, the script quarantines the new incomplete venv. Do not force a cutover. Continue Frozen S7 reconciliation separately with **no fixture/hash rewriting merely to pass tests**.

**Rollback:** this installer retains `S8_VENV_ACTION=rollback` and will only quarantine the exact own-provenance venv when unreferenced by service/process.

**Status at documentation time:** `DONE_INSTALLER_FIX_QA_ONLY; ROOT_G2_PENDING; S7_NO_GO; PAPER/LIVE_UNCHANGED`.

**Non-goals:** no trading strategy/profile tuning, new schedules, production release migration, systemd restart, BE/LIVE orders or S7 waiver.

---

## G2 closure — operator root install + independent SentinelX verification (2026-10-11 WIB)

**Updated status:** `PASS_G2_ROOT_TRUSTED_VENV_INDEPENDENT_NONROOT_ATTESTATION_S8_NO_GO`.

The operator ran the V2 hash-verified private root-copy installer (SHA256 `d303e1b49bb3cbe780f99c0f8f8bb306b3a992ebd9dce930d3f3784f742f07d3`) and supplied these exact completion markers:

```text
ROOT_VENV_IMPORT_ORIGIN_AND_PIN_CONSISTENCY=PASS
ROOT_VENV_INSTALLED_MODULES=18
ROOT_VENV_APPLICATION_MODULES=7
NATIVE_LEGACY_MAPS=NONE
ROOT_VENV_PROVISIONED=/opt/bottrade-spot/releases/be283fa96341a3cee5fc2bfcd6877699e547f0b3/venv
SOURCE_SHA=be283fa96341a3cee5fc2bfcd6877699e547f0b3
WHEEL_LOCK_SHA256=b43ece6f9468cc95f0573b1a3900b80c02331e57c3e68992e9338d7a7c4b8847
S8_OPTIN=NO SYSTEMD_CHANGE=NO UID980_ACL_CHANGE=NO
FROZEN_S7_GATE=NOT_ATTESTED_IN_THIS_SCRIPT
```

An **independent read-only UID994 SentinelX check** on `vmi3305168`, beyond the operator's output, verified:

- Source `be283fa96341a3cee5fc2bfcd6877699e547f0b3` exact installed `app_files.sha256` tree: **PASS**.
- Root venv `/opt/bottrade-spot/releases/be283fa96341a3cee5fc2bfcd6877699e547f0b3/venv` present; CPython **3.14.4**; wheel hash-lock SHA256 **exact match** `b43ece6f9468cc95f0573b1a3900b80c02331e57c3e68992e9338d7a7c4b8847`.
- **18 of 18** package versions match the lock; package origins point within the root venv; `pip check` **PASS**.
- **7 of 7** critical BS application module imports resolve inside root-owned source; no native process mapped from legacy `/home/coin_screener_v4_0_0_rc1_1` or staging `/mnt/spot`.
- All scanned venv nodes root-owned, no symlinks or group/world write; UID994 cannot write. `/opt` ancestors, source/venv roots, `bin/python`, `site-packages`, provenance and lock have root ownership, nonwritable modes, **no named/default ACL**.
- `spot-v4-unified-bs-v1.service` and `spot-v4-canonical-signal-dev-paper-v1.service` **still declare the legacy interpreter** in `ExecStart`, not this venv. No S8 opt-in/cutover done. Services were observed in `activating/start` state in this audit; this is **not** a production service-completion/health attestation.

Operator-private independent evidence: `/mnt/spot/ext/tmp/spot-s8-postmerge-trusted-release-20261011/g2_root_venv_independent_attestation_20261011.json`

Receipt SHA256: `95ed18150e42b3ce4dfeaa1e218ea053bbea720ef8d5a92c67a228fcade45abc`.

**G2 closure decision:** root-owned isolated Python/dependency/import trust **PASS** for this reviewed source SHA. This is not permission to cut over S8 or to close unrelated gates.

**Still pending (separate gates):** frozen S7 strict historical `source_manifest` integrity (prior `40 PASS / 1 FAIL`, not rerun or waived in this G2 audit); UID980 G3 state ACL; natural Micro→FAST; effective PAPER/LIVE declaration and rollback cutover preflight. Do not force READY or permit BE/LIVE changes.

**Rollback preserved:** the V2 installer can quarantine its own venv with `S8_VENV_ACTION=rollback`, only when not referenced by service/process. Do not invoke rollback as part of successful G2 closure.

**Scope of this closeout:** verification and docs/receipt only. No systemd changes, root deployment, new timers, trade plans, READY/PAPER/Telegram mutations or strategy tuning by this verification.
