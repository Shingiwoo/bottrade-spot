# P3-S11 Primary-4 NEAR guard

Date: 2026-10-09. Source-only Draft PR #1060.

Root live snapshot: 76 reconciliation rows, 36 NEAR_ENTRY, 31 with missing generation_id, 0 with exact canonical Lane provenance, 0 current READY. Four Primary-4 source rows were classified NEAR_ENTRY, but this is not entry authorization.

Code commit 39878fc0b84dbb69e1a9a2ed285e6aff3fa65745: Primary-4 and Reconciliation show WATCH when the Board's canonical-generation NEAR evidence is unavailable. Quick Lens NEAR uses that same guard. No BS or PAPER changes.

Test source commit 199ff05db905bed74436b0e1efbdbe80ae3b4e60. Full pytest and browser verification pending. Historical 12 FUI/UI failures remain. No production deploy.

Verification receipt: source SHA 9025de392b4fdc778908db4cd58cf89276de116a, 2 new static tests PASS via direct Python invocation; JavaScript node syntax PASS; Git diff check PASS. Detached QA worktree cleaned.

Historical test audit on this exact SHA: 81 zero-argument legacy tests PASS, 12 FAIL, 4 require unavailable fixtures (not run). The failing legacy names are concentrated in FUI1 (2), FUI2A (1), FUI5 (1), FUI7 (3), UI1 (2), UI3 (1), UI7 (2). Tests still expect retired inline candidate-detail controls, obsolete two-column comparison or legacy root scroll; each requires behavior-level V4 replacement verification, not a blanket skip. Browser/operator acceptance and executable quote parity remain pending. Pytest full suite was not executed. No release approval.

Official Binance reference reviewed: REST /api/v3/ticker/bookTicker gives best ask and ask quantity, while /api/v3/depth provides depth; neither was added or fetched for this UI repair. Last price cannot authorize ENTRY NOW.
