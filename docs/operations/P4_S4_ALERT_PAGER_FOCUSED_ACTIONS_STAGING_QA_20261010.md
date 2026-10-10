# P4 S4 — Compact Live Alert Pagination & Focused Action Buttons (2026-10-10)

**Status:** \`PASS_STAGING_QA / ROOT_STAGE_OPERATOR_PENDING / PRODUCTION_CUTOVER=NO\`.

**Source code SHA:** \`e57ccb9c890efd6165e9f8552bc154d92e6f27ce\`; Git branch \`fix/spot-p1-home-compact-trio-20261010\`, PR #1065 remains Draft.

**Current root-owned production baseline:** \`89243a2f9f27f6c7e86fc985bb492da0b6b53e0e\`. Must not reuse prior root-staging or cutover scripts targeting other SHAs.

## User feedback and UX implementation

The accepted screenshot shows the current Live Alert panel increasing the full row height far beyond Movers due to rendering 12 six-field cards. The user explicitly requests **same alert body font size as Market Movers**; don't use arbitrary sizing. Focused Edit/Hapus icons were too small/misaligned.

Changes are restricted to **four existing frontend files**: \`static/app.js\`, \`static/app.css\`, \`static/index.html\`, \`static/candidate.html\`. The last synchronizes the global CSS cache token between homepage and existing Candidate Workspace. No Web Python backend/BS/Sonar/READY/PAPER/BE/LIVE file changed; no new scheduler, page, DB or producer.

- A **single CSS variable** \`--ops-mover-alert-type-size\` controls mover rows and Alert labels/values identically: desktop 1440px **9px**, desktop narrow 1200px **8px**, mobile 390px **10px**. The header keeps the existing title hierarchy.
- Alerts are sorted and de-duplicated from the **existing GET** \`/api/v2/custom-signal/feed?limit=20\` as before. Display **three active alerts per page**, with Prev / Next / page label and clamped active page on refresh; all active alerts returned by existing API remain navigable and Detail remains the existing same-page modal. No infinite list/internal scroll. Banner/Telegram/authority invariants untouched.
- **Three desktop panels stretch equally**. Pagination brings Alert back within the Market Movers height at 1440/1200, while responsive tablet/mobile stack as designed. Top 10 Gainers and Losers remain all visible, with per-coin and Copy All intact.
- Focused Positions retains its two-column table. The Action \`<td>\` remains \`display:table-cell\` (not a flex table-cell). The inner \`focused-action-stack\` separates full-width Details from Edit/Hapus (and existing optional link), all 32×32px accessible controls with proper title/aria-label/focus outline. Existing edit/stop modal and receipt-validated POST handlers remain **unchanged**. Added keydown guard so button Enter/Space does not accidentally trigger the row's Details handler.
- No UI action decides BUY/READY; all server authority and manual-advisory semantics preserved.

## Staged acceptance receipts

Actual Web source \`e57ccb9...\` staged nonroot on 127.0.0.1:8898 using root-owned trusted interpreter with \`--lifespan off\` and **no restart**. Real live read-only feed plus a captured private production **GET-only Focused Positions fixture** were used because the local staging-focused-positions API returned 503 with lifespan off; fixture never sent write requests.

- **327/327** scoped P1/P4/Macro/Mover/Focused regression tests PASS (see \`regression_final.log\`).
- Browser **4/4** widths 1440/1200/768/390 PASS; alert/mover font match at **9/8/9/10px** respectively; 0 JS errors; 0 horizontal page overflow.
- Desktop 1440: Alert/Focused/Movers each **472.25px** tall. Desktop 1200: each **477.61px** tall. Thus alert does not exceed Movers.
- Read-only live feed sample **9 active alerts → 3 pages of 3**; Next moves to different rows and Prev restores previous rows. Buttons only affect UI, no POST.
- Focused Edit/Hapus rendered **32×32px** on all widths and open existing dialogs without submitting. \`td\` geometry verified \`table-cell\`.
- Movers **10 Gainers + 10 Losers** on all widths. 390px responsive: no page overflow.
- Screenshots \`after-alert-actions-1440.jpg\`, \`after-alert-actions-1200.jpg\`, \`after-alert-actions-768.jpg\`, \`after-alert-actions-390.jpg\` private on VPS.
- Browser logs and JSON: \`/mnt/spot/ext/tmp/spot-p4-alert-pager-actions-20261010/browser4.log\`, \`browser_receipt.json\`, \`regression_final.log\`. \`real_focused_get_private.json\` remains on VPS, **not** committed to public Git.

## Root-only safe staging next step

New reviewed operator script:
\`scripts/ops/p4_s4_compact_alert_pager_root_stage_20261010.sh\`
SHA256 \`4873a2b072a9a32b5bb680d86cdcdbe91a1d9e426f64d3d8f16edd51f46e0edb\`.

The script pins **baseline production \`89243a2...\`**, **new source \`e57ccb9...\`**, exactly 53 Web files and **four changed static SHA256 hashes**, unchanged Macro P1 app.py and bytecode, root ownership/ACL, FRESH/NONE health, systemd MainPID and known concurrent macro deployment locks. Copies current root-owned release into root-owned scratch, replaces only four static files, drops inherited stale prior-stage receipt, verifies parity and trusted Python import, and atomically creates the new release **without cutover, symlink modification or restart**. Bash syntax and nonroot fail-closed test PASS. **This root stage has NOT been executed.**

Operator command (only when no concurrent Web deployment):

\`\`\`bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/spot-p1-home-compact-trio-20261010/source/scripts/ops/p4_s4_compact_alert_pager_root_stage_20261010.sh /root/p4_s4_compact_alert_pager_root_stage_20261010.sh && echo "4873a2b072a9a32b5bb680d86cdcdbe91a1d9e426f64d3d8f16edd51f46e0edb  /root/p4_s4_compact_alert_pager_root_stage_20261010.sh" | sha256sum -c - && bash /root/p4_s4_compact_alert_pager_root_stage_20261010.sh --stage-only'
\`\`\`

Expected \`FINAL_STATUS=PASS_P4_S4_ROOT_STAGED_NO_CUTOVER\`, \`DEPLOYMENT=NO\`, \`SERVICE_RESTART=NO\`. If \`presentation/current\` changed, the correct behavior is BLOCKED; never edit expected SHA in the script to bypass this check.

**Remaining:** privileged operator root staging; independent exact staged-release GET/browser QA and controlled Web-only exact SHA cutover with rollback. Current production stays \`89243a2...\`, FRESH; no BS/Sonar/READY/PAPER/BE/LIVE changes, no S7 waiver.
