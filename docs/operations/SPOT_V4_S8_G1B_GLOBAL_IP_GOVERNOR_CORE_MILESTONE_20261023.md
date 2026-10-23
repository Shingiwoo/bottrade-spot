# G1B shared-IP quota core — independent scoped deployment milestone

Date: 2026-10-23 WIB. Owner: S8 public-market egress; downstream Micro Sonar consumer.

## Existing source and runtime

- Unified BS public broker is UID977 spotv4market serving peer UID979, and PAPER public broker is UID977 serving peer UID978. Both already send credentialless public market requests but do not share a real-IP atomic admission.
- Previously built in-process weight gate and two-owner shared ledger are SYNTHETIC/OFFLINE. The dedicated UID980 Micro socket remains absent and its preflight returns HOLD.
- Official Binance Spot REST: request weight is IP-based with X-MBX-USED-WEIGHT-* headers; HTTP429 and HTTP418 require Retry-After handling. https://developers.binance.com/en/docs/products/spot/rest-api
- Complete same-IP sender inventory and current exchangeInfo quota not yet independently attested. Archived Micro universe 407 would require roughly 928 request weight/cycle; not an authorized live permit.

## Repair — real-IP-oriented governor core, fail closed

- New screener_v33/spot_v4/s8_real_ip_governor_core_v1.py: one durable POSIX flock plus fsync/atomic-replace ledger shared by separate broker processes, with no HTTP or network.
- Requires owner-private 0700 state dir, root-owned non-writable attestation file, all three Linux peer identities UID978 PAPER/UID979 BS/UID980 MICRO, exact pinned source releases, complete public-IP sender inventory and owner cap percentages totaling <=70%.
- Bootstrap uses the Binance exchangeInfo dynamic one-minute REQUEST_WEIGHT limit and the actual IP used-weight response header, trusted by the future sending broker. No operator attestation or no bootstrap means deny.
- Every request requires unique ID, endpoint weight, kernel peer UID, <=8s header age, same minute, overall 70% cap and individual owner cap; uses atomic cross-process reserves. Previously consumed capacity remains conservatively spent for the minute; request IDs are never recycled after acknowledgement.
- Real-response observation requires 200 and valid increasing actual used-weight headers; missing evidence, network uncertainty, 429/418 or invalid status poison all sender admission, record Retry-After where available and require manual recovery, not automatic unblock.
- Readonly manual rootless audit probe and static systemd unit are supplied. No listener, daemon, timer, broker replacement, exchange order, private Web password, or strategy change. Unit reports HOLD without root-attested inventory; it is not evidence that live market admissions are permitted.

## Scope of this milestone

1. Audit, repair source, test, and deploy the core with a separate readonly UID977 manual probe. Verify honest HOLD and no additional market requests/state mutation.
2. A later gated repair must enumerate every process/tenant sharing the Binance egress IP, root-seal the complete inventory and dynamically observed quota, and atomically onboard BOTH current BS/PAPER public brokers with no bypass. That later milestone requires its own test/deploy/verify/rollback.
3. Only after shared-IP live admission really works may the UID980 dedicated broker, Micro worker, and PAPER OnSuccess trigger be enabled; then independently migrate original Sonar historical cohort, preserving 954,546,364 bytes of 9 files, 74,081 v1 and 40,561 v2 registrations, original watermarks, and a single writer.
4. Until actual Sonar producer cycles pass and source timestamp advances, public Web Sonar must continue showing STALE.

## Test and operations

40 core tests run under root with synthetic safe root-owned policy fixtures; 148 existing Micro, S8 broker, quota and BS singleflight regressions pass as nonroot UID994. Total 188 PASS.
Do NOT claim the governor is enforcing live Binance traffic. Document actual production receipt separately once the manual core probe is deployed and verified.

Predeploy verdict: CORE_QA_PASS / LIVE_ALL_OWNER_ATTESTATION_HOLD / EXISTING_BROKER_CUTOVER_HOLD / SONAR_LIVE_HOLD.
