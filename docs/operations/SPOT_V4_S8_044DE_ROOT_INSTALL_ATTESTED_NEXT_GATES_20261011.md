# S8 044de trusted root install verification — NO CUTOVER (2026-10-11)

**Decision: TRUSTED_SOURCE_AND_VENV_INSTALLED_PASS; LIVE-ORDER_HARDBLOCK_NOT_ATTESTED; S8_PAPER_CUTOVER_NO-GO.**

## Root operator result accepted

Operator executed the exact SHA256-pinned root source and Python dependency install packet after merge of PR #1084 and PR #1085:

- Source-only installer SHA256 `0ec3d54b38d3542b20bfe6245987bab716dca84d8510cd780568ec7714426015` verified.
- Venv installer SHA256 `5c950ee25479e3cfd7fb0a291941ca939f8e004078418b6defc24bdf4879f1dd` verified.
- Root source installed at `/opt/bottrade-spot/releases/044de338988050e0f7628f5c7be5e564e1ae98b1`, `SOURCE_ONLY=YES`, `ACTIVATED=NO`.
- Wheel-hashed venv installed in that exact source release; 18 pinned modules, wheel lock SHA256 `e8380b2883eb7204128265472cf27ce6f78d8a952bbdb7dfdad634e7c001f25f`.
- `pip check` passed; import-origin verification passed for 7 representative application modules; legacy native maps absent.
- Operator: `TRUSTED_RELEASE_SOURCE_AND_VENV=PASS`, `LEGACY_TIMERS_UNCHANGED=YES`, `S8_PAPER_CUTOVER=NO`.
- `PYTHON_DEPENDENCY_TRUST=NOT_ATTESTED` was printed by the **source-only phase** before dependency install; it does **not override the subsequent independently passing venv installation**. `FROZEN_S7_GATE=NOT_ATTESTED_IN_THIS_SCRIPT` does not mean frozen S7 failed; this stage script does not attest it. No repeated G1/G2 or retrospective S7 audit is required here.

## Independent SentinelX VPS verification, 2026-10-11 06:46–06:48 UTC

- Root release exact-source `source_provenance.txt` reports SHA `044de338988050e0f7628f5c7be5e564e1ae98b1`, tree `6d8f3e2ca959d6b91ec5c3c3d485bea467981521`, prefixed Git archive hash `39fc433d573a6f2af16f22e7fdbcbe3010e1fba4f36830032fed0360f11d16ad`, 2740 blobs, `ACTIVATED=NO`.
- New venv provenance matches root source SHA and pinned wheel lock. Root-owned release and `app_files.sha256` exact hash-parity verification **PASS**. `pip check` **PASS**.
- **455/455 PASS** when run directly from newly root-installed `044de` source and its own new `044de` venv, instead of only QA extraction under the older interpreter.
- Root-installed source's synthetic bwrap test: direct INET blocked, fake Unix public GET PASS, fake signed Binance order packet REJECTED, 0 real Binance API requests, cutover forbidden.
- Both legacy timers remained `active`; both legacy services still referenced `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python`, `User=root`, `PrivateNetwork=no`, no `IPAddressDeny`, environment files / loaded credential declarations present, `ProtectHome=no`, `ProtectSystem=no`. No new release ExecStart cutover.
- Dedicated system principals `spotv4paper`, `spotv4bs`, `spotv4public` and `spotv4telegram` are **NOT PRESENT**. Existing `spotv4micro` principal exists; do not change its ownership or cadence.
- Unix socket runtime roots `/run/bottrade-spot-public-market` and `/run/bottrade-spot-telegram` **ABSENT**. Prototype source tests do not replace actual principal, broker or socket provisioning.
- Protected Micro state `/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1` root-owned `uid=0,gid=0,mode=0770`; candidate non-root reader's ACL/capability has **NOT** been engineered/attested. UID994 inability to read protected state is a boundary, not a target to circumvent.
- Latest **legacy-only** Sonar Decision `evaluated_at=2026-10-11T06:47:15.153279Z`: 6 decisions, 0 actionable (`WAIT_PULLBACK=1`, `WAIT_RECLAIM=4`, `WAIT_RETEST=1`). Legacy Canonical BS READY latest summary `evaluated_at=2026-10-11T06:46:47.115408Z`: 2 `CANONICAL_READY`, 70 `WAIT_TARGET_EXIT_PLAN`; cannot be treated as S8 forward acceptance. `spot_v4_sonar_canonical_generation_bridge_v1` state root absent in this host survey. Do not backfill / synthetic-replay historical fixtures into natural evidence.

## Capability, network and recovery gates still unresolved

1. **End-to-end transitive LIVE-order hard-block:** current root service security does not restrict direct outbound network or access to local credentials. Candidate Unix-client and market-only broker code have strong unit tests, but the live kernel-systemd topology, Linux user and group memberships, permitted Unix sockets, credential files, DNS/egress limits and all nested child processes have not been attested.
2. **Production data and notifier services:** source public-only GET gateway prototype and Telegram Unix client have no independent active broker systemd units, trusted socket directories or validated peer UID. Broker cannot be an unrestricted CONNECT/forward proxy. Telegram must use a separate token-owning service with canonical routing and idempotent send/edit acknowledgments; missing broker is fail-closed.
3. **Remaining external data sidecars:** existing direct-child call graph includes `urllib.request` for major-mover context and multiple nested external intelligence feeds. Migrating only `BinancePublicClient` does not prove full network isolation; classify each required feed as brokered public-only or explicitly fail-closed/deactivated for candidate before scheduler startup. Preserve admission/strategy/READY criteria.
4. **Protected state handoff:** required non-root read access to protected UID980 Micro (without broadening world-readable ACL) and narrow legitimate writable mutable state for single-owner PAPER. No permission change until writer/reader ownership matrix has been reviewed.
5. **Transactional production rollback:** previous root read-only inventory covered 4 unit/timer files and 6 state root directories but did not produce a frozen snapshot. Real tree includes Signal Dev nested `telegram`, `signals`, `events`, `triggers`, `trigger_evaluation`, `deployments`; missing Generation Request root `spot_v4_sonar_canonical_generation_bridge_v1` and other writer-owned roots must be reconciled. Synthetic 9/9 rollback tests PASS but cannot authorize production cutover. All producer timers must drain before an exact file+ledger+dedup backup; rollback needs an actual restore rehearsal and duplicate-prevention receipt.
6. **Acceptance:** only after the above pass, review a tightly bounded PAPER-only candidate cutover (no LIVE and no BE changes) with one writer per symbol and state path, fail-closed WAIT cases, then authenticate FRESH scheduled protected Micro→FAST and natural Sonar actionable→Generation Request→Generation→Qualification→READY→PAPER provenance. No such S8 event is attested yet.

## Git and deployment provenance

- Application SOURCE SHA installed is `044de338988050e0f7628f5c7be5e564e1ae98b1`. This includes merged PR #1069 `9e7b668f5a3be2a51bd11954cfa7bf8db011fc52` and PR #1083 `70b6b8cab5f256fc15dfe2974e217781416c2062`; their ancestry to 044de was verified.
- The documentation-only merge of this record does **not** modify source files within the immutable installed 044de application. Never deploy a later app code edit by silently substituting it into the pinned 044de directory.
- No production systemd restart/reload, timer switch, state, ledger, notification, strategy, risk, BE or LIVE order mutation occurred in this assistant audit.

**Final: `S8_044DE_TRUSTED_SOURCE_VENV_PASS__REGRESSION_ON_NEW_ROOT_455_PASS__LEGACY_RUNTIME_UNCHANGED__GATE_NETWORK_STATE_ROLLBACK_PENDING__NO_GO`.**
