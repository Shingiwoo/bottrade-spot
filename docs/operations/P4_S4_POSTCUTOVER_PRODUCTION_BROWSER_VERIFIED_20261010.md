# P4 S4 — Verified Production Web Cutover and Browser Acceptance (2026-10-10)

**FINAL_STATUS: PASS_P4_S4_PRODUCTION_POSTCUTOVER_VERIFIED.**

## Release provenance

- Application Web source Git SHA: `e57ccb9c890efd6165e9f8552bc154d92e6f27ce`.
- Previous production / rollback: `89243a2f9f27f6c7e86fc985bb492da0b6b53e0e`.
- New current root-owned release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/e57ccb9c890efd6165e9f8552bc154d92e6f27ce`.
- Root operator's cutover receipt: `FINAL_STATUS=PASS_P4_S4_CONTROLLED_WEB_CUTOVER`, `TRADING_MUTATION=NO`, rollback backup `/root/p4-s4-web-cutover-backup.rbu4YgXR`.
- Original cutover script: `scripts/ops/p4_s4_compact_alert_pager_controlled_web_cutover_20261010.sh`, SHA256 `972b5bbc3108c62d171e2b851d44499e13160d2b36d228b4f22af441ca89eeb5`.
- Git branch/PR: `fix/spot-p1-home-compact-trio-20261010`, Draft PR #1065.
- Rollback release remains available, do **not** delete it during validation. If later rolling back, use the exact S4 rollback script gated on the active source, not a previous R03/Macro P1 cutover script.

## Cutover receipt supplied by operator

```text
PASS_P4_S4_PREDEPLOY_ROOT_PARITY_53_SOURCE_4_STATIC_DELTA_APP_AND_PYC_UNCHANGED
PASS_TWO_CONSECUTIVE_OLD_FRESH_HEALTH
PASS_EXACT_SOURCE_WEB_CUTOVER_PREFLIGHT
FINAL_STATUS=PASS_P4_S4_WEB_CUTOVER_PREFLIGHT_NO_MUTATION
PASS_NEW_WEB_HEALTH_TWO_CONSECUTIVE_FRESH
PASS_NEW_RUNTIME_STATIC index.html
PASS_NEW_RUNTIME_STATIC app.js
PASS_NEW_RUNTIME_STATIC app.css
PASS_NEW_RUNTIME_STATIC candidate.html
PASS_NEW_RUNTIME_STATIC candidate-workspace.js
PASS_NEW_RUNTIME_STATIC candidate-workspace.css
PASS_NEW_RUNTIME_LIVE_ROOT_READONLY
PASS_NEW_RUNTIME_HISTORY MAGICUSDT 40
PASS_NEW_RUNTIME_HISTORY KAIAUSDT 40
PASS_NEW_RUNTIME_HISTORY BATUSDT 40
PASS_NEW_RUNTIME_HISTORY ZKUSDT 40
PASS_NEW_RUNTIME_HISTORY RLCUSDT 40
PASS_NEW_RUNTIME_HISTORY PIXELUSDT 40
PASS_NEW_RUNTIME_HISTORY C98USDT 40
PASS_NEW_RUNTIME_HISTORY ALTUSDT 40
PASS_NEW_RUNTIME_HISTORY LUMIAUSDT 40
PASS_NEW_RUNTIME_WORKSPACE_GET
FINAL_STATUS=PASS_P4_S4_CONTROLLED_WEB_CUTOVER
TRADING_MUTATION=NO
```

The one transient `curl: (7) connection refused` during the Web service restart is expected during listener transition; **two subsequent FRESH responses** and all endpoint smoke checks passed. Do not claim zero downtime.

## Independent read-only audit (VPS)

At `2026-10-10T14:59:24Z` and `2026-10-10T15:01:12Z` (UTC):
- `presentation/current` resolves to exact new `e57ccb9...` root-owned release.
- `fresh-rotation-web.service`: `active/running`, MainPID `1277392`, NRestarts `0`, trusted root-owned Python and `WorkingDirectory=presentation/current`.
- `/health`: HTTP 200, `FRESH`, `decision_authority=NONE`.
- Entire 53-file Web source closure compared to `89243a2...`: **exactly four static frontend differences** matching pinned receipt hashes; Macro P1 Web `app.py` and `app.cpython-314.pyc` identical. All release files root-owned, no group/other write, no extra SentinelX/default ACL. Rollback release still exists.
- Active source static `index.html`, `app.js`, `app.css`, `candidate.html`: GET 200 with SHA256 parity against filesystem.
- Existing custom signal GET `/api/v2/custom-signal/feed?limit=20`: 20 rows, `decision_authority=NONE`, `execution_effect=NONE`.
- Existing focused positions GET `/api/v2/focused-positions`: 1 row, `decision_authority=MANUAL_ADVISORY`, `execution_effect=NONE`.
- `spot-v4-unified-bs-v1.timer` and `spot-v4-canonical-signal-dev-paper-v1.timer` were `active`. No trading service modified.
- Web journal past 30 minutes: no matches for traceback/error/exception/failed/denied. No lingering 8898 staging listener.

## Live production browser acceptance

**Executed directly against `http://127.0.0.1:8877/`, with actual live API GET responses, no fixture substitution, intercepted non-GET methods to prevent state mutations.** Playwright verified 1440, 1200, 768, and 390 pixel widths: **4/4 PASS**, no JavaScript errors/horizontal overflow.

| Width | Alert font | Movers font | Upper-panel geometry | Alert pagination |
| --- | --- | --- | --- | --- |
| 1440 px | 9 px | 9 px | All three panels 457.52 px | 20 alert / 7 pages |
| 1200 px | 8 px | 8 px | All three panels 477.61 px | 20 alert / 7 pages |
| 768 px | 9 px | 9 px | Responsive stacking | 20 alert / 7 pages |
| 390 px | 10 px | 10 px | Responsive stacking | 20 alert / 7 pages |

- Three alerts visible per page. Next changes actual first row; Prev restores it. All 20 returned alerts navigable across seven pages (last page has two). This is only the 20-row **existing API limit**; no claim of exhaustive archived history.
- Top Movers shows all 10 Gainers + 10 Losers. Per-coin copy controls and Copy All preserved. Source unchanged.
- Focused Position Action `<td>` remains `display:table-cell`, Edit/Hapus each 32×32 px; clicking these controls opens their existing dialogs and Escape closes them. **No Edit/Hapus form submission was attempted**; server mutation handlers remain preexisting and unchanged.
- UI visual screenshot `after-alert-actions-1440.jpg` was inspected, confirming three aligned top panels, compact Alert and bottom pager, complete 10+10 mover rows, and visible Focused action buttons.

**Private evidence (retained on VPS, not pushed to Git):**
`/mnt/spot/ext/tmp/spot-p4-s4-postcutover-20261010/prod_browser.log`,
`/mnt/spot/ext/tmp/spot-p4-s4-postcutover-20261010/browser_receipt.json`,
`/mnt/spot/ext/tmp/spot-p4-s4-postcutover-20261010/after-alert-actions-{1440,1200,768,390}.jpg`.

## Final disposition

- P4 S4 UI user acceptance targets **PASS**, runtime deployed.
- No new page, engine, backend, database, scheduler or Binance order capability added; no BS/Sonar producer/READY/PAPER/BE/LIVE mutation.
- Existing unrelated **S7 strict-source gate remains frozen/unwaived**; Web-only cutover is not an S7 approval.
- PR remains Draft until its independent review/merge; **do not claim merged**.
- Any later Web deploy must treat `e57ccb9...` as baseline, not `89243a2...` / `dc44...`. Release history and rollback are preserved.
