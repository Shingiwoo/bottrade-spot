# S8 G1B egress inventory — PID visibility fix and acceptance

Date: 2026-10-23 WIB.

Initial post-merge PR #1514 manual runtime audit unit produced systemd Result=success but **0 positively identified broker processes**: two remote-port candidate connections were classified UNKNOWN_PROCESS. This **failed operator acceptance**, despite a passing systemd exit code. The unit's empty capability bounding set prevented ss -p from reading foreign UID process descriptors.

An ephemeral systemd-run proof with only CAP_SYS_PTRACE and no network authority, root identity and read-only FS restored ss PID attribution. Modify only the isolated manual audit unit with CapabilityBoundingSet=CAP_SYS_PTRACE and AmbientCapabilities=CAP_SYS_PTRACE, while explicitly denying ptrace/process_vm_readv/process_vm_writev syscalls, retaining NoNewPrivileges, ProtectSystem=strict, no writable paths, AF_NETLINK/AF_UNIX only and IPAddressDeny=any.

This capability is sensitive and allowed only for this root-controlled, source-pinned, manually invoked inventory of procfs socket-owner IDs. The source does **not** read process memory, command-line arguments or remote IPs, nor emit network requests. It does not grant access to BS, PAPER, Micro, Web, or trading units.

Acceptance: targeted 5 tests PASS; install revised static unit with backup of previous unit and manual-only invocation; actual journald must positively classify BS/PAPER market brokers when their socket connections are observable. If no broker connection at one instant, do not fabricate it: a separate root direct snapshot can confirm owner mapping and the observation stays HOLD. Stop and rollback this isolated unit if it cannot identify foreign processes with limited CAP_SYS_PTRACE. No authorization of real shared-IP quota from this snapshot.

Current global-IP owner inventory and live governor enforcement remain HOLD, and no protected Sonar history migration is made.
