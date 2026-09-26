# Spot V4 Live Monitor Sonar Watch V1

Date: 2026-09-26
Status: PRESENTATION-ONLY

## Purpose

Expose Unified Attention Sonar directly on Live Monitor so the operator does not need to open the dedicated Sonar page to see the strongest current pre-READY attention pulses.

## Layout

The previous 8-card single metric row is reflowed into a two-column summary area:

- left: 4 primary metric cards on the first row and 4 operational metric cards directly below;
- right: `Sonar Watch · Top 8`, spanning the same summary area.

Primary row:

- Captured
- Universe
- Prefilter
- D1/4H Qualified

Secondary row:

- 1H Flow Pool
- Top Rotation
- Open Positions
- Observation Active

## Sonar ranking

Live Monitor fetches the lightweight read-only endpoint with `pulse_only=true` and displays at most 8 meaningful pulse rows.

Ranking is deterministic:

1. `sonar_pulse_count` descending;
2. `attention_score` descending;
3. `last_seen_at` newest first.

There is no x4 gate. x1 is eligible for display. The list continuously changes on the existing Live Monitor refresh cycle as meaningful pulse counts and scores change.

Columns:

- rank
- coin
- Sonar xN
- attention score
- Sonar state

Clicking a row opens the dedicated `/sonar` page for full evidence/forward detail.

## Safety / authority

CHANGE_TYPE = PRESENTATION_ONLY
SONAR_AUTHORITY = NONE
CANONICAL_READY_CHANGE = NO
PAPER_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
NEW_MARKET_REQUEST = NO

Sonar failure is isolated: if `/api/v2/sonar` is unavailable, the canonical Live Monitor continues to render and only the Sonar card reports unavailable.

## Validation

- Web targeted regression: 12/12 PASS;
- `app.js` syntax: PASS;
- duplicate DOM IDs: 0;
- staged `/` HTTP: 200;
- staged Sonar API: 200;
- static app.js/app.css immutable-cache: PASS;
- current staged pulse rows: 8/8 visible.

Staged ranking example at validation time:

- 币安人生USDT x3;
- HOMEUSDT x2;
- OGUSDT x2;
- RESOLVUSDT x1;
- AIGENSYNUSDT x1;
- MANTRAUSDT x1;
- GRAMUSDT x1;
- TRUMPUSDT x1.
