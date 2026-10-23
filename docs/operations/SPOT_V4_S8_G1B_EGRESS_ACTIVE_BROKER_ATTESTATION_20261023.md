# G1B egress inventory: distinguish active broker units from transient sockets

Date: 2026-10-23 WIB. Scope: PR #1514 inventory and #1515 rootless-limited PID visibility only.

## Evidence

- First runtime unit launched successfully but returned zero verified broker outbound socket owners: its initial empty capability set hid foreign-PID fd ownership from ss -p. That initial deployment did NOT pass functional acceptance.
- PR #1515 limited the manually invoked root unit to CAP_SYS_PTRACE for procfs foreign UID socket attribution, while denying ptrace/process_vm read/write syscalls, retaining no network connections, no writable paths, no timers, and no publisher authority.
- A second invocation then identified one Web process, but still observed zero active *broker connections* at that instant. This is a sampling gap, not proof that brokers are down.
- Direct root snapshot at 11:27 WIB showed both current broker services running as UID977 from genuine systemd MainPID and kernel procfs owner/cgroup, plus one PAPER outbound socket. Web, Telegram and SentinelX were also observed as separate outbound socket owners. Destination IP identity and quota domain remain unverified.

## Repair

- In addition to transient established socket identity, the inventory now independently queries the two fixed existing systemd service MainPID/ActiveState values, and verifies each PID under /proc has exact UID977 and matching service cgroup. It does not accept a command-line owner string supplied by a user or a socket payload.
- Separate output fields active_broker_service_count, active_broker_services_attested and attributed_broker_socket_count prevent claiming traffic on a service whose established sockets were not sampled. Missing or inconsistent service evidence yields an explicit HOLD_BROKER_SERVICE_ATTESTATION_INCOMPLETE.
- A source-only process snapshot remains incomplete by definition. ALL_SENDER_ATTESTED and LIVE_IP_ADMISSION always remain false.
- Seven focused tests cover service-vs-socket distinction, missing broker, non-BS outbound owner, wrong UID, empty snapshot, command failure and no timer/writes.
- Deploy a new exact-Git immutable release for the updated code, redirect ONLY the manual audit unit. The original BS/PAPER, Micro, Sonar, Web and market broker services/timers cannot be changed.

## Acceptance

The operator expects systemd Result=success, 2/2 broker services independently attested, zero market requests/state/trading mutations and a truthful HOLD outcome for the global IP inventory. Do NOT require that a sampled broker socket be open at the instant of one-shot. Preserve previous static unit for rollback and document actual receipt after deployment.

The full same-IP Binance tenant list, operator-attested public IP governance, cross-owner atomic live broker reservations, UID980 Micro worker and Sonar historical restoration remain separate milestones.

Verdict: SOURCE_TEST_PASS / RUNTIME_REDEPLOY_REQUIRED / GLOBAL_IP_LIVE_HOLD / SONAR_LIVE_HOLD.
