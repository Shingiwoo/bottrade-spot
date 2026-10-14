# P1 Stage V2 G2 — production root broker release blockers, source-grounded

2026-10-14 WIB. Draft PR #1200, exact source QA e3bd23df3c042931bd6d908d02f66f2e2d62ee01. This is an implementation/review checkpoint, not an approved deployment playbook.

## Verified existing path
The existing BS runner scripts/spot_v4_unified_opportunity_v1.py obtains the current Market Context market_data_as_of, calls build_native_htf_structure(client=client, symbol=..., as_of=...), reads native timeframes['1h'].closed_bar_cutoff and hands the SAME native_htf packet to V2. It expressly avoids a second market network request. The owner persists protected Opportunity/Market Context/Phase3/Generation latest.json. G2.7 independently checks those four snapshots by stable UID979-owned file descriptors. It does NOT verify the unpersisted native_htf or Stage Fact.

The public market socket path in Stage V2 natural-once source is /run/bottrade-spot-public-market/bs/market.sock, protected service spot-s8-public-market-bs.service. Latest VPS status: this service INACTIVE/DISABLED. This makes independent HTF source authorization impossible in the current runtime. Do not override this gate by treating sender-supplied native packet SHA as trusted.

## Minimum remaining implementation (no shortcuts)
1. G1 independent code/security review for cumulative Draft PR and a SINGLE exact approved merged immutable release. Root must run ONLY a root-owned verified immutable source tree, never import Python from the writable UID994 research worktree.
2. Root issuance: keep existing Stage owner APPROVED_STAGE_V2_WRITER.json schema unchanged. Use distinct broker approval APPROVED_STAGE_V2_ROOT_BROKER_V1.json. Authorize one immutable source SHA/run/UID979/GID973, true bounded nonce, exact native transaction hash, expires, current time, no READY/PAPER/BE/LIVE authority. Provision through independently approved root control plane only.
3. Broker: protected private UID0 ledger/journal and locked sole writer, AF_UNIX SOCK_SEQPACKET group-connectable endpoint, SO_PEERCRED and SCM_CREDENTIALS per atomic packet, connected peer PIDFD/process-generation/cgroup held throughout consume-before-append fsync and native receipt readback; keep private key only within privileged broker. Refuse inherited/mismatched sender, replay, torn ledger, symlink, stale root approval.
4. Independent HTF: a separately trusted market-source reader must obtain closed 1H data, reproduce the canonical native_htf packet with exact version of build_native_htf_structure using trusted market input and as_of, independently compute Stage Fact and compare all source_packet_sha256 values to the native candidate. Reading only existing four owner latest.json snapshots does NOT prove this. Do not start the disabled public market broker merely to satisfy a test without its own reviewed release gate.
5. Root HMAC signed proof must bind fsynced exact native bytes, inode/dev/byte offsets, consumed token, immutable executable SHA, actual kernel sender and authenticated original candle origin. Use G2.3/T22 as contract reference, not its injected sandbox key or caller fixture.
6. Test root staging under independent uid separation: actual UID979 denied any root ledger open and no inherited FD, approved socket connects, native fsync and private signer, process/power loss and restart replay HOLD, stale/malicious/future Binance candle rejected, rollback of code cannot replay consumed approval. Natural closed-1H Stage/Pattern/FAST-MEDIUM-SWING only after G1+G2 complete; no automatic READY or order transition.

## Latest evidence
G25 disposable root-to-UID979 seqpacket kernel probe PASS reported by operator, explicitly PRODUCTION_ROOT_BROKER_ATTESTED=NO. G2.6+G2.7 27/27 focused PASS and 1619/1619 selected Stage/P1/S8 regression PASS across 86 files, four historic immutable manifest SHA suites excluded unchanged. Documentation Sync and Canonical Governance PASS. Root storage/key/approval and independent G1 review remain absent; five S8 candidate services disabled and three legacy timers active. STOP / NO_CUTOVER.

References checked 2026-10-14:
Linux AF_UNIX https://man7.org/linux/man-pages/man7/unix.7.html
Binance Spot market endpoints https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
