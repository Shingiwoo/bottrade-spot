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
