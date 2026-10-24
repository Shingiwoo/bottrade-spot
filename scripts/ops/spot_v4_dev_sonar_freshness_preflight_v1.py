"""Deny Sonar writer when exact real BS producer market evidence is old.

Development-only; does not confer READY, trading, or Micro authority.
"""
from __future__ import annotations

from datetime import datetime,timezone
from pathlib import Path
import json

BS = Path('/var/lib/bottrade-spot-s8/bs/research')
UNIFIED = BS/'spot_v4_unified_opportunity_v1/latest.json'
ROTATION = BS/'spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json'
# BS runs Fresh Rotation before Unified Opportunity in a long sequential job.
# OnSuccess can fire 10+ minutes after initial source capture.
MAX_AGE_SECONDS = 1800
MAX_STAGE_GAP_SECONDS = 600


def _stamp(raw: object) -> datetime:
    if not isinstance(raw,str):raise ValueError('MISSING_REAL_SOURCE_TIME')
    value=datetime.fromisoformat(raw.replace('Z','+00:00'))
    if value.tzinfo is None:raise ValueError('MISSING_SOURCE_TIMEZONE')
    return value.astimezone(timezone.utc)


def qualified(unified: dict,rotation: dict,*,now: datetime) -> bool:
    if unified.get('model') != 'SPOT_V4_UNIFIED_OPPORTUNITY_V1':
        return False
    if unified.get('execution_effect') != 'NONE':
        return False
    if not isinstance(unified.get('opportunities'),list):
        return False
    try:
        a=_stamp(unified.get('evaluated_at'))
        b=_stamp((rotation.get('metadata') or {}).get('captured_at_utc'))
        age_a=(now-a).total_seconds()
        age_b=(now-b).total_seconds()
    except (ValueError,TypeError,AttributeError):
        return False
    return (0<=age_a<=MAX_AGE_SECONDS and 0<=age_b<=MAX_AGE_SECONDS
            and 0 <= (a-b).total_seconds() <= MAX_STAGE_GAP_SECONDS)


def main() -> int:
    try:
        for path in (UNIFIED,ROTATION):
            if not path.is_file() or path.is_symlink():
                raise ValueError('SOURCE_NOT_APPROVED')
        u=json.loads(UNIFIED.read_text())
        r=json.loads(ROTATION.read_text())
        if not qualified(u,r,now=datetime.now(timezone.utc)):
            raise ValueError('SOURCE_STALE_OR_UNTRUSTED')
    except (ValueError,KeyError,TypeError,OSError):
        print('DEV_SONAR_SOURCE_FRESHNESS_HOLD')
        return 1
    print('DEV_SONAR_CURRENT_BS_INPUT_ACCEPTED')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
