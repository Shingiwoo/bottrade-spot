"""Independent W43 review and W44 preview packet, read-only, no live calls.

This is an analyst snapshot with sources and explicit delay gates, not a
canonical M1 baseline, M2 official event, M3 reaction or M7 revision.
It does not fetch Binance or alter any trading/market services.
"""
from __future__ import annotations
from datetime import UTC,datetime
from hashlib import sha256
from pathlib import Path
from typing import Any
import json,re

MODEL="SPOT_V4_WEEKEND_MACRO_UPDATE_V1"
ROOT="spot_v4_weekend_macro_update_v1"
NONE={"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE","presentation_only":True}
def _hash(o:dict[str,Any])->str:
    d=dict(o);d.pop("content_hash",None)
    return sha256(json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def _read(path:Path,root:Path)->dict[str,Any]|None:
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size>130000:return None
        if not path.resolve().is_relative_to(root.resolve()):return None
        d=json.loads(path.read_text(encoding="utf-8"))
        return d if isinstance(d,dict) else None
    except (OSError,UnicodeError,ValueError):return None

def read(root:Path|str,*,now:datetime|None=None)->dict[str,Any]:
    t=now or datetime.now(UTC)
    blank={"status":"UNAVAILABLE","reason":"NO_VERIFIED_WEEKEND_PACKET","snapshot":None,**NONE}
    folder=Path(root)/ROOT
    if folder.is_symlink() or not folder.is_dir() or t.utcoffset() is None:return blank
    latest=_read(folder/"latest.json",folder)
    if not latest or latest.get("schema")!="SPOT_V4_WEEKEND_MACRO_LATEST_V1":return blank
    sha=latest.get("evidence_hash")
    if not isinstance(sha,str) or re.fullmatch(r"[a-f0-9]{64}",sha) is None:return blank
    record=_read(folder/"evidence"/(sha+".json"),folder)
    if not record or record.get("schema")!=MODEL or record.get("content_hash")!=sha or _hash(record)!=sha:return blank
    if any(record.get(k)!=v for k,v in NONE.items()):return blank
    if record.get("week_review")!="2026-10-19/2026-10-25" or record.get("next_week_preview")!="2026-10-26/2026-11-01":
        return blank
    if record.get("canonical_m1_mutated") is not False or record.get("m7_revision_published") is not False:return blank
    try:
        created=datetime.fromisoformat(record["created_at_utc"])
        observed=datetime.fromisoformat(record["btc_snapshot"]["observation_not_after_utc"])
        if created.tzinfo is None or observed.tzinfo is None or created>t or observed>created:
            return blank
        age=(t-observed).total_seconds()
        if age<0:return blank
    except (TypeError,ValueError,KeyError):return blank
    if t.date().isoformat()>"2026-11-02":
        return {"status":"STALE","reason":"W44_PREVIEW_OUTDATED","snapshot":record,**NONE}
    if age>4*3600:
        return {"status":"STALE","reason":"BTC_PRICE_SNAPSHOT_OVER_4H","snapshot":record,**NONE}
    return {"status":"AVAILABLE","reason":None,"snapshot":record,**NONE}
