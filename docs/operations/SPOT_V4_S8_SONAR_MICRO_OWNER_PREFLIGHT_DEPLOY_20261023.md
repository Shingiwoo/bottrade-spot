# S8 Sonar — UID980 read-only production readiness preflight

Date 2026-10-23 WIB. Milestone: audit -> isolated repair -> tests -> isolated deployment -> runtime verification.

## Why this is a deployable, self-contained milestone

The existing PAPER market broker only authorizes Linux UID978 and Unified BS UID979 uses a distinct broker. The UID980 Micro producer has no dedicated trusted market-only socket or approved whole-IP shared-budget governor. A new Micro market sender cannot safely be activated yet, but its rootless execution boundary and absence of authorization can be verified on production **without adding Binance traffic**.

The read-only preflight is an operational safety gate, NOT live shared-IP admission and NOT a producer. It emits a truthful status of HOLD_MICRO_BROKER_NOT_APPROVED when the dedicated socket is missing and HOLD_GLOBAL_IP_GOVERNOR_NOT_ATTESTED when a socket exists but the global coordinator is not approved. It never returns producer_admitted=true. A wrong user, compromised immutable release, or invalid protected state emits BLOCK and a nonzero exit.

## Source and systemd design

- scripts/ops/spot_v4_s8_micro_owner_preflight_v1.py imports the existing trusted UID980 delegated worker checks for exact release, owner UID/GID and the root-protected Micro state.
- No socket connection, HTTP library, Binance key, account endpoint, child process, lock file, market request, cron, login password, or state-write path.
- The systemd template is a manual Type=oneshot unit named spot-v4-micro-owner-preflight-s8.service, user/group spotv4micro, only AF_UNIX, PrivateNetwork=yes, NoNewPrivileges=yes, no capabilities, ProtectSystem=strict, and no ReadWritePaths, timer or OnSuccess hook.
- The exact source SHA must match Git before deployment. The complete Git app source is placed in a root-owned immutable release and receives a reviewed Python venv. Nothing is deployed in the existing BS, PAPER, Web or real-market broker release.
- The unit may report HOLD with exit 0: this means the negative safety gate itself executed correctly, NOT that Micro may emit market requests.

## Acceptance

1. Offline nonroot tests for wrong identity, bad release, untrusted state, missing socket, socket present but no IP governor, no mutation and systemd isolation. Existing UID980 worker, G3 and broker regression must pass.
2. Deploy source-pinned immutable app/venv and a manually triggered systemd unit **without enabling it**. Keep old service configurations and the canonical Sonar backup unchanged.
3. On VPS, execute the unit manually once, read the actual journal and confirm UID980/HOLD, no Micro snapshot timestamp advancement, no new socket/request, no changes to BS/PAPER/BE/LIVE.
4. Rollback: disable/stop/remove this isolated unit and reload systemd; no pointers to existing trading services are changed.

## Explicit gates for next milestone

The protected Micro producer and Attention Sonar remain on HOLD. Before adding a real market broker for UID980, deploy a genuine atomic all-sender shared-IP governor coordinating PAPER, BS, Micro and any other processes with the same public IP. Use dynamic Binance REQUEST_WEIGHT limit, fresh real response headers, secure peer UIDs, 429/418 Retry-After and accounting for uncertain sends. A one-process gate or the repository's synthetic ledger is insufficient. Then verify natural Micro cycles before state migration using the verified 954,546,364-byte nine-file Sonar history and registration/watermark invariants.

Initial source status: SOURCE_QA_PENDING_DEPLOY.
