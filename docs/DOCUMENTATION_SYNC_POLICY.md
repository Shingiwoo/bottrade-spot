# Documentation Sync Policy

Status: **CANONICAL GOVERNANCE ALIGNED**
Version: **2.0**

## Purpose

Documentation is part of the change transaction, but authority must not be duplicated.

After G0:

- normative trading semantics live only in `docs/canonical/`;
- `README.md` is navigation/current mode;
- `docs/ARCHITECTURE.md` is topology only;
- `RELEASE_MANIFEST.md` is operational/release state only;
- `CHANGELOG.md` is chronology only;
- research documents are evidence, not authority.

## Mechanical gates

Two PR checks work together:

1. `Documentation Sync` — material repository changes require chronology and deployment/presentation records where applicable.
2. `Canonical Governance` — validates sector ownership, dependencies, contract versions, global invariants, PR impact declaration, and canonical-doc updates for canonical behavior changes.

A PASS from one does not bypass the other.

## Canonical behavior changes

If `CANONICAL_BEHAVIOR_CHANGE: YES`:

- the owning `docs/canonical/sectors/*.md` or relevant system/data/invariant contract must change in the same PR;
- `RELEASE_MANIFEST.md` must record the release-state transition;
- replaced rule and retired components must be declared;
- semantic contract version before/after must be declared;
- affected downstream sectors must be tested.

Do **not** update README/Architecture merely to restate the same rule.

## Research-only changes

Research/shadow changes may update their research document + changelog while declaring `CANONICAL_BEHAVIOR_CHANGE: NO`. They must not edit canonical sector semantics unless a promotion is actually being proposed.

## Runtime changes

Runtime-affecting changes require exact reviewed SHA, deployment receipt, runtime parity and rollback target. Git HEAD alone is not deployment evidence.

## Safety

Live-order, crypto-only, research-vs-READY and BS→BE boundaries are canonical global invariants and are enforced by the governance registry/checker.

## Local checks

```bash
python scripts/check_documentation_sync_v1.py --base <base> --head <head>
python ops/governance/check_canonical_governance_v1 --base <base> --head <head>
```

PR execution additionally validates the PR change manifest.
