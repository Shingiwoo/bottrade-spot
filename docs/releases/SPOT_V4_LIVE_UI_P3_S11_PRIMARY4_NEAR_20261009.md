# P3-S11 Primary-4 NEAR guard

Date: 2026-10-09. Source-only Draft PR #1060.

Root live snapshot: 76 reconciliation rows, 36 NEAR_ENTRY, 31 with missing generation_id, 0 with exact canonical Lane provenance, 0 current READY. Four Primary-4 source rows were classified NEAR_ENTRY, but this is not entry authorization.

Code commit 39878fc0b84dbb69e1a9a2ed285e6aff3fa65745: Primary-4 and Reconciliation show WATCH when the Board's canonical-generation NEAR evidence is unavailable. Quick Lens NEAR uses that same guard. No BS or PAPER changes.

Test source commit 199ff05db905bed74436b0e1efbdbe80ae3b4e60. Full pytest and browser verification pending. Historical 12 FUI/UI failures remain. No production deploy.
