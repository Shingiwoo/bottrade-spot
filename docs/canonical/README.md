# BOTTRADE-SPOT Canonical Documentation

Status: **CANONICAL GOVERNANCE V1**

This directory is the only normative documentation surface for active BOTTRADE-SPOT (BS) rules after G0.

The current first program objective is defined in:

`docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md`

That objective governs why research, observation, decision-quality and capture-efficiency work exists. It does not itself override sector authority or deployed runtime behavior.

Recommended read order:

0. `RULEBOOK_BEKUKAN_KAPABILITAS_V1_1_20261124.md` — how any change is classified and admitted (replaces the 24 Oct 2026 owner hard freeze);
1. `PRIMARY_SYSTEM_OBJECTIVE_V1.md` — what the system must achieve;
2. `SYSTEM_CONTRACT.md` — canonical BS pipeline and authority;
3. `LANE_CAPTURE_OBJECTIVES_V2.md` — current design/calibration capture semantics;
4. `SECTOR_REGISTRY.md` / `GLOBAL_INVARIANTS.md` — ownership and invariants;
5. `CHANGE_CONTROL.md` — how research may become canonical.

The change-classification rulebook is normative for **how** a change may enter the system (Kelas A/B/C/D, evidence delta, rollback, unfreeze ticket). It does not redefine module authority; `SYSTEM_CONTRACT.md` and the sector documents remain the only authority surface.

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
