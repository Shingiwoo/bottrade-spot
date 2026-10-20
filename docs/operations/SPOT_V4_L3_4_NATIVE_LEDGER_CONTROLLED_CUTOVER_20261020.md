# L3.4 — Native Ledger controlled production cutover (2026-10-20)

**Scope:** Existing Unified BS Native Pattern/Lane research ledger only. This is an operational release receipt, not a change to Strategy Matrix, P0–P5 trading gates, Binance market-data requests, READY, PAPER, BE or LIVE.

## Provenance

- Baseline Git `main`: `5d0892ab043fb2e5485acd7a6111ecd9aa391034` (PR #1337 merged; L3.3 functional rollback source).
- Original production bridge SHA-256: `12301a2d5722124d49b9712ef9c1122454f34277e45af4939c76a53402f9f23b`.
- New production bridge SHA-256: `72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542`.
- Pinned primary immutable release: `/opt/bottrade-spot/releases/ae933d84a15888a24151c02f83310042b1e15a3d` (candidate writer `0f02b1b9fa3f5fa00a173e72194988477bac4b4ec1e49723daa2759aa7a9f7b7`, archive helper `e12dfe7c2de257e07cdfaff0282151475a600b7f50a81be209b91f2a5c2c2f1c`).
- Independently tested functional archive-aware rollback is preserved: `/opt/bottrade-spot/releases/l3-native-functional-rollback-8c6d056321674f16`. **Production failover was not deliberately triggered**. Never restore the legacy active-only writer after the first archive.

## Controlled procedure and evidence

An initial attempt was **fail-closed before mutation** because the Unified BS oneshot was still in `activating` state when `systemctl is-active` returned non-success. The safety script was corrected to wait for `ActiveState=inactive` and `MainPID=0`, not merely a non-success `is-active` exit.

The second attempt paused **only** `spot-v4-unified-bs-v1.timer`, waited until the existing oneshot was fully idle, protected the original root-owned bridge and signed Native/Stage receipts, atomically replaced the bridge, reverified exact pinned source, and reenabled the same timer. Signal Dev timer was not paused. No direct Native producer call or synthetic production receipt was made.

- Cutover: **2026-10-20 08:56:06 UTC** (15:56:06 WIB), **PASS**.
- Root-protected backup/event receipt: `/mnt/spot/research/ops_audit_receipts/root/l3_4_cutover_20261020T085436Z`.
- Root-protected acceptance JSON: `/mnt/spot/research/ops_audit_receipts/root/l3_4_native_acceptance_20261020.json`, observed **09:01:37 UTC**.
- Pre-cutover: 287 signed receipts, 7,976,305 bytes, SHA-256 `431900396d192f202700d181fddbcffe8cd47cbbf1f7b6d32bdef43427bf7893`, zero archives.
- Natural first post-cutover cycle: 4 new signed receipts; owner diagnostic `PASS_RESEARCH_STAGE_RECEIPT_CYCLE`, at 08:56:47 UTC; `native_watch_checked=5`, `native_watch_appended=4`, `decision_authority=NONE`, `execution_effect=NONE`.
- Second natural cycle: 5 further signed receipts, at 09:00:45 UTC.
- **Observed signed total: 296 = 287 archived + 9 active**, 1 archive, `pending_split=false`, signed/deduplicated archive-aware preflight PASS.
- First archive SHA-256 is **identical** to the 287-receipt original (`431900396d...`): no lost/re-signed historical bytes.
- Stage ledger: 83 receipt lines at audit; Unified BS service latest result `success`. Unified BS and Signal Dev timers were both `active`.
- All newly inspected Native receipts report `decision_authority=NONE`, `execution_effect=NONE`, and no READY/PAPER/BE/LIVE mutation.

## Verdict and open gates

**L3.4 Native ledger operational acceptance: PASS.** The original writer, not a manual replay, produced natural post-rotation signed receipts. Release provenance, archive-integrity, Stage continuity and active timers were verified.

**Global cross-sector closure: WEB_CHECK_OPEN.** The Web UI's live read model was *not independently verified during this session*; earlier `FRESH` observations do not substitute for a current health check. No post-archive production failover was intentionally induced; independent functional rollback was tested at L3.3 on copied original data (278/278 tests). The Unified Attention Sonar sidecar showed an unrelated 15s timeout with `FAIL_OPEN` and should be reviewed separately.

**Do not extrapolate** the L3 ledger success to a promotion of P1 S3/S4, P2 entry/SL, P3 expected move, R0–R3 lifecycle, or LIVE trading. No new trade authority or external Binance requests were introduced by this cutover. If a later Native writer error occurs, use the pinned archive-aware functional rollback at a service-idle switch; never downgrade to the original active-only reader once archives exist.
