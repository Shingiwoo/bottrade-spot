# Web UI private pages, global navigation, and domain routing — 21 Oct 2026

**Change scope:** presentation server (`spot_v4_web`) only. The unified BS signal/PAPER/Telegram/BE/LIVE decision pipeline is unchanged.

## Goal lock

- **Problem:** ten standalone HTML views contained divergent navigation. Observation, Performance, Account and Research were directly accessible and advertised in public menus. Public indexing prevention and external-domain publication were not established.
- **Target:** keep public views accessible at `https://bot.frexcore.com`, hide four private pages from all shared menus, require one VPS-rotatable password for their direct routes and dedicated APIs, and deliver search-engine no-index instructions on every response.
- **Allowed scope:** `spot_v4_web/app.py`, `spot_v4_web/web_access.py`, focused unit tests and this runbook.
- **Non-goals:** new trading decision owner, modifying BS signals, new daemon/scheduler, changing Binance exchange execution, redesigning all individual page content, automatically changing DNS without identifying the authoritative Cloudflare zone.
- **Rollback:** revert the presentation-only Git commit and deploy the previous signed release; private verifier file may remain untouched.

## Current architecture and publication

VPS `vmi3305168` uses `fresh-rotation-web.service`, whose trusted runtime override serves the FastAPI app on **127.0.0.1:8877**. The source is `spot_v4_web.app:app`, but the running import lives under the release symlink:

`/home/coin_screener_v4_0_0_rc1_1/presentation/current`

The checkout `/home/bottrade-spot-sync` is **not** the current production release and must not be copied directly over it. A Cloudflare Tunnel connector `cloudflared-svpsa.service` exists, but the available Cloudflare integration returned **zero managed DNS zones**; this session cannot safely claim that the hostname routes to port 8877.

In the **authoritative** Cloudflare account for `frexcore.com`, configure the existing tunnel's Published Application route:

- Hostname: `bot.frexcore.com`
- Service URL: `http://127.0.0.1:8877`
- Force HTTPS at the edge.
- If a conflicting DNS record already exists, review/replace it in that authoritative account; don't point an A record directly at the VPS or expose port 8877.
- For HTTPS use the default `BS_WEB_SECURE_COOKIES=1` (do not disable in production).

Cloudflare reference: https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/routing-to-tunnel/

## Visible navigation

Server renders one authoritative menu from `web_access.PUBLIC_NAV` on all **10** HTML views, with the same order:

`Live Monitor / Candidate / SonarV2 / Sonar / Capital Rotation / Macro BTC`.

`Observation / Performance / Account / Research` never appear in that menu. Existing per-page dashboards and handlers remain unchanged. `/live-v2` is treated as the SonarV2 alias. Static `*.html` URLs are denied to prevent bypassing server-side menu rendering.

## Authentication and password rotation

Dedicated private HTML routes:

`/observation`, `/performance`, `/account`, `/research`.

Dedicated private API prefixes:

`/api/v2/observation`, `/api/v2/performance`, `/api/v2/account`, `/api/v2/research`, `/api/research`.

All `/api/` write methods additionally require authentication before Internet exposure, including manual focused-position and custom-signal actions. Unauthenticated requests return a login redirect for pages and HTTP 401 for JSON/static resources. This keeps public dashboards **viewable** while preventing unauthenticated API mutations. Shared `/api/latest` stays available to preserve the public Live Monitor; it may contain aggregate figures also reflected in private dashboards. If these *data fields themselves* must be confidential, a separate compatibility-reviewed public snapshot projection is required before publication.

The password is **never** committed to Git or passed in a shell argument. On a trusted production release, run interactively on VPS:

```bash
sudo install -d -o root -g root -m 700 /etc/bottrade-spot
sudo python3 /home/coin_screener_v4_0_0_rc1_1/presentation/current/spot_v4_web/web_access.py set-password --file /etc/bottrade-spot/web-private-auth.json
sudo systemctl restart fresh-rotation-web.service
```

The CLI prompts twice without echo. It stores PBKDF2-HMAC-SHA256 verifier with a random salt and new random signing key; file mode `0600`. The FastAPI server's configured default path is `/etc/bottrade-spot/web-private-auth.json`. If the service is changed to a non-root user, explicitly grant that exact service account a safe read-only ACL for this single file (do not loosen permissions to world-readable). Do not paste the password into ChatGPT. Running the same command rotates the password and immediately invalidates previously issued sessions.

Sessions use signed, HttpOnly, Secure, SameSite=Strict cookies with eight-hour expiry. Five failed attempts from one origin over 15 minutes trigger a temporary lockout. If the verifier file is missing or unreadable, **all four pages fail closed**. Password login is at `/private/login` and is not advertised in public menus.

## Search indexing

- `X-Robots-Tag: noindex, nofollow, noarchive, nosnippet` on presentation routes, APIs and assets.
- HTML `<meta name="robots" content="noindex,nofollow,noarchive,nosnippet">`.
- `GET /robots.txt` serves `User-agent: *\nDisallow: /`.
- Private responses and private login pages set `Cache-Control: no-store, private`.

Robots directives are **not** a confidentiality or access-control boundary. Private routes are enforced independently in FastAPI. Search engines may need time to drop any previously indexed URLs.

## Acceptance and deployment gates

1. Check current `main` SHA and this PR; review source diff. Run locally using the same **exact source SHA**: `python -m pytest -q tests/test_spot_v4_web_private_access_navigation_v1.py`. Run the relevant existing Web UI smoke/regression tests on the trusted VPS environment; no paid GitHub Actions.
2. Stage that exact SHA into a **new trusted presentation release**, preserving existing signed staging/build procedure; do not copy a stale checkout into `presentation/current`.
3. With no verifier, confirm each private page redirects and each private API returns 401; public pages and `/health` still work.
4. Set the password interactively and verify authenticated private views and APIs, then rotate it and confirm the previous session is rejected.
5. Verify same six nav links and no private links on all ten pages, including `/macro`, `/sonar-v2`, `/candidate`.
6. Check `/robots.txt`, X-Robots-Tag, private no-store, that `/static/research.html` cannot bypass login, and anonymous API POST is denied.
7. Publish the Cloudflare hostname only once authenticated-route checks pass; verify HTTPS response on `https://bot.frexcore.com` and monitor `fresh-rotation-web.service` startup logs. Preserve old release for instant rollback.

**Status when written:** source branch only; no automatic root deployment, Cloudflare DNS change, or claim of public-domain activation. Production verification must be recorded after the operator performs controlled cutover.

## 2026-10-21 isolated FastAPI HTTP acceptance (source branch)

- Exact tested source: `891b24737f20b8589c9d122442024e5a677ef79d`.
- Isolated Git worktree: `/home/sentinelx-bot-worktrees/bottrade-web-private-domain-test-20261021` (not the active presentation symlink).
- Trusted existing Web runtime interpreter used; ephemeral Uvicorn bound to `127.0.0.1:18877`, terminated after testing. No new persistent service and no production state writes.
- PASS: six public routes, global menu, noindex response header; all four private routes redirect to login; private APIs return 401; static HTML bypass returns 404; `robots.txt` and API write gate; authenticated private page and no-store; interactive verifier rotation revokes the prior browser session.
- No real password used: temporary test password and temporary file; Secure-cookie override limited to the loopback test process, not production.
- `pytest` is not installed in either system Python or existing trusted Web venv. Focused Python AST/behavior tests and real FastAPI HTTP smoke PASS; conventional `pytest` invocation remains **NOT RUN**, not falsely marked PASS.
- Cloudflare `summer-heart-e13d` API: connectivity PASS, DNS zones `[]`. Dashboard token currently has account-level permissions, but zone-level `Zone:Zone:Read` and `Zone:DNS:Edit` for `frexcore.com` are still required for API zone discovery/record writes. DNS/tunnel routing and HTTPS external acceptance remain blocked pending operator permission adjustment.
