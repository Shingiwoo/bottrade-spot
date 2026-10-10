# P4 S4 — Final root release QA and Web-only cutover (2026-10-10)

**Predeployment verdict:** PASS_ROOT_STAGED_QA / WEB_ONLY_CUTOVER_PENDING_OPERATOR.

## Exact identities

- Reviewed frontend source SHA: `e57ccb9c890efd6165e9f8552bc154d92e6f27ce`.
- Production / automatic rollback release: `89243a2f9f27f6c7e86fc985bb492da0b6b53e0e`.
- New root-owned stage: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/e57ccb9c890efd6165e9f8552bc154d92e6f27ce`.
- Root-stage receipt `P4_S4_ROOT_STAGE_RECEIPT.json` confirms `PASS_P4_S4_ROOT_STAGED_NO_CUTOVER`.
- Trusted Web interpreter: `/home/coin_screener_v4_0_0_rc1_1/presentation/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c/bin/python`.
- Current active service uses `presentation/current` as working directory and trusted interpreter; unchanged in this QA.
- Old and new release 53 matching Web source paths; exactly FOUR static assets changed: app.js, app.css, index.html, candidate.html. Macro P1 `app.py` and bytecode identical. Root ownership, no group/other-write, no named SentinelX/default ACL.
- `/health` FRESH, decision_authority NONE on old production before cutover. No BS/Sonar/READY/PAPER/BE/LIVE changes.

## QA against **actual root-owned** new release (not Git worktree)

A local-only 127.0.0.1:8898 Uvicorn was started with `--lifespan off`, `PYTHONPATH` set directly to new root-owned release, trusted Python, GET only, stopped by shell trap. Evidence: `/mnt/spot/ext/tmp/spot-p4-s4-rootstage-qa-20261010/`.

- Home / and Candidate Workspace route HTTP 200; /health 200 (cold ~1.74s), Live Root 200 and no decision authority.
- Four static asset GET responses SHA256 match new root release.
- Nine historical coin GET responses PASS: MAGIC, KAIA, BAT, ZK, RLC, PIXEL, C98, ALT, LUMIA. All 200, read_only and execution_effect NONE, current_ready_authority NONE.
- Root-release browser widths **1440, 1200, 768, 390: 4/4 PASS**, exact Alert=Movers fonts 9,8,9,10px, 3 active alert items/page, Next/Prev navigation, all 20 Movers visible, 32x32px Focused Edit/Hapus open dialogs, no JS error and no horizontal page overflow. Desktop three panel heights equal: 472.25px at 1440, 477.61px at 1200.
- Root-stage browser reuses read-only live Focused Position GET fixture because lifespan-off sandbox focused endpoint 503; **no Edit/Hapus POST**.
- Source scoped regression **327/327 PASS**. New cutover script **4/4 static guard tests PASS**. Script root-only preflight inner code checked independently against the two root-owned releases with exact 53-file/4-asset/app/pyc parity PASS; shell syntax PASS and non-root --preflight refusal PASS.
- Staging server stopped after tests. The only service restart contemplated is during separately run Web cutover.

## Controlled Web-only cutover operator procedure

Git script: `scripts/ops/p4_s4_compact_alert_pager_controlled_web_cutover_20261010.sh`.
Exact VPS operator copy: `/mnt/spot/ext/tmp/spot-p4-s4-web-cutover-e57ccb9-20261010.sh`.
SHA256: `972b5bbc3108c62d171e2b851d44499e13160d2b36d228b4f22af441ca89eeb5`.

Strict `--preflight` mode: reject changed baseline/changed unit/unsafe source; require current production `89243a2...` and new release `e57ccb9...` root-owned and ACL clean; check 53-file/4-static exact SHA receipt, unchanged Macro P1 app/pyc; twice-consecutive FRESH/NONE health; acquire known Macro P1/Macro Health/P4 staging/cutover locks. No mutation.

`--deploy`: repeats preflight, saves root-only backup of prior target/PID, atomically switches `presentation/current`, restarts ONLY `fresh-rotation-web.service`, requires two FRESH/NONE health checks, six static GET hashes, Live Root and nine history GETs plus MAGIC Workspace; verifies two existing trading timers remain active without changing them; automatic rollback to `89243a2...` + Web restart on post-flip critical failures.

`--rollback`: manual emergency rollback to `89243a2...` if new Web unhealthy; two health passes after restart required. Automation does not guarantee zero downtime; root script prints rollback receipt even if old health fails.

Only perform this operation after ensuring no other concurrent Web deploy session:

```bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/spot-p4-s4-web-cutover-e57ccb9-20261010.sh /root/spot-p4-s4-web-cutover-e57ccb9-20261010.sh && echo "972b5bbc3108c62d171e2b851d44499e13160d2b36d228b4f22af441ca89eeb5  /root/spot-p4-s4-web-cutover-e57ccb9-20261010.sh" | sha256sum -c - && bash /root/spot-p4-s4-web-cutover-e57ccb9-20261010.sh --preflight && bash /root/spot-p4-s4-web-cutover-e57ccb9-20261010.sh --deploy'
```

Expected success: `FINAL_STATUS=PASS_P4_S4_WEB_CUTOVER_PREFLIGHT_NO_MUTATION`, then `FINAL_STATUS=PASS_P4_S4_CONTROLLED_WEB_CUTOVER`. **These commands have NOT been executed during this session.** Keep operator output as authoritative receipt, then independently verify production state and browser.

If **new release active** and manual rollback needed:

```bash
sudo bash /root/spot-p4-s4-web-cutover-e57ccb9-20261010.sh --rollback
```

Never reuse scripts pinned to `dc44` or prior `89243a2` cutover. If active SHA changes, stop rather than bypass.

**Current terminal checkpoint:**
```text
SOURCE_SHA=e57ccb9c890efd6165e9f8552bc154d92e6f27ce
ROOT_STAGE_RECEIPT=PASS
ROOT_STAGE_HTTP_AND_9_COIN_GET=PASS
ROOT_STAGE_BROWSER_4_VIEWPORT=PASS
SCOPED_PYTHON_TESTS=327/327_PASS
CUTOVER_SAFETY_TESTS=4/4_PASS
ROOT_PREDEPLOY_PARITY=PASS
PRODUCTION_REMAINS=89243a2f9f27f6c7e86fc985bb492da0b6b53e0e
WEB_ONLY_CUTOVER=NO
FROZEN_S7_WAIVER=NO
BS_READY_PAPER_BE_LIVE_MUTATIONS=NO
```
