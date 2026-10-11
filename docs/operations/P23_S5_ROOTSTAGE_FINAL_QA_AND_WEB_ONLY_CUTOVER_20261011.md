# P2/P3 S5 — Root-Staged Release Independent QA & Web-Only Cutover Gate

**Tanggal:** 11 Oktober 2026 WIB / 10 Oktober 2026 UTC.
**Status:** `PASS_ROOT_STAGED_RELEASE_QA` / `PASS_CUTOVER_SCRIPT_GUARDS` / `ROOT_CUTOVER_NOT_RUN`.

## SHA dan batas kepercayaan

- **Source Web S5, exact Git commit:** `bfe8d3f3294b5b4186daf2ec3e7660015ab85abd`
- **Produksi S4, rollback target:** `e57ccb9c890efd6165e9f8552bc154d92e6f27ce`
- **Root-owned staged release S5:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/bfe8d3f3294b5b4186daf2ec3e7660015ab85abd`
- **Runtime interpreter:** `/home/coin_screener_v4_0_0_rc1_1/presentation/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c/bin/python`
- **Root staging operator receipt:** `P23_S5_ROOT_STAGE_RECEIPT.json` in S5 release reports `PASS_P23_S5_ROOT_STAGED_NO_CUTOVER`.
- The existing production was separately checked `active`, PID `1277392`, `NRestarts=0`, `FRESH`, `decision_authority=NONE`, with `presentation/current` still pointing to S4.

## Independently verified root-owned source

The 53 Web source paths are identical in shape between S4 and S5. Exactly four static files differ, and all four SHA256 values match the operator receipt and pinned source:

| Static file | SHA256 |
|---|---|
| `app.css` | `4ebe3cf9850a15ad033ba68d6e78d614b714810a3d6f895cda0a767ec48f2e46` |
| `app.js` | `dc142ccb32357c99b77f322226d34c8e3cf13fa406cd783e8e7adb2801618cdf` |
| `candidate.html` | `c02cc55b0026db99f19ab4394f140b49880163b35ce87ed93151424367f6572b` |
| `index.html` | `090baa1eff56511aeef0665da120bb377134eaca3cda8df741bf04af748337f2` |

The Web `app.py` SHA and `app.cpython-314.pyc` SHA are unchanged from production, and the release tree is owned by root with no group/other write, symlinks, SentinelX named ACL or default ACL. This is an **existing Web presentation** change, not a Macro parser, BS, Sonar producer, READY, PAPER, BE, LIVE, scheduler or trading change.

## QA from actual root-owned release

An ephemeral Uvicorn `127.0.0.1:8898` was started with trusted Python, `PYTHONPATH` resolving to the new immutable S5 release, `--lifespan off`, and no production restart. It was terminated after QA.

- GET `/health`, `/`, `/candidate?symbol=MAGICUSDT`, `/api/v3/live-root`: HTTP 200, FRESH/NONE checks PASS. First cold health ~1.78s.
- Six runtime static assets SHA256 identical to exact staged release: `index.html`, `app.js`, `app.css`, `candidate.html`, `candidate-workspace.js`, `candidate-workspace.css`.
- Retained history GET `/api/v2/candidate-workspace/{symbol}/history?source=ALL&limit=40`: MAGIC/KAIA/BAT/ZK/RLC/PIXEL/C98/ALT/LUMIA — **9/9 PASS**, read_only, `execution_effect=NONE`, `current_ready_authority=NONE`, 40 records returned in this bounded query. Warm history GETs ~1.03–1.14s each.
- Playwright browser from **root-owned** static source: **4/4 PASS** at 1440 / 1200 / 768 / 390. Six required Board columns; correct Lane and Action filters; 8 current sample rows with **NO CANONICAL PLAN**; no user-facing fictitious Entry/SL/TP, no JS errors or page overflow. At 768/390, scroll isolated to Board table. Browser used a single frozen **real live-root GET snapshot** for comparable before/after data, not synthetic UI fixture. The separate synthetic READY test checks exact matching BS+PAPER, owner/hash mismatch, stale and missing PAPER ready fail-closed.
- Source focused regression **343/343 PASS**, JavaScript syntax check PASS. New script safety guard tests **4/4 PASS**. Bash syntax PASS. Nonroot preflight **blocked as expected**. The exact root release parity verifier embedded in operator cutover script independently executed in **read-only Python**, PASS.
- QA receipts/logs: `/mnt/spot/ext/tmp/spot-p23-s5-rootstage-qa-20261011/`. Matched before and new root-stage after screenshots at `/mnt/spot/ext/tmp/spot-p23-board-s5-20261010/{before,after}-board-{1440,1200,768,390}.png`. Real market response snapshot retained only on VPS; **do not upload user/private production data to public Git**.

## Reviewed controlled Web-only cutover script

**Git:** `scripts/ops/p23_s5_six_column_board_controlled_web_cutover_20261011.sh`
**VPS byte-identical copy:** `/mnt/spot/ext/tmp/p23-s5-controlled-web-cutover-bfe8d3f-20261011.sh`
**Exact SHA256:** `aa1eb8b16a0c2679d078f2c3980c77bd9047c793361ec2e785550c5fe5aaac9c`

- `--preflight`: exact active S4 and staged S5 source SHA, immutability ownership/ACL, exact 53-file four-static manifest/app/pyc, trusted Web interpreter/systemd unit, no known simultaneous Macro/UI deploy locks, two consecutive FRESH/NONE health checks, no mutations.
- `--deploy`: repeats preflight, backs up previous source target and PID under `/root`, atomically flips only `presentation/current`, restarts only `fresh-rotation-web.service`; requires two consecutive FRESH/NONE responses, six static HTTP byte hashes, Live Root, nine history GETs, Candidate Workspace, both current timer units active, then announces PASS; on failure restores S4 release automatically.
- `--rollback`: emergency manual rollback from S5 to S4 with Web restart, **even if new Web health fails**. Requires exact source/immutable release parity. Do not delete S4 release or its rollback artifacts.
- A brief interruption may occur during Web restart. Automatic rollback **does not guarantee zero downtime**.

**Operator command** (only with no concurrent Web deployment, original S4 baseline still active):

```bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/p23-s5-controlled-web-cutover-bfe8d3f-20261011.sh /root/p23-s5-controlled-web-cutover-bfe8d3f-20261011.sh && echo "aa1eb8b16a0c2679d078f2c3980c77bd9047c793361ec2e785550c5fe5aaac9c  /root/p23-s5-controlled-web-cutover-bfe8d3f-20261011.sh" | sha256sum -c - && bash /root/p23-s5-controlled-web-cutover-bfe8d3f-20261011.sh --preflight && bash /root/p23-s5-controlled-web-cutover-bfe8d3f-20261011.sh --deploy'
```

Expected `FINAL_STATUS=PASS_P23_S5_WEB_CUTOVER_PREFLIGHT_NO_MUTATION`, followed by `FINAL_STATUS=PASS_P23_S5_CONTROLLED_WEB_CUTOVER`.

Emergency rollback, only if S5 is active:

```bash
sudo bash /root/p23-s5-controlled-web-cutover-bfe8d3f-20261011.sh --rollback
```

The operator script was **not** run as root during this independent QA and documentation session; Web production stays S4. After an operator returns a cutover receipt, verify Web runtime/browser again against production, and document completion in Git.

## Verdict

```text
P23_S5_ROOT_OPERATOR_STAGE=PASS
P23_S5_ROOT_RELEASE_53_FILES_4_STATIC_SOURCE_PARITY=PASS
P23_S5_ROOT_RELEASE_HEALTH_STATIC_AND_9_HISTORY=PASS
P23_S5_ROOT_RELEASE_BROWSER_4_WIDTHS=PASS
P23_S5_SOURCE_SCOPED_REGRESSION=343/343_PASS
P23_S5_CUTOVER_GUARD_TESTS=4/4_PASS
P23_S5_CUTOVER_PREFLIGHT_ROOT=PENDING_OPERATOR
P23_S5_CUTOVER_PRODUCTION=NO
P23_S5_CURRENT_PRODUCTION=e57ccb9c890efd6165e9f8552bc154d92e6f27ce
P23_S5_TRADING_MUTATION=NO
S7_FROZEN_WAIVER=NO
```
