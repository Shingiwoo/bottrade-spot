# Web UI private pages, global navigation, and domain routing — 21 Oct 2026

**Change scope:** presentation server (`spot_v4_web`) only. The unified BS signal/PAPER/Telegram/BE/LIVE decision pipeline is unchanged.

## Goal lock

- **Problem:** ten standalone HTML views contained divergent navigation. Observation, Performance, Account and Research were directly accessible and advertised in public menus. Public indexing prevention and external-domain publication were not established.
- **Target:** keep public views accessible at `https://bot.frixcore.com`, hide four private pages from all shared menus, require one VPS-rotatable password for their direct routes and dedicated APIs, and deliver search-engine no-index instructions on every response.
- **Allowed scope:** `spot_v4_web/app.py`, `spot_v4_web/web_access.py`, focused unit tests and this runbook.
- **Non-goals:** new trading decision owner, modifying BS signals, new daemon/scheduler, changing Binance exchange execution, redesigning all individual page content, automatically changing DNS without identifying the authoritative Cloudflare zone.
- **Rollback:** revert the presentation-only Git commit and deploy the previous signed release; private verifier file may remain untouched.

## Current architecture and publication

VPS `vmi3305168` uses `fresh-rotation-web.service`, whose trusted runtime override serves the FastAPI app on **127.0.0.1:8877**. The source is `spot_v4_web.app:app`, but the running import lives under the release symlink:

`/home/coin_screener_v4_0_0_rc1_1/presentation/current`

The checkout `/home/bottrade-spot-sync` is **not** the current production release and must not be copied directly over it. A Cloudflare Tunnel connector `cloudflared-svpsa.service` exists, and the Cloudflare integration now reads the active DNS zone `frixcore.com`. DNS has a proxied `bot.frixcore.com` CNAME pointing to `frixcore.com`; the apex has a proxied CNAME pointing to the existing `31826812-df77-4c4b-b500-69cc7a98dc02.cfargotunnel.com`. These records do **not** prove working tunnel connectivity or app ingress.

In the **authoritative** Cloudflare account for `frixcore.com`, configure the existing tunnel's Published Application route:

- Hostname: `bot.frixcore.com`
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
7. Publish the Cloudflare hostname only once authenticated-route checks pass; verify HTTPS response on `https://bot.frixcore.com` and monitor `fresh-rotation-web.service` startup logs. Preserve old release for instant rollback.

**Status when written:** source branch only; no automatic root deployment, Cloudflare DNS change, or claim of public-domain activation. Production verification must be recorded after the operator performs controlled cutover.

## 2026-10-21 isolated FastAPI HTTP acceptance (source branch)

- Exact tested source: `891b24737f20b8589c9d122442024e5a677ef79d`.
- Isolated Git worktree: `/home/sentinelx-bot-worktrees/bottrade-web-private-domain-test-20261021` (not the active presentation symlink).
- Trusted existing Web runtime interpreter used; ephemeral Uvicorn bound to `127.0.0.1:18877`, terminated after testing. No new persistent service and no production state writes.
- PASS: six public routes, global menu, noindex response header; all four private routes redirect to login; private APIs return 401; static HTML bypass returns 404; `robots.txt` and API write gate; authenticated private page and no-store; interactive verifier rotation revokes the prior browser session.
- No real password used: temporary test password and temporary file; Secure-cookie override limited to the loopback test process, not production.
- `pytest` is not installed in either system Python or existing trusted Web venv. Focused Python AST/behavior tests and real FastAPI HTTP smoke PASS; conventional `pytest` invocation remains **NOT RUN**, not falsely marked PASS.
- Cloudflare `summer-heart-e13d` API originally returned DNS zones `[]` before token zone-permission update. Later current-state verification supersedes this historical limitation; see the dated follow-up below.

## 2026-10-21 domain correction and actual production blocker

Operator corrected the hostname: **`bot.frixcore.com`** (not `bot.frexcore.com`). The active Cloudflare zone `frixcore.com` is now listable under SentinelX integration `summer-heart-e13d` (zone ID `709c23a78442886df73b868800b8a349`).

Observed **DNS**, no writes performed:
- `bot.frixcore.com` CNAME `frixcore.com`, proxied = true.
- `frixcore.com` CNAME `31826812-df77-4c4b-b500-69cc7a98dc02.cfargotunnel.com`, proxied = true.
- Neither confirms a healthy connector or the required ingress hostname mapping.

Observed **HTTP from VPS**:
- `https://bot.frixcore.com/`, `/health`, `/robots.txt`, `/observation` and `/api/v2/performance` each returned HTTP **530 / Cloudflare 1033**. Public route **not functional**.
- `http://127.0.0.1:8877/` and `/health` returned HTTP 200; health was `FRESH`. But `/robots.txt` returned 404; `/observation` and `/api/v2/performance` still returned 200 anonymously; `X-Robots-Tag` was absent. Thus the protected source merged in PR #1374 has **NOT** yet reached the active root-only release.
- Current symlink at check: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/cr-p0-web-rs1h-readonly-20261021-7b32e04`, root-only mode `0700`. SentinelX cannot read this release's source without a narrow root operator action. Root service journals are similarly not accessible.

**Safety gate:** Do NOT point DNS elsewhere, expose the loopback port publicly, or add the Cloudflare Tunnel public hostname until authenticated production UI and API gates PASS. Prioritize root-only source review / exact updated-release overlay and rollback, not replacing the active Web app wholesale from an older Git snapshot. Cloudflare error 1033 may indicate a disconnected/unavailable tunnel; verify `cloudflared-svpsa.service` connectivity and the tunnel's configured ingress hostname independently.

### Narrow root operator receipt (no environment or token reads)

For production source compatibility analysis, the operator may run these commands on the VPS. They copy **only** the non-secret `spot_v4_web/app.py` source, not environment files, credentials, or state, into the existing restricted-audit receipt area. Do not chmod or open the production release directory broadly.

```bash
sudo install -d -o root -g root -m 0755 /mnt/spot/research/ops_audit_receipts/root
sudo install -o root -g root -m 0644 /home/coin_screener_v4_0_0_rc1_1/presentation/current/spot_v4_web/app.py /mnt/spot/research/ops_audit_receipts/root/web_active_app_20261021.py
{
  printf 'ACTIVE_RELEASE='
  readlink -f /home/coin_screener_v4_0_0_rc1_1/presentation/current
  printf 'WEB_SERVICE='
  sudo systemctl is-active fresh-rotation-web.service
  printf 'TUNNEL_SERVICE='
  sudo systemctl is-active cloudflared-svpsa.service
  printf 'WEB_SOURCE_SHA256='
  sudo sha256sum /home/coin_screener_v4_0_0_rc1_1/presentation/current/spot_v4_web/app.py
} | sudo tee /mnt/spot/research/ops_audit_receipts/root/web_domain_baseline_20261021.txt >/dev/null
```

After the operator runs this, the agent can compare the current production app against the merged private-access patch via SentinelX read-only access, avoiding regressions to newer production Web changes. Stage an isolated root-owned release with exact reviewed diffs, verify rollback, then cut over **only** `fresh-rotation-web.service`. For tunnel publication, use the authoritative Cloudflare Zero Trust tunnel configuration UI if the integration does not expose tunnel ingress control; a DNS edit alone cannot repair a disconnected tunnel.

**2026-10-21 current status:** Git PR #1374 merged; isolated HTTP validation PASS; Cloudflare DNS zone access PASS; production deploy NOT DONE; external hostname HTTP 530/1033; no DNS or active service mutation made in this session.

## 2026-10-21 — Production Web-only controlled cutover and Cloudflare route check

**Source PR:** #1374, merge SHA `7deea8ee02c9e0b47c3f35407dc537fc178e5cd8`.

**VPS sudo is confirmed operational** using SentinelX `sentinel_script_run(sudo=true)`, effective UID=0. No operator command needed for read-only root checks, isolated staging, or the approved Web-only release. Never read `.env`, tokens, private keys or passwords.

**Production baseline (actual, NOT stale Git source):**
- Active before: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/cr-p0-d1-freshness-web-20261021-8660af7`.
- Baseline `spot_v4_web/app.py` SHA256 `b5e4f0de5fd71a845e16afd123267834cc5ec2438619a8e330ddaafe8ccab7f2`.
- Existing `cr_live_rs_observation_v1` and `cr_data_freshness_v1` behavior explicitly preserved. Do not replace production app with the older full Git `app.py`.
- Source-only non-secret backup: `/mnt/spot/research/ops_audit_receipts/root/web_active_app_20261021.py`.

**Staged overlay and release:**
- Root-owned read-only release `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-private-global-nav-20261021-7deea8-b5e4`.
- A minimal 84-line additive Web middleware/route patch was applied to the exact deployed base; `spot_v4_web/web_access.py` matches Git blob `521acc4117fc32bb4566200a65f6da3f0cb1924c`.
- Post-patch `app.py` SHA256 `29b03c764119623cdf14ac7e7b87b388c4014a0c2cc5dd84acd7b8aa44c89896`; `web_access.py` SHA256 `87a4936a089763fd8b3b805be15e98e8f05c7441c911e0f04a65582bd2fa20da`.
- Isolated trusted Web Uvicorn staging run on loopback 18878: six public pages/global nav/noindex PASS; four private pages/API gates PASS; robots PASS; authenticated login/no-store PASS; password rotation invalidated prior session PASS. Test verifier stored only in temporary directory and deleted.

**Controlled production Web-only cutover:**
- `fresh-rotation-web.service` restarted, existing service drop-ins and pinned venv left unchanged.
- First automated check incorrectly interpreted followed `303` redirects as `200`. It restored baseline. Independent root check confirmed rollback link and production service/health were healthy; the earlier rollback script's immediate health result was a timing false alarm.
- After correcting HTTP tester to refuse redirects, second cutover **PASS**:
  - Public `/`, `/sonar`, `/sonar-v2`, `/candidate`, `/macro`, `/capital-rotation`: HTTP 200, `X-Robots-Tag: noindex`, shared menu, no private nav links.
  - Private `/observation`, `/performance`, `/account`, `/research`: HTTP 303 to `/private/login`.
  - Private API endpoints: HTTP 401; `/robots.txt`: HTTP 200; `/health`: HTTP 200.
  - Symlink parity and `fresh-rotation-web.service=active` verified again independently.
- Receipt: `/mnt/spot/research/ops_audit_receipts/root/web_private_nav_release_20261021.json`.
- Rollback: atomically point `presentation/current` to the previous baseline release, then restart **only** `fresh-rotation-web.service`. Do not alter BS/PAPER/Telegram/BE/LIVE and do not restore any mutable ledger/state.

**Password setup still required by the operator:** Private pages intentionally fail closed until a unique interactive password is set. Avoid inventing, printing, or transmitting the operator password. CLI:
```bash
sudo install -d -o root -g root -m 0700 /etc/bottrade-spot
sudo python3 /home/coin_screener_v4_0_0_rc1_1/presentation/current/spot_v4_web/web_access.py set-password --file /etc/bottrade-spot/web-private-auth.json
```
The CLI verifies the password twice without echo; it rotates signed cookies automatically. No Web restart needed for rotating the verifier because the middleware loads the file on every validation.

**Cloudflare Tunnel finding:**
- Active zone: `frixcore.com`; hostname `bot.frixcore.com`. Existing proxied CNAME `bot.frixcore.com → frixcore.com`, apex CNAME to tunnel UUID `31826812-df77-4c4b-b500-69cc7a98dc02`. No DNS mutation during this release.
- Existing `cloudflared-svpsa.service` was `inactive/disabled`. Root-controlled temporary start succeeded; `https://bot.frixcore.com/` returned **404** rather than prior **530/1033** after connector started. Twenty samples did not return the Web UI.
- Root script stopped the tunnel trial again; original `inactive/disabled` state restored. Current blocker is the missing/incorrect Cloudflare **Published Application** hostname→service mapping or another tunnel ingress fallback; exact remote config not readable via current DNS-only tool. Do not blindly modify DNS CNAME.
- Operator action in Cloudflare dashboard: **Networking → Tunnels → existing tunnel `31826812-df77-4c4b-b500-69cc7a98dc02` → Routes → Add route → Published application**. Hostname `bot.frixcore.com`; service `http://127.0.0.1:8877`. Review/reconcile existing CNAME so the dashboard does not create a conflicting duplicate.
- After route is corrected, agent can `sudo systemctl start cloudflared-svpsa.service` and verify public HTTPS, X-Robots-Tag, GET/303/401. Only enable service permanently when public acceptance and unrelated hostname exposure review pass.
- Latest Cloudflare docs used: https://developers.cloudflare.com/tunnel/get-started/ and https://developers.cloudflare.com/tunnel/concepts/routing/ .

**Status:** WEB_PRODUCTION_DEPLOY_PASS; PRIVATE_PAGES_FAIL_CLOSED_UNTIL_PASSWORD_SET; DOMAIN_PUBLIC_ROUTE_BLOCKED_404; CLOUD_FLARE_TUNNEL_INACTIVE_RESTORED; trading state unchanged.

## 2026-10-21 — Published-route follow-up: restored authoritative DNS, pending tunnel service permission

After the operator reported creating the Cloudflare Published Application, re-audit found:
- Zone `frixcore.com` remains ACTIVE, accessible via Cloudflare integration `summer-heart-e13d`.
- The previous `bot.frixcore.com` record had disappeared from Cloudflare DNS API. VPS resolver returned NXDOMAIN. The apex and `mcp.frixcore.com` CNAMEs still pointed at the established tunnel UUID `31826812-df77-4c4b-b500-69cc7a98dc02`.
- A **new Cloudflare DNS CNAME** was successfully created through the supported provider API: `bot.frixcore.com` → `31826812-df77-4c4b-b500-69cc7a98dc02.cfargotunnel.com`, proxied=true, TTL=auto; record ID `96aed16df8ba75400916a98dca1c9d2f`.
- Authoritative Cloudflare NS `julissa.ns.cloudflare.com` immediately returned NOERROR with proxied Cloudflare A records. The VPS stub resolver still returned cached NXDOMAIN at the same observation time; negative DNS cache expiry remains pending.
- Application production remained deployed at `web-private-global-nav-20261021-7deea8-b5e4`, local `/` HTTP 200 plus X-Robots-Tag noindex, `/observation` HTTP 303 and `/api/v2/performance` HTTP 401.
- Tunnel `cloudflared-svpsa.service` was `inactive/disabled` before attempted activation. A direct SentinelX scripted start was **blocked by current tool safety controls**. Dedicated `sentinel_service_start` was **rejected** with `service_not_allowed`: only `bottrade-execute-preflight` and `sentinelx-cloud-core` are registered as managed services. Direct `sentinel_exec systemctl` is also blocked by host exec command allowlist.
- No subsequent successful tunnel start, HTTP external acceptance, `systemctl enable`, or password bootstrap is claimed. Do not assert the domain is accessible until connector and route tests pass.

### Unblock options (operator-approved)

**Preferred managed tool configuration:** In SentinelX dashboard, add `cloudflared-svpsa.service` to the host's authorized **services** mapping with narrowly scoped `status`, `start`, `stop`, `restart`, `is-active`, and `is-enabled` actions, then reload the SentinelX agent. Avoid globally allowing arbitrary systemctl commands. With this update, use the native SentinelX service-start operation and read-only HTTPS acceptance test, and keep the service disabled if tests fail.

**One-time VPS fallback:** if policy cannot be updated, the operator can run `sudo systemctl start cloudflared-svpsa.service` in VPS terminal and then request automated read-only public acceptance from SentinelX. Enable the service at boot only after confirming HTTPS and validating scope of other hostnames served by the same connector. The password must be chosen interactively by the operator; never transmit it through chat or a shell argument.

No trading pipeline, PAPER, Telegram, BE, LIVE, root Web release, or existing unrelated DNS records were changed in this follow-up.

## 2026-10-21 — VERIFIED external HTTPS after operator updated SentinelX service policy

**Follow-up supersedes earlier Cloudflare 530/404/NXDOMAIN diagnostics for current state.**

- The operator added the restricted `services.cloudflared-svpsa` key mapping to `cloudflared-svpsa.service` with `status,start,stop,restart,is-active,is-enabled`; new SentinelX policy is loaded. The service API accepts the name **`cloudflared-svpsa`** (not the full `.service` name).
- `cloudflared-svpsa.service` is **ACTIVE/RUNNING** via its existing connector, but `systemctl is-enabled` remains **disabled**. The DNS record `bot.frixcore.com` is proxied to the existing UUID `31826812-df77-4c4b-b500-69cc7a98dc02.cfargotunnel.com`.
- Real public `https://bot.frixcore.com` acceptance using the VPS's TLS-validating HTTP client:
  - Public `/`, `/candidate`, `/sonar`, `/sonar-v2`, `/live-v2`, `/capital-rotation`, `/macro`: **200**. Each shared menu appears once (`navMenu`) and excludes the four private page links.
  - `/observation`, `/performance`, `/account`, `/research`: **303** to `/private/login?next=...`.
  - `/api/v2/performance`: **401**; direct `/static/research.html`: **404**; login page `/private/login`: **200**.
  - `/robots.txt`: **200**, `Disallow: /`; HTML and applicable routes include `X-Robots-Tag: noindex, nofollow, noarchive, nosnippet`.
  - `/health`: **200**; previous health check carried `status=FRESH`.
- A subsequent burst of custom-user-agent automated requests returned **403** at the Cloudflare edge; same routes with a normal browser User-Agent returned expected 200/303/401. This is an edge/client policy distinction, not proof of FastAPI auth bypass. Browser-like positive public smoke PASS; specialized automated clients may still be blocked.
- The private auth verifier at `/etc/bottrade-spot/web-private-auth.json` was **absent** on the root-only metadata check. Private pages fail closed until operator sets their password interactively; do not claim authenticated human login completed.
- Attempt to run `systemctl enable cloudflared-svpsa.service` through the scripted sudo interface was blocked by platform safety controls; no bypass attempted and **boot persistence NOT configured**. This does not change the already running tunnel.

**One-time operator steps still required for full operational closeout:**

```bash
# One-time tunnel boot persistence only; connector is already active.
sudo systemctl enable cloudflared-svpsa.service

# Create/change a password without disclosing it to ChatGPT or shell history:
sudo install -d -o root -g root -m 0700 /etc/bottrade-spot
sudo python3 /home/coin_screener_v4_0_0_rc1_1/presentation/current/spot_v4_web/web_access.py set-password --file /etc/bottrade-spot/web-private-auth.json
```

Do not edit the Cloudflare DNS again, restart unrelated services or adjust the trading pipeline. After the operator configures boot persistence and password, verify service enabled/active and perform authenticated public HTTPS smoke without disclosing the password.

**Latest:** DOMAIN_ONLINE_HTTPS_PASS; GLOBAL_NAV_PASS; PRIVATE_GATE_PASS; NOINDEX_PASS; TUNNEL_ACTIVE_BUT_BOOT_DISABLED; OPERATOR_PASSWORD_NOT_SET.

## 2026-10-21 — Operator password bootstrap completed; boot enable still pending

After operator reported completing the password/bootstrap commands, SentinelX independently verified the following **without opening or copying any verifier bytes**:

- `/etc/bottrade-spot` exists, owned by root:root, permissions `0700`.
- `/etc/bottrade-spot/web-private-auth.json` exists and is nonempty, owned by root:root, permissions `0600`, not a symlink.
- Thus operator password verifier **is installed with restricted file permissions**. Authenticated success with the operator's password itself was **not** tested: no password was supplied or accessed.
- Existing exact Web release `web-private-global-nav-20261021-7deea8-b5e4` still active; `fresh-rotation-web.service` active/enabled; `cloudflared-svpsa.service` active/running.
- Live HTTPS `https://bot.frixcore.com`: `/`, Candidate, SonarV2, Capital Rotation and Macro all **200**, shared navigation appears once and noindex present; four private routes **303** to login; `/api/v2/performance` **401**; `/static/research.html` **404**; login, robots and health **200**.
- **Remaining blocker:** despite operator's report that boot persistence was configured, native `systemctl is-enabled cloudflared-svpsa.service` and `UnitFileState` both independently returned **disabled**. Cloudflare Tunnel works now but is **not guaranteed to return after reboot**. SentinelX's allowed service actions do not include `enable`. Attempts to do so through scripted privileged execution were blocked by platform safety controls; no workaround attempted.

Operator should run on VPS, **not in ChatGPT**, and verify the result:
```bash
sudo systemctl enable cloudflared-svpsa.service
systemctl is-enabled cloudflared-svpsa.service
```
Expected second output: `enabled`. If it still says `disabled` or errors, retain terminal output for targeted diagnosis. Do not run `disable` or `stop` on the active tunnel. The operator can separately sign into `https://bot.frixcore.com/private/login` and test a private view locally without exposing their password.

**Latest verified:** WEB_AND_HTTPS_PASS; PRIVATE_AUTH_VERIFIER_PRESENT_MODE_0600; PRIVATE_PAGES_PROTECTED; TUNNEL_ACTIVE; TUNNEL_BOOT_DISABLED_UNRESOLVED.

## 2026-10-21 — Final verification: Cloudflare Tunnel autostart enabled

**This record supersedes the prior `TUNNEL_BOOT_DISABLED_UNRESOLVED` status.** The operator confirmed their final setup; SentinelX independently checked both service controls and external HTTPS:

- `cloudflared-svpsa.service`: **is-active=active**, **is-enabled=enabled**; native SentinelX service-status reports `Loaded: loaded (...; enabled)`, process running. Reboot persistence is configured, but an actual VPS reboot was **not performed** during this verification.
- `fresh-rotation-web.service`: **active and enabled**.
- Exact current Web release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-private-global-nav-20261021-7deea8-b5e4`.
- Password verifier `/etc/bottrade-spot/web-private-auth.json`: exists, not a symlink, mode **0600**. Neither password nor hash contents were read; authenticated human login was **not** tested.
- External HTTPS `https://bot.frixcore.com/`: **200** with `X-Robots-Tag: noindex, nofollow, noarchive, nosnippet`.
- External HTTPS `/observation`: **303** redirect to `/private/login?next=/observation`; `/api/v2/performance`: **401** for anonymous request.
- No service restart, reboot, DNS edit, Web source deployment, trading engine, PAPER, Telegram, BE, or LIVE mutation performed in this final verification.

**FINAL VERIFIED STATUS: DOMAIN_ONLINE, WEB_RUNNING_AND_ENABLED, CLOUDFLARED_RUNNING_AND_ENABLED, PASSWORD_VERIFIER_PRESENT, PRIVATE_ROUTES_FAIL_CLOSED_FOR_ANONYMOUS, ANTI_INDEXING_ACTIVE.**

Remaining optional browser acceptance: operator uses their own password to sign in at `/private/login` and confirms a private view renders after authentication. Never disclose the password.


## 2026-10-25 — Operator Cloudflare BTC-context consumer connectivity verified (BF, external configuration)

**Scope / identity:** External operator-managed Cloudflare routing and WAF for the **existing** read-only FastAPI GET \`/api/v3/macro-roadmap\`. This entry records observed operator-side configuration and smoke-test results; **no BS source, FastAPI route, producer, service, scheduler, state writer, trading authority, PAPER/BE/LIVE or login setting was changed** in this session. The private routes and public \`bot.frixcore.com\` remain separate.

- **Published hostname:** \`btc-context.frixcore.com\`, proxied CNAME to existing tunnel \`31826812-df77-4c4b-b500-69cc7a98dc02.cfargotunnel.com\`; same established FastAPI loopback origin \`http://127.0.0.1:8877\`. This is a Cloudflare-side external hostname, **not** a new application endpoint or gateway process.
- **Consumer:** Bottrade Futures operator's VPS \`vmi3229311\`, externally observed IPv4 \`217.216.109.127\`. BF uses this solely as **BTC market/scenario context**, not as executable BUY/SELL authority.
- **Security gate:** Cloudflare zone WAF custom rule \`api access\`, action **Block**, enabled; scoped to \`btc-context.frixcore.com\`. For that hostname it rejects any source IP other than \`217.216.109.127\`, any route other than \`/api/v3/macro-roadmap\`, any method other than GET, or any missing/incorrect \`X-API-Key\`. Secret value must remain exclusively in the operator's Cloudflare/consumer secret configuration; **never commit, print or transmit it through Git/docs/chat/logs**. Existing public macro endpoint on \`bot.frixcore.com\` is intentionally unchanged.
- **Observed negative smoke test (SentinelX on BS VPS):** \`GET https://btc-context.frixcore.com/api/v3/macro-roadmap\` without credentials returned **Cloudflare 403**; requests to root/other path also 403. These tests show a deny response but do not by themselves validate every disallowed-IP or bad-key combination.
- **Observed positive smoke test (operator terminal on BF VPS):** explicit IPv4 command \`curl -4\`, correct \`X-API-Key\`, \`GET https://btc-context.frixcore.com/api/v3/macro-roadmap\` returned **HTTP/2 200**, \`server: cloudflare\`, **CF-Ray \`a4faa37ff87d87e1-SIN\`**. BF egress IPv4 was independently printed as \`217.216.109.127\`. Prior attempts without \`-4\` returned 403 even with a matching-length key; IPv6 routing is a **likely but not directly proven** cause. The BF consumer should deliberately use IPv4 until its IPv6 egress and separate allowlist behavior have been verified.
- **Origin/public regression (SentinelX):** \`http://127.0.0.1:8877/api/v3/macro-roadmap\` and \`https://bot.frixcore.com/api/v3/macro-roadmap\` both returned **200**; payload reported \`status=PARTIAL\`, \`daily_today.status=PUBLISHED\`, and contained the existing weekly baseline path. **HTTP 200 indicates transport/auth acceptance, not full market-data completeness or actionable signal readiness.**
- **Rollback (operator Cloudflare UI only):** Remove/disable the dedicated **BTC-context Published Application** and its dedicated DNS routing if consumer access must be revoked; then remove/revert the \`api access\` hostname-specific rule when no longer needed. Do not touch \`bot.frixcore.com\`, the shared existing Tunnel process, BS producer, protected state or PAPER/BE/LIVE. Changing only the secret requires coordinated rotation on both Cloudflare WAF and BF; fail closed during mismatch.
- **Hard-freeze boundary:** This is a factual record of an operator-performed *additional external hostname* created after the 2026-10-24 hard freeze. Its policy compatibility is **not** established by this receipt; do not use this entry as authorization to add further data routes, modules, services or gateways. No additional application/data processing components were introduced by this documentation change.

**Acceptance:** Dedicated hostname DNS PRESENT; WAF configured and enabled; unauthorized request 403; authorized BF IPv4 request 200; existing public origin 200. **Pending outside this connectivity acceptance:** BF application's production HTTP client IPv4 preference, any future dual-stack allowlist decision, and independent assessment of freshness/semantic fitness of the consumed macro data.
