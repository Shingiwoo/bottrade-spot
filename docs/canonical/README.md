# BOTTRADE-SPOT Canonical Documentation

Status: **CANONICAL GOVERNANCE V1**

This directory is the only normative documentation surface for active BOTTRADE-SPOT (BS) rules after G0.

Precedence:

1. deployed exact Git SHA + deployment receipt + runtime parity;
2. `docs/canonical/` contract;
3. current release record;
4. research evidence;
5. historical/archive material.

Directories and roles:

- `docs/canonical/` — normative contracts and invariants.
- `docs/canonical/sectors/` — one authority boundary per BS sector.
- `docs/research/` or legacy feature documents — evidence/hypotheses only unless explicitly promoted.
- `docs/releases/` — release/promotion/deployment evidence.
- `docs/archive/` — superseded or historical material.
- `CHANGELOG.md` — chronology only; never decision authority.

A research document, shadow module, Telegram adapter, runtime receipt, or README statement must not redefine a canonical rule.

Machine-readable companion: `docs/canonical/canonical_registry.json`.
