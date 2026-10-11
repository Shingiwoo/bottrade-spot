# P4/P8 S6 — Root-owned QA and Controlled Web-only Cutover (2026-10-11)

**FINAL_STATUS: PASS_P4_P8_S6_ROOT_RELEASE_QA / PRODUCTION_CUTOVER_PENDING_OPERATOR**

## Provenance
- Source Web reviewed exact SHA: `d664c3428b4a3a5be096d33f5d6ea4ae2ae645be`.
- Existing production/rollback: `bfe8d3f3294b5b4186daf2ec3e7660015ab85abd` (S5).
- Root-staged candidate: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/d664c3428b4a3a5be096d33f5d6ea4ae2ae645be`.
- Operator root stage receipt: `FINAL_STATUS=PASS_P4_P8_S6_ROOT_STAGED_NO_CUTOVER`; source SHA, rollback SHA, six byte hashes and no deployment match.
- Web service independently checked: `active`, PID `1414630`, `NRestarts=0`, HTTP `FRESH`, `decision_authority=NONE`; production current symlink remains S5.
- PR #1065 Draft/unmerged; no source backend, scheduler or trading mutation. Frozen S7 unwaived.

## Exact root release verification

Exactly 53 Web source files and exactly six modified frontend files relative to S5. All hashes match receipt/source:
| File | SHA256 |
|---|---|
| static/app.css | `324374f6d96848b92b30fb26df45e56b7c0a907ee177810f0fcc3dd2d6d2e52b` |
| static/app.js | `f3dc2f74e83c6ec4967cc420fa4362612cf1bda33651a82dfb0608d41559b1cb` |
| static/candidate-workspace.css | `e46d43eee90935c6baff2e4a2bc8ca339cec4981b58f5892d8df5cc4acef8d4d` |
| static/candidate-workspace.js | `b61aa0d566e2b9249d6ea340e793117085e4070708cb1265e4f86704c9fcac94` |
| static/candidate.html | `949099a944151b870a851ddfb623e3dc6ca4f38bf1c64fff1dd9c37db2865f07` |
| static/index.html | `38729ebd520a0a44176afbd781bb0f5e8b12523aa6ce551058e7fe89371bf9d2` |

- Root ownership/no group/other write, symlinks and extra ACL checks PASS.
- Existing Macro P1 Web `app.py` and `app.cpython-314.pyc` byte-identical to S5.
- Ephemeral local trusted-Python Uvicorn `127.0.0.1:8898 --lifespan off` launched from root-owned staged S6 and stopped afterward.
- HTTP GET health, home, CHIP Workspace, Live Root all PASS, six served static assets SHA256 match.
- 9/9 read-only history GET PASS for MBL, STRK, CHIP, MAGIC, KAIA, BAT, ZK, RLC, LUMIA; none claims current READY or execution.
- Actual staged browser four widths 1440/1200/768/390 PASS: existing bounded history paging, 80 event rows old→new and sequential EVENT numbering, Sonar filter, immutable technical source identity, WIB minute, T0 DATA_UNAVAILABLE, no source-fabricated READY and no global overflow/JS errors.
- Actual root Sonar modal MBL/STRK/CHIP PASS. Deterministic fixture-only checks prove MBL breakout→WAIT_RETEST, STRK FAST→WAIT_RECLAIM→plan PENDING, CHIP breakout→DIRECT_ENTRY shadow→WAIT_RETEST; these are not profitable-trade or current READY claims.
- Relevant regression prior source acceptance: 346/346 PASS; separate operator script guard tests 4/4 PASS.
- Screenshots/logs/receipts remain private at `/mnt/spot/ext/tmp/spot-p4-p8-s6-rootstage-qa-20261011/` and `/mnt/spot/ext/tmp/spot-p4-p8-timeline-s6-20261011/`. Do not upload private live payload to public Git.

## Reviewed Web-only exact-SHA cutover
- Git file: `scripts/ops/p4_p8_s6_historical_timeline_controlled_web_cutover_20261011.sh`.
- Byte-identical VPS operator copy: `/mnt/spot/ext/tmp/p4-p8-s6-controlled-web-cutover-d664c34-20261011.sh`.
- SHA256: `29e2b0bf8f485cb5fec3fd03c2101ceb767ad39fa2784e941d6344dd3012011c`.
- `--preflight` enforces root, exact active S5 and staged S6, 53/6 pinned byte parity, trusted Python, release owner/ACL, systemd configuration and no concurrent deploy locks, plus two successive FRESH/NONE health checks. No changes.
- `--deploy` rechecks preflight, saves rollback metadata under `/root`, atomically flips only `presentation/current`, restarts only Web and requires two subsequent FRESH health results; verifies six served static byte hashes, read-only Live Root and nine historical GETs, CHIP Workspace, existing BS/PAPER timers. On failure, attempts automatic rollback.
- `--rollback` restores S5 release even if the new Web health is broken; rollback release must be preserved. A brief interruption during Web restart is possible; zero downtime is not guaranteed.
- Bash syntax check PASS, non-root preflight refused (`ROOT_REQUIRED`), independent embedded root release parity test PASS and 4/4 fail-closed guard tests PASS.
- This script **has not been executed as root** during this session. SentinelX lacks root permission. Operator must check no parallel Web deploy.

### Root operator command: preflight then deploy

~~~bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/p4-p8-s6-controlled-web-cutover-d664c34-20261011.sh /root/p4-p8-s6-controlled-web-cutover-d664c34-20261011.sh && echo "29e2b0bf8f485cb5fec3fd03c2101ceb767ad39fa2784e941d6344dd3012011c  /root/p4-p8-s6-controlled-web-cutover-d664c34-20261011.sh" | sha256sum -c - && bash /root/p4-p8-s6-controlled-web-cutover-d664c34-20261011.sh --preflight && bash /root/p4-p8-s6-controlled-web-cutover-d664c34-20261011.sh --deploy'
~~~

Expected `FINAL_STATUS=PASS_P4_P8_S6_WEB_CUTOVER_PREFLIGHT_NO_MUTATION` then `FINAL_STATUS=PASS_P4_P8_S6_CONTROLLED_WEB_CUTOVER`, `TRADING_MUTATION=NO`.

Emergency rollback only if active S6:

~~~bash
sudo bash /root/p4-p8-s6-controlled-web-cutover-d664c34-20261011.sh --rollback
~~~

## Handoff

~~~text
S6_ROOT_STAGE=PASS
S6_ROOT_RELEASE_BYTE_PARITY=PASS
S6_ROOT_RELEASE_HTTP_AND_9_HISTORY=PASS
S6_ROOT_RELEASE_BROWSER_1440_1200_768_390=PASS
S6_CUTOVER_SAFETY_TESTS=4/4_PASS
S6_CONTROLLED_WEB_CUTOVER=PENDING_OPERATOR
PRODUCTION_WEB=bfe8d3f3294b5b4186daf2ec3e7660015ab85abd
S6_TRADING_MUTATION=NO
~~~

Next: take operator cutover receipt, independent running Web/browser verification, update Git canonical deployment record, then a separate bounded session for Current Manual Entry Review using existing BS/market read-model and no synthetic BUY/SL/TP.
