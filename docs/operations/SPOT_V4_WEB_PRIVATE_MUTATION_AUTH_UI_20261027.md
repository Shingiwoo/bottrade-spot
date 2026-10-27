# Spot V4 Web Private Mutation Auth UI — 27 Oct 2026

## Scope

Presentation/Web-UI repair only. No Discovery, Strategy, READY, PAPER, Telegram, BE, Binance order, or live-order authority changes.

## Root cause

The spot_v4_web global middleware intentionally requires an authenticated private Web session for every non-GET /api/* request. Public pages exposed legitimate mutation controls, but those controls called protected APIs directly. An unauthenticated operator therefore received HTTP 401 Authentication required with no password input on the action surface.

The backend security boundary was correct. The missing piece was the public-page authentication UX.

## Affected public mutations

- Root Live Monitor:
  - arm blocker/custom alert: POST /api/v2/custom-signal/manual-event;
  - link Custom Signal to a Focused Position: POST /api/v2/custom-signal/focused-link;
  - add Focused Position: POST /api/v2/focused-positions;
  - edit Focused Position: PATCH /api/v2/focused-positions/{id};
  - stop Focused Monitoring: POST /api/v2/focused-positions/{id}/stop.
- Candidate Workspace:
  - manual alert UPSERT / EDIT / BROWSER_TRIGGER / CANCEL / DELETE through POST /api/v2/custom-signal/manual-event.

Private pages such as Observation, Performance, Account, and Research already require authentication before the page is rendered and did not have this UX gap.

## Repair

Added one shared browser helper: spot_v4_web/static/private-action-auth.js.

Behavior:

1. The original mutation is attempted normally.
2. HTTP 401 opens an in-page password dialog.
3. Password is submitted to the existing /private/login endpoint.
4. The server issues the existing signed HttpOnly session cookie.
5. After successful authentication, the original mutation is retried exactly once.
6. Cancel leaves the original mutation unauthorized and the existing action-level error handling remains in control.

Security invariants:

- password verifier remains VPS-only;
- plaintext password is not written to source, localStorage, or sessionStorage;
- password input is cleared after completion/cancel;
- existing PBKDF2 verifier, rate limiting, same-origin cookie, middleware gate, and 8-hour server-side session semantics remain unchanged;
- no auth bypass was added;
- no Binance credential/API-key behavior is involved.

Because /static/* is immutable-cached, the changed app.js and candidate-workspace.js references receive new cache-busting versions.

## Acceptance

Required checks:

- dedicated private-mutation UI regression PASS;
- existing private access/navigation regression PASS;
- JavaScript syntax checks for shared helper, root app, and Candidate Workspace PASS;
- source diff contains no READY/PAPER/BE/order changes;
- production deploy uses a new immutable Web presentation release and preserves existing service/drop-in security.

## Pre-deploy evidence

- Source base: Git main 5974a818e6f01c5a1735ffe1c1e83cdabb741fe2.
- Node syntax checks: private-action-auth.js, app.js, candidate-workspace.js PASS.
- Dedicated auth + existing private-access regression: 11/11 PASS.
- Wider Focused Position / Candidate suite on patched tree: 50 PASS, 6 FAIL.
- The same wider suite on an untouched clone of the exact same main: 45 PASS, the exact same 6 FAIL. Therefore novel failures from this repair: 0. The six pre-existing failures are stale historical UI/asset-version assertions.
- No backend authentication rule was changed.

## Production deployment

- Merged source PR: #1714.
- Exact merged Git SHA: c2081e4479759d02038043ef4a9de6a268a3bd28.
- Previous Web release: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-m37-inplace-4ae15ca3-20261027.
- Active Web release: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-private-auth-ui-c2081e44-20261027.
- VPS receipt: /home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-private-auth-ui-c2081e44-20261027-receipt.json.
- Web health after restart: PASS.
- Root page helper/version projection: PASS.
- Candidate page helper/version projection: PASS.
- Unauthenticated mutation probe before deploy: HTTP 401.
- Unauthenticated mutation probe after deploy: HTTP 401.
- Backend auth boundary changed: false.
- READY/PAPER/BE/live-order mutation: false.
- Final verdict: PASS_CONTROLLED_DEPLOY.
