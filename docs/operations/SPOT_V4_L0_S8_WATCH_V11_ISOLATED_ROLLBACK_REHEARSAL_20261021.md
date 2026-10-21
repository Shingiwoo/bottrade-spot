# L0/S8 — WATCH v1.1 isolated rollback rehearsal (synthetic only)

Date: 2026-10-21 (WIB). Project: BOTTRADE-SPOT, existing Unified BS native WATCH / S8 owner. Change ID: SPOT_V4_L0_S8_WATCH_V11_ISOLATED_ROLLBACK_REHEARSAL_V1.

## Scope and verdict

**PASS_ISOLATED_FIXTURE_RESTORE_ONLY. Production rollback: NOT TESTED. Production cutover: HOLD.**

This implements a temporary-fixture-only rehearsal of the recovery concerns documented in [preapproval OS and rollback inventory](SPOT_V4_L0_S8_WATCH_V11_PREAPPROVAL_OS_AND_ROLLBACK_INVENTORY_20261021.md). It does **not** authorize the proposed WATCH v1.1 source-only release, Python venv installation, systemd changes, native ledger migration, reader cutover, READY/PAPER/BE/LIVE changes, or Binance order activity. Existing WATCH schema 1.0.0 and Bottrade Web remain production owners. Webanalisa port 8866 must remain disabled.

Code:
- \`scripts/ops/spot_v4_l0_s8_watch_v11_isolated_rollback_rehearsal_v1.py\`
- \`tests/test_spot_v4_l0_s8_watch_v11_isolated_rollback_rehearsal_v1.py\`

Run in a throwaway *nonprivileged* checkout:

\`\`\`bash
python3 -m unittest discover -s tests -p test_spot_v4_l0_s8_watch_v11_isolated_rollback_rehearsal_v1.py -v
python3 scripts/ops/spot_v4_l0_s8_watch_v11_isolated_rollback_rehearsal_v1.py
\`\`\`

### Positives verified

The script exclusively allocates a new private (\`0700\`) temporary fixture, creates four synthetic entries (service fragment, timer fragment, release pointer, WATCH v1.0-style JSONL), then requires a simulated drained owner, hashes and archives every entry into a snapshot manifest, simulates a candidate pointer and service change, and restores the original files. The original JSONL remains byte-identical. Hashes/modes are inspected before and after; the fixture is deleted on exit. It never invokes \`systemctl\`, \`sudo\`, \`pip\`, external network, credentials or real release paths.

### Negative controls verified

The regression suite rejects unsafe source paths, symlinked backup roots, snapshot tampering, manifest epoch mismatch, receipt hash/duplicate/schema corruption, missing owner drain, repeat checkpoint overwrite, external side effects, and post-snapshot ledger appends. **Most importantly, an unreconciled append blocks restore before any service pointer is restored or ledger overwritten.** The fixture hash is not a cryptographic signature of the real production ledger. This is NOT a tested transactional restore of the current root-owned ledger or service.

### Remaining blockers — explicitly unchanged

1. Actual synchronized capture of all writer-owned native WATCH/Unified BS mutable state at a verified quiescent boundary, along with systemd fragment/drop-in bytes, ownership/modes and exact release/bridge/reader pointers.
2. Real isolated restore of a coherent snapshot with external writes, append-only events, Telegram/dedup identities and concurrent writer/epoch reconciliation. No state truncation, replay or double emission.
3. Nonroot writer isolation and reviewed AF_UNIX-only public market-data broker: current production writer still has \`User=root\`, \`PrivateNetwork=no\`, unrestricted IP egress and unrestricted address families.
4. Separate scoped root approval for immutable source admission; independent new venv/ELF trust; native Web 8877 dual-reader support before any WATCH v1.1 writer cutover.

The simulation result must never be imported into a production approval gate as \`rollback_restoration_tested=true\`. All source-only QA is no-touch; source merge is not deployment.

## Acceptance

At initial non-root VPS trial: 13/13 isolated regression tests PASS using Python stdlib \`unittest\`; standalone fixture runner PASS. Original preapproval gate (#1418) and its 17 negative tests remain the source of truth for production HOLD. Full local governance/documentation-sync and affected baseline suite should be checked on exact Git PR SHA before merge, without paid GitHub Actions. No root privilege was used.
