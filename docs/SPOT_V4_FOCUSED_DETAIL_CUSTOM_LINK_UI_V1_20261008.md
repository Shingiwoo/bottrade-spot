# Spot V4 Focused Detail — Custom Signal button V1

Scope: presentation-only usability fix after Custom Signal to Focused manual integration PR #1020.

## User workflow

1. Existing triggered CUSTOM_PLAN alert (e.g. NOM/SAGA) → Cek BTC Gate (sebelum entry). Remains advisory, never authorizes BUY.
2. User BUYS coin manually at broker. Confirm fill/actual entry.
3. Add Position → ACTIVE_MANUAL_POSITION, save via Start Monitoring. Do not create WATCH_ONLY if holding an actual position.
4. Open the actual coin's Focused Position Detail and click Hubungkan Custom Signal, or use row arrow action. Choose the right triggered alert and confirm SUDAH dibeli manual.
5. Link is provenance only. No position quantities/targets/prices change; BE, paper, canonical READY and live order are untouched.

## UI visibility rules

- Unlinked ACTIVE_MANUAL_POSITION: detail link button visible, row arrow visible.
- Already linked ACTIVE_MANUAL_POSITION: no duplicate link button; compact row displays CUSTOM LINKED.
- WATCH_ONLY (including BTC market sensor): no link button.
- Add Position: only a descriptive hint; link requires an existing manual position and explicit confirmation.
- No new JSON schema or Custom Plan file is required.

## Deployment

- Source main must contain feature and ops/spot_v4_focused_detail_link_web_release_v2.sh.
- Verify current presentation matches audited SHA 736a10a65528d00a512330dad4112e561caaae57 source blob parity before deploy.
- Root operator executes shell-safe preflight first; only after PASS may execute deploy; rollback helper available.
- No set -e, exit, or shell-terminating commands should be pasted into an interactive SSH terminal. The standalone helper has internal error handling.
- Web-only brief restart. Verify BTC WATCH_ONLY, NOM manual and existing Custom Signal gates; BE timers unchanged.
