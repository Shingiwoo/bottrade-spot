# BS Dynamic Structural TP Policy — 2026-10-22

## Operator rule (supersedes archived fixed 4% research)
BOTTRADE-SPOT is signal analysis, while BE independently owns execution. The latest operator requirement is **TP levels must follow independently observed structural price lines for each coin, not a global 4% first-target or 2R price-distance floor; the number of distinct price-line targets has no FAST/MEDIUM/SWING quota**. Archived docs, old replay targets and test fixtures imposing those rules do not override this instruction. Stop and invalidation remain structural; stale/consumed TP1 remains a PAPER rejection.

## Source implementation
- `final_target_exit_plan_research_v1.py`: generation-identified Phase6 qualification retains price-filter tick normalization. A causal, as-of-valid active resistance zone produces only actual `bottom`, `base_price`, `top` lines ABOVE entry. Exact opportunity+generation evidence contributes additional targets **only** if `causal_identity_verified=true`, its evidence timestamp and each `known_at` precede evaluation. Deduplicate and sort all legitimate lines, with **no fixed target-count cap**. Synthetic TP1=max(4%,2R), lane FAST3/MEDIUM5/SWING10 and percentage-spaced invented extensions were retired. No valid causal line => `WAIT_STRUCTURAL_TARGET_LEVEL`, not fabricated output. Exit allocation remains independently governed; new evidence cannot silently promote a different exit policy.
- `canonical_signal_dev_paper_v1.py` and its runner: no stale minimum-4%-TP1 or arbitrary RR-distance gate. PAPER still refuses an invalid entry, already-breached structural stop or target consumed by actual execution price. The canonical BS plan remains immutable. No BE action.
- `targets.py`, `targets_v2.py`, `multi_strategy_paper.py`, `telegram_signal_lifecycle_v2.py`: preserve **every structural target** through downstream ladders and lifecycle, rather than truncating targets at 10 or at profile lane count; percentage-based made-up extensions removed.
- Crypto Binance Spot `PRICE_FILTER` `tickSize` is still respected by flooring each observed target to an executable price increment; see official Binance Spot trading exchangeInfo documentation.

## Functional acceptance and bounded deployment
- Targeted tests cover >10 independently sourced structural lines; causal identity/time bounds; 1% first resistance TP; tick dedup; source not found -> WAIT; no 4% PAPER rejection; consumed-target refusal; all target levels preserved in Telegram rendering.
- The previous READY `WLDUSDT` was rejected by old PAPER because 3.3035% to TP1 was less than hardcoded 4.0%. With the new policy, no static 4% test can reject it; any subsequent action must be determined by the **newly qualified structural target plan, current price/stop validity and other live admission checks**. Do not backdate/modify the historical WLD decision or open a PAPER position retroactively.
- Operate only on the same two existing BS/PAPER services, with no new scheduler, no Telegram activation and no BE modifications. Exact-SHA root-owned release and rollback drop-in verification are required before switching source. The current service remains the previous source until explicit deployment proof is recorded.

## Separate limitations
Unlimited *observed structural target lines* does not imply unlimited synthetic future price projections; if a coin only has one causal resistance, there may be only one valid TP. Long alerts may require transport-length formatting independently, but target counts in canonical plan must never be cut for display convenience.
