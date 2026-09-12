import json
from pathlib import Path

import pandas as pd

from screener_v33 import forward_high_mover as fhm


def ticker(price, change=0.0):
    return [{"symbol":"TESTUSDT","lastPrice":str(price),"priceChangePercent":str(change),"quoteVolume":"1000000"}]


def test_first_discovery_freezes_price_from_same_cycle(tmp_path, monkeypatch):
    path=tmp_path/"forward.json"
    monkeypatch.setitem(fhm.CONFIG,"FORWARD_HIGH_MOVER_AUDIT_ENABLED",True)
    monkeypatch.setitem(fhm.CONFIG,"FORWARD_AUDIT_CHECKPOINT_MINUTES",120)
    monkeypatch.setitem(fhm.CONFIG,"FORWARD_AUDIT_HORIZON_HOURS",24.0)

    fhm.update_forward_high_mover_tracker(
        ticker(1.00, -2.0), [], [],
        observed_at=pd.Timestamp("2026-09-12T00:01:00Z"), path=path,
    )
    candidate=[{"symbol":"TESTUSDT","status":"WAIT_TRIGGER","score":1.0}]
    fhm.update_forward_high_mover_tracker(
        ticker(1.10, 3.5), candidate, [],
        observed_at=pd.Timestamp("2026-09-12T00:05:00Z"), path=path,
    )

    state=json.loads(path.read_text())
    row=next(iter(state["active"].values()))
    assert row["checkpoint_price"] == 1.0
    assert row["first_discovered_at"] == "2026-09-12T00:05:00+00:00"
    assert row["first_discovered_price"] == 1.1
    assert row["first_discovered_change_24h_pct"] == 3.5
