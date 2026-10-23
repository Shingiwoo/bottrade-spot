# S8 G1B outbound owner inventory — production closeout

Date: 2026-10-23, 11:14–11:30 WIB. Milestone: Audit → Repair → Test → Deploy → Verify. No real Binance quota enforcement change.

## Exact Git/source revisions

- PR #1514: initial read-only outbound socket inventory and five focused tests. Initial direct VPS source snapshot observed five established candidate outbound sockets: BS broker 1, PAPER broker 1, root Web 1, SentinelX 1, Telegram 1. These are socket owners, NOT confirmed Binance endpoint attribution.
- PR #1515: sandbox PID visibility repair. First static unit did not identify any foreign-PID broker sockets because CAP_SYS_PTRACE was absent. A separate ephemeral systemd check with exactly that capability demonstrated PID visibility. The audit-only unit now has just CAP_SYS_PTRACE with ptrace/process_vm read-write syscalls denied, AF_UNIX/AF_NETLINK, IPAddressDeny=any, no writable files, no timer and NoNewPrivileges=yes. The capability is not added to any trading or brokerage service.
- PR #1516 merged as SHA 957a09a5a9baea498115b69906dae61aa7bffb59: source independently verifies BOTH running broker services using systemd MainPID/ActiveState plus procfs UID=977/cgroup, separate from any transient established connection. Seven focused tests PASS, no extra broad suites.

## Actual Deploy and Verify (PASS for this inventory milestone)

- Staged new root-controlled exact Git archive and pinned source release at /opt/bottrade-spot/releases/957a09a5a9baea498115b69906dae61aa7bffb59. Python runtime copied from previously verified immutable venv; root-owned app code non-group-writable.
- Deployed **only** static, manually invoked /etc/systemd/system/spot-v4-s8-g1b-egress-inventory.service. It is not enabled or scheduled; service working directory and interpreter point to the new exact SHA.
- Exact deployed code SHA256: 38f32c4a275743d2f83f2bc99655a3717b9e5dc8fdfec5a30b02c17ec3316f35.
- Actual journald receipt at 2026-10-23T04:29:06.750669+00:00: systemd Result=success, ExecMainStatus=0, active_broker_service_count=2, both spot-s8-public-market-bs.service and spot-s8-public-market-paper.service fully attested, attributed_broker_socket_count=0 **at this instant**, outbound_socket_count=2 (Web 1, unknown 1); result HOLD_ADDITIONAL_EGRESS_OWNERS_OBSERVED.
- audit snapshot_complete=false, same_ip_tenants_attested=false, live_ip_admission=false, market_requests=0, state_mutations=0, trading_mutations=0, decision_authority=NONE, execution_effect=NONE. Service activity != currently open broker socket.
- Both broker services and the S8 BS/PAPER timers were active after the manual run; protected Micro latest and original Sonar latest size+mtime unchanged. No new Micro socket, source migration, market calls, order or trading changes.
- The root-only rollback manifest, with Git code/unit hash and journal receipt, is at /opt/bottrade-spot/rollback/g1b-egress-inventory-230a0aff4662327677ef0287147b13dccf2d703c/rollback_manifest_20261023_1129.json. Earlier isolated unit versions were backed up before each patch. Rollback affects this *audit unit only*; BS/PAPER/Web units were not repointed.

## Still HOLD

The other observed Web, SentinelX and Telegram connections are not automatically Binance clients. Their remote services, intermittent workers and possible external users sharing the egress public IP remain unverified. A brief socket inventory, even with two broker services attested, cannot certify the complete real-IP request-weight tenant list.

Do not configure the governor's all-sender-attested policy by inference from this snapshot, and do not switch BS/PAPER onto a partially initialized live governor. Next milestone should classify the root Web price WebSocket versus REST rate-limit scope and discover any other Binance REST senders with current-safe evidence, then safely onboard BS/PAPER together. Only after live admission passes may Micro UID980 and historical Attention Sonar resume under their separate security gates.

**Verdict: EGRESS_INVENTORY_DEPLOY_VERIFY_PASS / COMPLETE_IP_OWNER_ATTESTATION_HOLD / LIVE_GLOBAL_GOVERNOR_HOLD / MICRO_AND_SONAR_PRODUCER_HOLD.**
