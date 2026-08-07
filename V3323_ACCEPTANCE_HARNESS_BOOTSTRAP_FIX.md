# v3.3.23 Acceptance Harness Bootstrap Fix

## Root cause

Direct execution with:

`python scripts/replay_discovery_sweep_v3322.py`

sets `sys.path[0]` to the `scripts` directory. The package root was not
inserted explicitly, so `import screener_v33` failed even though the shell
wrapper had changed directory to the repository root.

## Fix

- The sweep inserts `Path(__file__).resolve().parents[1]` into `sys.path`
  before importing `screener_v33`.
- The shell wrapper exports the package root through `PYTHONPATH` as a
  second layer of protection.
- Both the legacy v3322 command and the new v3323 command are fixed.
- A subprocess test executes the script from an unrelated temporary
  directory with `PYTHONPATH` removed.
- Missing validator artifacts remain fail-closed.

## Scope

No change to screening, strategy scoring, trigger logic, entry zones,
invalidation, targets, replay outcomes, phase classification, or gating.
