# BOTTRADE-SPOT — R1 PR #1202 Web Production Cutover Receipt (2026-10-15)

**Status:** `DONE_DEPLOYED_AND_VERIFIED_R1_WEB_ONLY` (production loopback/API verification; full Stage/Pattern functional goal NOT achieved).
**Operator authority:** `docs/canonical/SINGLE_OPERATOR_QA_RELEASE_POLICY_V1_20261015.md`; standing single-operator Web-only release authorization. No external review/second approval. No change to exchange LIVE permission.
**Merge:** [PR #1202](https://github.com/Shingiwoo/bottrade-spot/pull/1202) merged to main SHA `8ff31dd401d6570e2394639492c955c27ceff5a3`.
**Deployed source package SHA:** `0ad125fbcaec87fc3f3d10a34e18ca2c2b55c8d7` (exact original PR head; source components unchanged by merge).
**Host:** `control-plane` / `vmi3305168`. **Web service:** `fresh-rotation-web.service`, localhost `127.0.0.1:8877`.

## Source and safe cutover

- Pre-cutover served `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/cee42cc16e7e41e54b0a9df23cf5c53f38c09354` (rollback target).
- Candidate release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/0ad125fbcaec87fc3f3d10a34e18ca2c2b55c8d7`.
- Preflight independently rerun as root by SentinelX: **53/53** Web source files SHA256 byte parity against exact Git checkout, including normal imports and static assets; root-owned, no non-root group/other write mode. Web service initially `ActiveState=active`, PID `1495469`; API current `canonical_signal_effect=NONE`.
- Earlier bounded QA previously reported 53/53 Web regression PASS; current active-session targeted test rerun **28/28 PASS** (K1/K2 candidate reconciliation, Web evidence API, filter cohort and Sonar evidence tests). Repo governance/docs sync on single-operator policy main SHA `af7a7bb80c25d56a83c541a89603f31b642cac9d`: PASS. No paid GitHub Actions.
- Root controlled cutover atomically replaced `presentation/current` symlink, restarted **Web service only**, verified actual PID's `/proc/PID/cwd` equals selected immutable release, and tested `/`, `/candidate`, `/api/v3/live-root` HTTP 200. Automatic old-source rollback would have run on smoke failure.
- **Post-switch** service PID `3812435`, cwd matches `releases/0ad125fb...`. API reconciliation `71` rows, **67 exact BS First Seen**, **0** unexpected canonical READY, **0** untrusted Stage, **0** untrusted Pattern. No source or runtime trading state mutation. Stage/Pattern `UNAVAILABLE_SOURCE_NOT_PUBLISHED` is **correct**, not a completed producer pipeline.

## Explicit scope / pending product completion

This R1 release only delivers source-authentic First Seen / honest missing Stage/Pattern labels / verified canonical Lane in existing Web cards. It does **not** implement or approve the P1 native 8-Stage, 14-Pattern, three-Lane full producer or trading decisions. Existing PR #1203 WAL read-only history improvements remain unmerged/undeployed at this receipt; do not conflate their deployment with this release.

No browser screenshot/four-viewport visual test was run; HTML/CSS were **identical** to previous release, so the missing binary is not a gate under the new single-operator R1 policy. Runtime smoke was from local loopback; public-facing URL verification remains separate if needed.

## Guardrails

Legacy Unified BS, S8 PAPER, Telegram, BE and LIVE were neither restarted nor modified. No Binance/account API keys, Telegram credentials, tokens, private keys, secret environment file, or `.env` values were accessed. R1 rollback: root atomically restore the old symlink and restart only `fresh-rotation-web.service`, then verify its health. Root is now available via `sentinel_script_run(sudo=true)`, so no owner terminal operation is required for this release.

**FINAL:** `R1_WEB_FIRST_SEEN_DEPLOYED`; `FULL_3_OBJECTIVE_UI_NOT_DONE`, Stage/Pattern producer remains an honest separate requirement.
