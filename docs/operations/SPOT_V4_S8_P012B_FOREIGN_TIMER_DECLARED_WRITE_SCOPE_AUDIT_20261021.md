# S8 P0.12B — Foreign Spot Timer Declared Write-Scope Audit (2026-10-21)

Verdict: **READ-ONLY UNIT/SOURCE AUDIT PASS; TRANSITIVE WRITE/EFFECT CLOSURE HOLD; CHECKPOINT NO-GO**.

## Why this audit exists

PR #1432 introduced a fail-closed P0.12B pre-stop gate for four Spot timers
outside the three reviewed maintenance timers (Unified BS, Signal Dev PAPER,
Macro Daily). This work **does not weaken that gate** and never starts or
stops a unit. It measures their declared disk write scopes separately from
the 31 P0.12B research roots, protected Micro Sonar pair and legacy Telegram
migration directory. No credentials or state file payloads are read.

New source: \`scripts/ops/spot_v4_s8_p012b_foreign_timer_boundary_readonly_v1.py\`.

The auditor:
- Reads \`DOMAINS\` from the P0.12B checkpoint source as *AST literals*, not
  by importing/executing an operator containing state-copy or systemctl calls.
- Demands exactly 31 unique named research roots and adds protected Micro
  Sonar plus legacy Telegram as two additional overlap-sensitive roots.
- Reads the effective systemd service/timer properties, rejects unexpected
  identities, writable paths, state, bind/drop-ins, and verifies root-owned
  service fragment/source entrypoint SHA256 against this reviewed baseline.
- Resolves writable directory paths without following final symlinks and
  computes component-wise path overlap.
- Reports only baseline hashes, declared write paths, booleans and blockers.
  No secrets, argv payloads, environment variables, per-coin ledger or
  Telegram content are printed.
- Always returns **exit code 4 (HOLD)**, including if all declared paths are
  disjoint; a completed read-only census never authorizes actual backup.

## Grounded live results, 2026-10-21T14:47:24 UTC

Four **active/enabled** Spot timers and their systemd-declared writable
paths (each separately root-aware reviewed):

| Timer | systemd \`ReadWritePaths\` | UID | Declared overlap |
|---|---|---|---|
| \`spot-v4-custom-signal-healthcheck.timer\` | \`/var/lib/bottrade-spot-alarm-watchdog\` | root | NO |
| \`spot-v4-custom-signal-v1.timer\` | \`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_custom_signal_v1\` | root | NO |
| \`spot-v4-etf-institutional-flow-v1.timer\` | \`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_institutional_flow_radar_v1\` | sentinelx | NO |
| \`spot-v4-fred-daily-v1.timer\` | \`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fred_daily_history_v1\` | root | NO |

All four checked effective unit properties had \`ProtectSystem=strict\`,
\`NoNewPrivileges=yes\`, expected \`ReadWritePaths\`, no reported
\`DropInPaths\` or extra bind paths, and unit/service entrypoint files that
match the explicit SHA256 pins in the new script.

**Important negative security evidence:** three root services have
\`cap_sys_admin\` in the effective \`CapabilityBoundingSet\`, alongside
other broad capabilities. Therefore these declared writable mount paths
are **NOT a proof** that children/root processes cannot alter other state
or create external effects. Custom Signal service also has Telegram-related
functionality by service description; the audit did not verify delivery/
dedup or reconcile its external side effects. The ETF service being in a
failed/intermittent state does not make its **active timer** inert.

Exact source-only read-only result:
- \`all_declared_writable_paths_disjoint = true\`
- \`scope_root_count = 33\` (31 research + 2 externally protected roots)
- \`root_cap_sys_admin_seen = true\`
- \`all_transitive_writers_proven_isolated = false\`
- \`root_cron_and_indirect_writers_closed = false\`
- \`external_telegram_effects_reconciled = false\`
- \`full_checkpoint_authorized = false\`
- \`s8_cutover_authorized = false\`
- \`verdict = HOLD_TRANSITIVE_WRITERS_AND_EXTERNAL_EFFECTS\`

## QA and invariants

- New 14-case hermetic unit tests verify component-wise overlap, symlink,
  missing root, unit/config/source identity drift, unreviewed drop-ins/binds,
  changed timer status, AST scope count and immutable NO-GO.
- Initial selected timer test suite: **36 PASS, 10 subtests PASS**.
- The real audit was invoked under the \`sentinelx\` unprivileged account
  from a review branch checkout, with no sudo/service changes; returned
  expected exit 4 and no production mutation.

No checkpoint operator / timer / scheduler / Source-VENV / BS / Signal Dev /
READY / Telegram / BE / Binance / LIVE / Bottrade Web change in this PR.
No paid GitHub Actions.

## Next gate

Do NOT infer from declared write paths that the extra timers may run safely
during a multi-gigabyte checkpoint. First complete the transitive process
and write-set analysis, resolve root-capability bypass possibilities and
external effect/dedup policy; validate exact active scheduler ownership and
a bounded quiescence policy in an isolated rehearsal. Only then consider
scoping down PR #1432's conservative deny-by-default guard. The old staged
checkpoint operator with the \`DO_NOT_EXECUTE\` marker is not eligible for
production use.

**P0.12B full production recovery HOLD; WATCH v1.1 deployment HOLD; L2 PARTIAL.**
