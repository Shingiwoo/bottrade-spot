# P4 Macro P1 — Root-owned staged release: independent QA and Web-only cutover gate

Date: 2026-10-10. Status: PASS_FINAL_ROOT_STAGE_QA; CUTOVER_NOT_EXECUTED.

## Exact identities and trust boundary

- Source code SHA: 89243a2f9f27f6c7e86fc985bb492da0b6b53e0e.
- Current production and rollback: dc44f6c469858cfd9b3bde4f53fbb198f5c7beae.
- New root-owned release: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/89243a2f9f27f6c7e86fc985bb492da0b6b53e0e.
- Interpreter: /home/coin_screener_v4_0_0_rc1_1/presentation/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c/bin/python.
- Root-stage receipt: P4_MACRO_P1_ROOT_STAGE_RECEIPT.json in that release; final status PASS_P4_MACRO_P1_ROOT_STAGED_NO_CUTOVER.
- Stage and production release trees: root:root and no group/other write or named SentinelX/default ACL. The exact 53 Web source file paths match; six existing static frontend files differ. Web app.py is identical to Macro P1 active code, hash 2163e0c1e0a38649b05a72e3876ffc4b0c976878255375ec91eca3ecd88e9b3e. The compiled app.py bytecode is unchanged, SHA256 92efefa8d9669aa8632972f3be71630f766b7b2ad9f2110a3e239c440cf142db.

## Independent root-owned release validation (not nonroot QA worktree)

On control-plane, run trusted root-owned Python with PYTHONPATH pointing to the new root-owned release, local port 8898, --lifespan off, only GET requests. No service restart or write/lifecycle operation.

- Health 200 (initial/cold 1.855 seconds); / HTML 200; /candidate HTML 200.
- Static assets index.html, app.js, app.css, candidate.html, candidate-workspace.js HTTP 200 with SHA byte parity to root-owned stage; individual warm GET 0.002–0.004 seconds.
- Nine coin history GETs: MAGIC, KAIA, BAT, ZK, RLC, PIXEL, C98, ALT and LUMIA; all HTTP 200, correct symbol and read_only, execution_effect NONE, current_ready_authority NONE. Warm history calls approximately 1.02–1.14 seconds.
- GET /api/v3/live-root HTTP 200, decision_authority NONE.
- Browser from root-owned source (not Git worktree): Macro P1 DOM negative cases PASS, homepage P1 4/4 viewports PASS, Compact Sonar P4 28/28 PASS, Step / OPEN / same-symbol Candidate Workspace P4 4/4 PASS; no JavaScript errors reported. Prior scoped source regression 323/323 PASS; ops cutover guard tests 4/4 PASS.
- Staging server closed after tests, production remains active on 127.0.0.1:8877 with health FRESH, service PID 1226170 at checkpoint.

Root-stage receipts stored privately at /mnt/spot/ext/tmp/spot-p4-macro-p1-rootstage-qa-20261010/:
rootstage_get_receipt.json, rootstage_macro_p1_browser.log, rootstage_p1_browser.log, rootstage_p4_history_browser.log, rootstage_p4_step_browser.log, cutover_nonroot_negative.log, cutover_safety_tests.log. Earlier matched before/after screenshots are in /mnt/spot/ext/tmp/spot-p4-macro-p1-merge-20261010/.

## Web-only operator cutover

Git script: scripts/ops/p4_macro_p1_controlled_web_cutover_20261010.sh
Identical vetted VPS copy: /mnt/spot/ext/tmp/spot-p4-macro-p1-web-cutover-89243a2-20261010.sh
Script SHA256: e5f16a7debd373d738a0d85755cf43ac49ed3637ac714fdf8851834dcd707eb9

Modes:
- --preflight: exact current SHA dc44, stage receipt SHA 89243a2, root ownership/ACL, 53 source files with six pinned static SHA256 hashes, same app.py and pyc, current trusted Python systemd config, no concurrent known macro/UI deployment locks, twice-FRESH/NONE production health. Does not change current or restart service.
- --deploy: same preflight, root-only backup of the previous symlink and PID, atomic current symlink switch to 89243a2, Web service restart only, two consecutive FRESH/NONE health responses, GET parity for six static assets, nine historical coins, Live Root, Candidate Workspace, timers active; automatic rollback to dc44 and Web restart if any critical check fails. The existing Macro backend file, BS, Sonar, READY, PAPER, BE, LIVE and scheduler/timers are not changed.
- --rollback: manual emergency rollback to dc44, even when new Web health is failing, with a service restart and two healthy responses. It requires current new exact source and immutable old/new release trees. If rollback health fails, operator intervention is needed.

Operator preflight command (root required; do not run concurrent Web deploy sessions):

    sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/spot-p4-macro-p1-web-cutover-89243a2-20261010.sh /root/spot-p4-macro-p1-web-cutover-89243a2-20261010.sh && echo "e5f16a7debd373d738a0d85755cf43ac49ed3637ac714fdf8851834dcd707eb9  /root/spot-p4-macro-p1-web-cutover-89243a2-20261010.sh" | sha256sum -c - && bash /root/spot-p4-macro-p1-web-cutover-89243a2-20261010.sh --preflight'

After PASS preflight and explicit Web-only exact SHA authorization, deploy command:

    sudo bash /root/spot-p4-macro-p1-web-cutover-89243a2-20261010.sh --deploy

Manual emergency rollback (if currently running 89243a2):

    sudo bash /root/spot-p4-macro-p1-web-cutover-89243a2-20261010.sh --rollback

A restart involves a brief listener interruption; automated rollback does not guarantee zero downtime. Never claim production deployment until the operator returns a cutover receipt and post-cutover evidence is independently verified. If baseline current SHA changes, stop and re-audit rather than edit preconditions. S7 remains a separate frozen/unwaived trading gate.

## Verdict

ROOT_RELEASE_VERIFIED=PASS
ROOT_RELEASE_BROWSER_QA=PASS
WEB_ONLY_CUTOVER_SCRIPT_SHELL_AND_STATIC_GUARDS=PASS
WEB_ONLY_ROOT_PREFLIGHT=PENDING_OPERATOR
WEB_ONLY_PRODUCTION_CUTOVER=NO
TRADING_MUTATION=NO
