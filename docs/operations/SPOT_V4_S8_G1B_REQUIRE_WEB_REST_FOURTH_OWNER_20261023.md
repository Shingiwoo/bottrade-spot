# G1B all-IP owner contract: mandatory Web REST inventory

Date: 2026-10-23 WIB. Scope: a narrow security/correctness patch to existing G1B governor core; not a live Binance quota cutover.

## Audit

- Post-PR #1522 Web deployment the Web process performs direct Binance public REST for KLINES, TICKER_PRICE, and exchangeInfo; Web also maintains a separate WebSocket price stream. The G1B governor from PR #1512 still enumerates only PAPER UID978, BS UID979, and MICRO UID980.
- A root-authored attestation naming only those three could previously satisfy trusted_policy despite Web REST actually using the same VPS outbound IP. This is a **missing-owner authorization hazard**. No complete whole-IP inventory has yet been attested.
- Web local 429/418 backoff deployed in PR #1521 is intra-process only and is not a real global-IP reservation.
- Official Binance REST IP-based usage/429/418 guidance: https://developers.binance.com/en/docs/products/spot/rest-api

## Repair

- Require WEB_REST as the fourth inventory owner in the root-controlled complete-owner attestation. The policy must include a pinned release SHA for Web, a Web owner-specific budget percentage, and Web service binding to fresh-rotation-web.service with process UID0 and two explicitly true claims: public REST sender coverage and shared-IP admission enforced.
- Keep admitted Unix peer UID map strictly at UID978 PAPER, UID979 BS, UID980 MICRO. In particular **root UID0 does not become a new authorized broker peer** simply because Web runs as root. A future Web egress adapter needs its own specific authenticated service identity, controlled quota handoff and direct-HTTP bypass prevention.
- WEB_REST owner cap contributes to the conservative at-most-70%-of-IP owner-cap policy. Runtime per-peer reserved state still only tracks admitted three UDS owners; this patch is a **policy completeness guard**, not a Web sender integration or a live fourth-owner reservation.
- The new fields are attestation metadata, not independent proof. Operators must not generate or sign them as true before real Web REST adoption, current Binance dynamic limit and cross-sender no-bypass verification. The currently deployed readonly G1B readiness unit must continue returning HOLD.

## Tests and deployment

- Four new owner security checks plus selected relevant governor regressions: 18 PASS. No live Binance fetches or trading operations.
- Merge source, create exact-Git new isolated immutable G1B governor release, and repoint **only** the manual static global-IP-governor-readiness.service to that release; run once and require UID977 plus HOLD_COMPLETE_OWNER_ATTESTATION_MISSING, no network requests or state modifications. Leave BS, PAPER, Micro, Web and their process environment/release pointers untouched.
- Store source parity, old unit and rollback receipt root-only; publish runtime closeout to Git after verification.

## Remaining block

Implement cross-process live admission including Web REST and both running BS/PAPER senders, attest all same-IP tenants and dynamic Binance headers. Only then replace the Micro UID980 HOLD socket with quota-governed forwarding, activate Micro producer, and restore 9-file Sonar history with source continuity.

Predeploy verdict: OWNER_COMPLETENESS_SOURCE_QA_PASS / GLOBAL_IP_LIVE_HOLD / SONAR_LIVE_HOLD.

## Actual VPS release and verification — 12:40 WIB 2026-10-23

- Code PR #1523 merged at SHA 3b6b0618070b24fc91c08c4d2031ddb872a823f5.
- Source and focused regression: 18 PASS; includes rejection of pre-Web three-owner attestation, requirement for a Web REST owner cap/release and coverage metadata, and prohibition of UID0 in public broker peer identity list. No market requests were made in tests.
- New exact-source Git-archive root-controlled G1B release created at /opt/bottrade-spot/releases/3b6b0618070b24fc91c08c4d2031ddb872a823f5; Python venv copied from the previous verified G1B isolated release. Core code SHA256 b73ec29f4464a111a7e8d2315b44451e9ac65175103b58744d0e46471946c85c exactly matches Git.
- Only the static, manually triggered spot-v4-s8-global-ip-governor-readiness.service was repointed to that release; original service file backed up. The unit remains non-enabled, rootless User=spotv4market UID977, PrivateNetwork=yes and no network activity.
- Actual systemd manual run returned Result=success and ExecMainStatus=0; journald at 2026-10-23T05:40:04Z emitted HOLD_COMPLETE_OWNER_ATTESTATION_MISSING, live_ip_admission=false, all_senders_wired=false, market_requests=0, state_mutations=0, trading_mutations=0, decision_authority=NONE. This is **negative safety-gate PASS**, not live shared-IP admission.
- BS market broker, PAPER market broker, inert Micro HOLD socket broker, Web and both S8 timers remained active. Protected Micro latest and legacy Sonar latest size/mtime unchanged. Web /api/v2/sonar returned HTTP200, 100 historical coins, truthful STALE. No READY/PAPER/BE/LIVE/Telegram modification, new Binance client or Sonar writer activation.
- Root-only mode 0600 rollback manifest /opt/bottrade-spot/rollback/g1b-web-rest-owner-3b6b0618070b24fc91c08c4d2031ddb872a823f5/rollback_manifest.json includes source/unit hashes, prior static unit path and real journal evidence.

Next milestone: actually integrate Web REST + BS/PAPER across one trusted all-IP reservation mechanism with current dynamic Binance limits and used-weight response headers; verify no direct REST bypass, rate-limit backoff and an operator-authenticated inventory. Only after cross-sender live acceptance, migrate Micro UID980 from deny-only UDS to quota-governed forwarding, then restore Sonar history under a single-writer freeze.

Final: FOUR_OWNER_G1B_CORE_DEPLOY_VERIFY_PASS / WHOLE_IP_SENDER_CUTOVER_HOLD / MICRO_SONAR_PRODUCER_HOLD.
