# Spot V4 Live UI — P0 baseline and P1 source-only handoff (2026-10-09 WIB)

## Authority and boundaries
- Parent: BOTTRADE_SPOT_FINAL_LIVE_UI_TRADING_LANE_MASTER_PLAN_2026-10-09.md
- Runbook: BOTTRADE_SPOT_P0_P3_IMPLEMENTATION_RUNBOOK_TRADING_LANE_UI_2026-10-09.md
- Git main at inspection: `89c1f33ddfb54557c859159d33e94d76ef935e85`.
- Web runtime symlink observed: `presentation/releases/60bf3dc2e23f54352fd09861ca9d532a31e82ce1`, **not** Git main.
- Read-only loopback `GET /health`: 200; `GET /api/v3/live-root`: 200, observed 329,690–331,988 bytes and ~0.021s, sample only.
- `fresh-rotation-web.service` active; PAPER timer active; Unified BS timer named `spot-v4-unified-bs-v1.timer` (avoid similarly named nonexistent timer).
- Exact release file hashes/receipt readback and screenshots **PENDING**, no claimed runtime parity.
- UI and Web source **read-only**: no canonical READY/PAPER/BE/Telegram/LIVE changes, no new producer/timer/order call.

## P0 selector / API dependencies
| Preserved UI | HTML selector | Existing data scope |
|---|---|---|
| Market BTC/USDT.D/Market/BS/Open | `btcRefPrice`, `usdtRef`, `marketFreshnessCompact`, `bsFreshnessCompact`, `activeCount` | existing market reference and source freshness |
| Live Alerts | `customSignalRows`, `liveAlertBanner` | existing Live Alert presentation |
| Focused Positions | `focusedPositionRows`, `focusedPositionAddBtn` | existing Focused manual advisory read-model |
| Primary-4 and Watch/Reentry/Captured/Not Now | `primary4Grid`, `reconciliationGroupRows` | `candidate_reconciliation` (attention only) |
| Macro summary / event warning | `windowMacroState`, `windowMacroEventRisk`, `windowMacroFreshness` | existing read-only macro fields; P5 drawer out of scope |
| Trade Decision Board | `decisionBoardRows`, `decisionBoardStatus` | existing `ready_pending_positions`, candidates and attention |
| Market Movers | `gainerRows`, `loserRows`, `gainerCopyAll` | separate current movers with 1H/4H/24H controls |
| Rotation and Open PAPER | `rotationSourceStatus`, `rows`, `activeRows` | existing rotation pool and current economic PAPER context |

Seven original navigation routes are preserved: /, /sonar-v2, /observation, /performance, /sonar, /capital-rotation, /research.

## P1 change
- Changed existing header navigation into one semantic `details` Menu with links intact, outside click / Escape close and return focus.
- Repositioned **the same** Trade Decision Board after Primary-4 and before Market Movers. Rotation and Open PAPER remain below.
- Minimal responsive CSS and cache-version bump; all existing selector IDs preserved.
- No canonical Lane or READY policy modification. **Legacy FAST/MEDIUM/HOLD/ROTATION remain horizon filters pending P2**; do not advertise them as canonical Lane.
- Added deterministic source acceptance tests. Browser 1440/1200/768/390 and dynamic control smoke: **VISUAL_NOT_RUN** pending browser/staging. Natural READY: **NOT ASSERTED**.

## Phase gate / deployment
- P0 API/runtime inventory: PARTIAL; exact runtime file hash parity, natural API field lineage and visual inventory pending.
- P1: SOURCE_ONLY until focused test suite, keyboard/browser screenshot and reviewed PR acceptance.
- P2/P3: NOT IMPLEMENTED in this PR. Do not map `HOLD` to SWING or promote READY from historical/research rows.
- Runtime deployed: NO. Rollback: drop/revert P1 branch; production Web remains on prechange release.
- Exact next bounded task: run focused regressions on isolated exact SHA test checkout; complete desktop/mobile browser acceptance; audit canonical Lane data before P2.
