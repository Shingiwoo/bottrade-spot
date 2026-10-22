# PR #1459 — FAST 15M exact-source WATCH on active S8 BS owner (2026-10-22)

Scope: L4 existing Pattern/Lane evidence, WATCH_ONLY. No new scanner, scheduler, trading authority, Telegram or BE integration.

## Audit evidence and correction of previous deployment blocker

Before this session Unified BS was running executable source release `4f2a97f940bb42dc24d4f83a6035e23aaad0db2a` using UID979 `spotv4bs` and state root `/var/lib/bottrade-spot-s8/bs`; Stage owner receipt root is its `research/spot_v4_unified_opportunity_v1` directory (uid979 mode0700). The PR #1459 corrected file did **not** exist in that active runtime: old `lane_parent_thesis_lifecycle_v1.py` SHA256 `f98b1975c1e0aeb3553f15832073bd6e5751922c5df5d7f2184433fde115dc36`, corrected `193a74c1203189c24fb4d474817a572809a7b99f625c42e4d2b2951988ddb028`.

A separate historical bridge `native_watch_active_bs_bridge_v1.py` still has release `5fa1d5ee355d768b8b19e2865023fd224c0c8c87`, old module SHA and legacy ACTIVE_ROOT under /home. **Do not activate this historical bridge under current S8 state ownership**. It was not enabled in the active service. The **currently active S8 canonical producer**, `spot_v4_strategy_matrix_shadow_v1.py`, already contains a separate exact immutable-code-aware Native WATCH slot using the same existing Stage child, with `SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN=WATCH_ONLY`. It uses the S8 app root and Stage owner under UID979 rather than the legacy bridge. No hash checks or ownership checks were disabled.

## Audit → Repair → Test → Deploy

- Audit: exact Git main `72ff0ddb728c5bdd9ee07fa121781eccffc28755` (contains PR #1459 merge at `2f4fee3de5ffc9c1623c56a113bc6f03b0b4f42e`), source tree and S8 systemd effective service verified. Existing immutable service release has source provenance gap as above.
- Repair: PR #1459 prevents embedded `native_htf.timeframes[15m]` from being treated as valid FAST evidence without independently attested `fast_15m` packet. FAST can remain PARTIAL without it. MEDIUM/SWING evidence remains independent.
- Test: copied exact Git `72ff0ddb` app source and a root-owned isolated copy of the existing venv into `/opt/bottrade-spot/releases/72ff0ddb728c5bdd9ee07fa121781eccffc28755`, 3,241 source files; root owned, group/other non-writable. In that **final release path**, **191/191** targeted S8/Pattern/Lane/Stage regression tests PASS when executed as actual service UID979 `spotv4bs`. Separately, historical bridge tests **13/13 PASS when run as root**, matching their distinct original owner contract. Tests as sentinelx alone failed owner-ID assertions, so are not admissible evidence for the UID979 runtime.
- Deploy: original Unified BS drop-in SHA256 `7843abd8c60cded31cbf2bcf1f5bd8b95593c9afd51922effcba053eab458e79` copied verbatim into root-private `/opt/bottrade-spot/rollback/l4-fast15m-pr1459-release-72ff0ddb728c5bdd9ee07fa121781eccffc28755` with rollback manifest. Its **seven old release references** alone were changed to the new exact merged SHA; one WATCH_ONLY flag was added. Drop-in after SHA256 `078b33f241dae57068ff51efa9c5e40e7a9e4d8a8b89fdeefe36aa579665f274`. systemctl daemon-reload succeeded. No timer stopped, no manual restart, no PAPER drop-in change, no LIVE/BE action.
- Effective service inspection after deploy: ExecStart and WorkingDirectory resolved to new `72ff0ddb` release and `SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN=WATCH_ONLY` was present. All three primary BS/PAPER/Macro timers remained active.

## Verify — must inspect real next natural cycle

**Pending at initial receipt:** current systemd BS process began before the drop-in update and may still be running previous executable. A deployment is not accepted until a new BS process with new executable completes a full natural scan and emits `UNIFIED_OPPORTUNITY_STAGE_RECEIPT_SIDECAR` with `native_watch_enabled=true`, and the persisted same-cycle stage diagnostics match, without changes to READY/PAPER/BE/LIVE order authority. A cycle with `checked=0` or a causal `CURRENT_GENERATION_MISSING` is not synthetic failure; report blockers and distinguish genuine candle evidence from empty emission. A skipped/failed stage process or unit failure should trigger exact drop-in rollback.

DO NOT turn on old legacy bridge or bypass trust source pins. The WEB current-generation visualization, independent forward accuracy P5, and full roadmap remain separate milestones; none need to be completed before this scoped WATCH-only source cutover.

Current verification status is limited to the code cutover; observational writer admission is governed by the reader-first addendum below.

## Reader-first rollback of WATCH opt-in — exact scope correction

A further **live Web reader audit** on 2026-10-22T01:56Z established that `/home/coin_screener_v4_0_0_rc1_1/presentation/current/spot_v4_web/native_watch_read_model.py` rejects any `schema_version` other than `1.0.0`, while the current `native_pattern_lane_watch_source_v1.py` emits `1.1.0`. The Web adapter also resolves its legacy `research_root` instead of the scoped S8 state owner path. Turning on a 1.1 WATCH producer at this stage violates **reader-before-writer** compatibility acceptance, even though PR #1459 code itself is valid.

Therefore, **before the 72ff new BS executable began a fresh cycle**, the original-owner WATCH_ONLY service environment flag was removed using an atomic drop-in replacement and `systemctl daemon-reload`. The corrected effective drop-in SHA256 is `76288af31eac51ef1fdf56a996587666fc7909a3e2f66d4df06bf9d8ee8a64a1`. This **retains the new 72ff exact-source Unified BS code**, while making the optional Native WATCH writer dormant until the Web can consume 1.1 at the exact S8 source. A root-private copy of the interim opt-in config `watch_only_before_reader_hold.conf` is retained alongside the original production rollback source.

**Final release classification**: PR #1459 **code cutover configured** on active BS owner / optional Native WATCH emission **HOLD** pending dual-schema read model and current S8 owner read-root tests. Neither 14-pattern WATCH receipts nor Web evidence should be claimed produced/visible at this moment. Continue to observe the next natural full BS cycle on new executable and independently verify timer/service health. Do not restore WATCH_ONLY until reader-first QA has passed; this is a change-specific blocker, not a request to finish the full roadmap.

## Post-switch new process verification — 2026-10-22T02:00:48Z

Independent read-only systemd + /proc check verified that the previous BS scan reached a terminal stage; the last previous-cycle `UNIFIED_OPPORTUNITY_STAGE_RECEIPT_SIDECAR` emitted `status=PASS`, `returncode=0`, `checked=5`, `receipts_appended=0`, and `native_watch_enabled=false` (the previous scan had started before cutover). At `2026-10-22T02:00:37Z` a **new** normal timer-owned BS process started (PID `1089164`) whose live /proc command-line executable and script both originate from the new exact immutable `72ff0ddb` release and whose `--app-root` still points to `/var/lib/bottrade-spot-s8/bs`. Effective WATCH_ONLY flag is OFF. This proves the new code is **actually executing**, not merely that systemd has a configured future release.

At the time of this observation the new process was still in `activating/start`, so final **completed new-cycle PASS** had not yet been observed. Do not describe the earlier Stage PASS as the new cycle. Original PAPER/Macro services and READY/BE/LIVE were not modified. Gate WATCH 1.1 emission on reader-first compatibility, not whole-roadmap completion.
