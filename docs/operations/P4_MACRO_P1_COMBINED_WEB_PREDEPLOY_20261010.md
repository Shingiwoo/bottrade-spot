# P1/P4 + Macro P1 — Combined Web Predeploy Acceptance (2026-10-10)

**STATUS: PASS_STAGING_QA / ROOT_STAGE_PENDING / NO_PRODUCTION_CUTOVER**

**Exact reviewed Web code source:** 89243a2f9f27f6c7e86fc985bb492da0b6b53e0e

**Root-owned production baseline:** dc44f6c469858cfd9b3bde4f53fbb198f5c7beae

## Root trust

The root operator reported PASS_MACRO_P1_DC44_ROOT_TRUST_HARDENED_NO_CUTOVER. An independent read-only VPS audit confirmed all 62 release nodes root:root, no named SentinelX/default ACL, no group/other-write permission, active unchanged Web service PID 1226170 and FRESH health with decision_authority=NONE. No service restart or code mutation.

## Combined sources

The existing P1/P4 UI and Macro Health presentation are retained. The Macro P1 update, verified against its deployed manifest, adds event/reaction state, pending reaction and post-actual BTC path review. The final Web app.py is byte-for-byte identical to the production Macro P1 Web app.py; current macro backend parser and timers remain untouched.

The 53 Web source paths are identical to the current active release. Exactly SIX pre-existing Web static files differ: index.html, app.js, app.css, candidate.html, candidate-workspace.js, candidate-workspace.css. Existing Python bytecode remains pinned to the active app.py. No BS, Sonar producer, READY, PAPER, BE, LIVE, database or scheduler changes.

## QA evidence

- Expanded relevant Web Python tests: **323/323 PASS**
- Macro P1 event/reaction/path review browser negative cases: PASS
- P1 Homepage equal-height three panels and 10+10 movers/copy: **4/4 viewport PASS**
- P4 Compact History seven coins by four widths, modal and pagination: **28/28 PASS**
- P4 four Priority cards, Step evidence, OPEN modal and same-symbol Detail: **4/4 viewport PASS**
- JS errors: 0 in these checks
- Four matched before/after screenshot pairs from current Macro P1 production and final staging source: 1440, 1200, 768, 390 px, visually reviewed
- Actual live market and historical journals used without triggering any POST/order operation
- Exact 53-file closure and six SHA256 static deltas: PASS; matching current Macro P1 app.py and pinned bytecode: PASS
- Root stage script shell syntax and nonroot fail-closed: PASS

Private evidence VPS: /mnt/spot/ext/tmp/spot-p4-macro-p1-merge-20261010/
Source hash manifest: prestage_source_manifest.json
Regression: regression_v2.log
Browser: qa_macro_p1.log, p1_browser.log, p4_compact_browser.log, p4_step_browser.log
Before/after: before-four-card-*.jpg, after-four-card-*.jpg

## Exact operator-only root stage (NO CUTOVER)

Git source: scripts/ops/p4_macro_p1_stage_exact_web_release_20261010.sh
Operator copy: /mnt/spot/ext/tmp/spot-p4-macro-p1-stage-89243a2.sh
Script SHA256: 7d994e673c996e515c76b609680bc12456fc83326a1c8bad8640984ca3d23b63

Script requires root and explicit --stage-only, exact current release dc44, root trust and no named ACL, two known Macro deploy locks, FRESH/NONE health, six SHA256-pinned Web changes, unchanged Macro P1 app.py and pinned bytecode. It copies current release into root-owned temporary directory, replaces only six static assets, removes stale R03 receipt, clears ACL, checks source and trust, imports with root-owned trusted Python, and atomically creates NEW release directory only. It **does not alter production current link or restart Web**, nor change any trading engine.

Operator command is to be given only after verifying current baseline and hash again. Expected final output: FINAL_STATUS=PASS_P4_MACRO_P1_ROOT_STAGED_NO_CUTOVER and DEPLOYMENT=NO. Not yet executed.

## Remaining gates

1. Pause concurrent Web cutovers; block on any changed current SHA.
2. Operator stages reviewed source as root; return receipt.
3. Independently audit new root-owned release and perform root-stage browser + GET health, performance and rollback preflight.
4. Separate exact-SHA Web-only cutover permission and controlled rollback procedure required; never silently promote ready status. Frozen S7 unchanged.

**PRODUCTION CUTOVER=NO; ROOT STAGE=PENDING.**
