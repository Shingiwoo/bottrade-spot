# P4 — Compact Sonar History and In-Page Detail Modal, Session 2 (2026-10-10)

**Final stage verdict:** `PASS_P4_COMPACT_SONAR_S2_STAGING_QA / PRODUCTION_DEPLOYMENT=NO / PRODUCT_ACCEPTANCE_PENDING`.

**Code exact SHA:** `e010b6622a005a45353ab3622a5808db0e66f014` on `fix/spot-p1-home-compact-trio-20261010` (Draft PR #1065, stacked on P4 Draft PR #1063). P1 S1 code commit `ca57baa8a611ff807152a30893aaf4565f7da9c0` remains in this tree. R03 production still points to `795a8f571ffe66ce267432ee8cd6cab103c1815b`. **No root deployment/restart** in this session.

## User-approved product contract

Reference layout: user-supplied compact MAGIC example (not evidence that displayed example dates form one causal episode). UI source remains the **existing** `spot_v4_web/static/{candidate.html,candidate-workspace.js,candidate-workspace.css}`, existing `/candidate` page and GET `/api/v2/candidate-workspace/{symbol}/history` API. No new service/page/producer/DB/engine/scheduler.

- Main per-coin history: symbol/current reconciliation as-of; **maximum three** source-backed milestone rows; **one quick trader-readable conclusion** that entry is not currently verified; **Detail** and **Perbarui Data & Buka Detail** actions.
- No fabricated third event: one source event yields only one milestone if the oldest coverage time matches the event; no history yields no milestone.
- Earliest row originates from journal coverage `oldest_observed_at_in_inspected_bytes` and is labeled **"Mulai tercatat dalam jurnal yang diperiksa"**, not "first-ever detected". The two remaining meaningful rows are chosen from distinct Sonar/canonical/FAST sources **where present**, bounded to recent projected history. Multiple source IDs do not become a causal FAST→Sonar→READY story. Sonar transitions `WAIT_RECLAIM`, `WAIT_RETEST`, `WAIT_PULLBACK`, `CHASE`, `INVALID`, `BREAKOUT_CONFIRMATION` are translated to trading vocabulary while still identified as historic.
- `CANONICAL_PLAN_PENDING_INITIALIZED` is labeled **"Rencana trading historis masih pending"** (not a READY plan); historical `CANONICAL_READY_EMITTED` is labeled historically, never current execution authority.
- **Detail is an overlay modal** on the same page: X, backdrop, Escape, keyboard Tab focus trap/return, responsive desktop/tablet/mobile. Modal contains the existing source filter, event pagination, exact timestamps, source, status transitions, price status and default-collapsed technical metadata. Full retained raw journal projection remains accessible, not restricted to three database events.
- No verifiable historical detection price in existing data: **"Harga historis belum tersedia"**. A price is displayed only when an event has explicitly verified historical source provenance, never guessed from current quote.
- Refresh action changes existing data context only and opens existing Candidate Detail; it is **not labeled "Analisis Ulang"** because it does not run a proven SOP 2.1 + V2.2 analysis, does not create BUY/READY or executable plan.

## Read-only QA (VPS), staged source vs unchanged production

Verified on VPS localhost staging `127.0.0.1:8898` with root-owned trusted Web Python **run as nonroot** and `--lifespan off` (no observer/writes), using actual retained journals. Previous production Web `127.0.0.1:8877` was read-only for comparison screenshots.

| Gate | Result |
| --- | --- |
| Real 7 coins: MAGIC, KAIA, BAT, ZK, RLC, ALT, LUMIA | PASS |
| Viewports 1440, 1200, 768, 390 px | **28/28** real-data browser cases PASS |
| Milestones per coin | ≤3 all checked |
| Modal stays on `/candidate?symbol=...` | PASS |
| X/Escape close, coin remains selected | PASS |
| RLC/LUMIA `Event sebelumnya` >40 raw events | PASS |
| Source filter to `SONAR_DECISION` | PASS |
| Technical details initially collapsed and expand on click | PASS |
| Historic prices absent/clearly unavailable | PASS |
| Browser JavaScript errors and horizontal overflow | 0 |
| Mock isolated no-history / one-event / three-disjoint-source cases | **3/3 PASS**, counts 0/1/3, no implicit cross-source linkage |
| Modal focus after Escape | PASS; focus returns to Detail |
| Source/code static and targeted regression (P1+P4) | **80/80 PASS**; `node --check` and `git diff --check` PASS |

Production-vs-stage matched MAGIC screenshots captured at four viewports; screenshots intentionally retained **only on VPS** to avoid disclosing live operator/private data into public Git. QA root:

```text
/mnt/spot/ext/tmp/spot-p4-compact-sonar-s2-20261010/
  before-MAGIC-1440.jpg / after-MAGIC-1440.jpg
  before-MAGIC-1200.jpg / after-MAGIC-1200.jpg
  before-MAGIC-768.jpg  / after-MAGIC-768.jpg
  before-MAGIC-390.jpg  / after-MAGIC-390.jpg
  after-MAGIC-modal-mobile-390.jpg
  qa_browser.cjs, s2_browser_qa.json, browser_final2.log
  qa_edges.cjs, edge_results.log
  qa_before_after.cjs, screenshot_receipt.log
  regression_all.log, new_tests.log, uvicorn_final2.log
```

Screenshots and real-data QA demonstrate staging behavior only. Unit tests did not invoke POST/PUT/PATCH or any trading action.

## Boundaries and remaining work

- **S1:** Homepage V4 equal-height 3 panel + 10+10 full Movers and both copy modes, staged PASS; not production.
- **S2:** Existing Candidate Workspace compact history and detail overlay, staged PASS; not production.
- **S3 pending:** Honest Manual Analysis/Perbarui Data UX product acceptance, final focus/no-navigation acceptance, full 7/9 symbol and screenshot set. Root-stage exact combined SHA, final safety/security tests and controlled Web-only cutover require independent operator approval at that time.
- R03 original production service remains `FRESH`; R03 trusted Python and root code closure unmodified.
- Frozen S7 strict-source test remains unwaived, independent from Web UI. P6/S8/Sonar producer/BS/READY/PAPER/BE/LIVE untouched; no order execution or new external data calls.

```text
P4_S2_SOURCE_SHA=e010b6622a005a45353ab3622a5808db0e66f014
P4_S2_STAGED_REGRESSION=80/80_PASS
P4_S2_STAGED_BROWSER=28/28_PASS
P4_S2_EDGE_CASES=3/3_PASS
P4_S2_BEFORE_AFTER_SCREENSHOTS=4_PAIRS_PLUS_MOBILE_MODAL
P4_S2_PRICE_GUARD=HISTORICAL_PRICE_UNAVAILABLE
P4_S2_BROWSER_WRITE_OPERATIONS=NONE
P4_S2_PRODUCTION_CUTOVER=NO
S7_WAIVER=NO
```
