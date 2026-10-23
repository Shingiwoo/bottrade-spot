"""Immutable historical ETF/BTC cases, strictly retrospective."""
from datetime import UTC,datetime,timedelta
import json
import pytest
from spot_v4_web import etf_btc_reaction_v1 as x

def bar(date, close, high, low):
    t=datetime.fromisoformat(date+"T00:00:00+00:00")
    return {"start_ms":int(t.timestamp()*1000),
            "close_ms":int((t+timedelta(days=1)).timestamp()*1000)-1,
            "open":close,"high":high,"low":low,"close":close}

def sample():
    candles=[
        bar("2026-10-19",81938.4,83158,81748.85),
        bar("2026-10-20",83028.15,83439,81200),
        bar("2026-10-21",84093.42,84898,82635.32),
        bar("2026-10-22",81416.09,84377.21,80939.54),
    ]
    history=[{"date":"2026-10-19","ibit_usdm":665.2,"net_usdm":526.7}]
    rows=x._descriptive(history,candles,now=datetime(2026,10,23,10,tzinfo=UTC))
    return rows[0]

def test_oct19_retrospective_peak_and_dip_are_grounded_in_completed_candles():
    c=sample()
    assert c["completed_72h"] is True
    assert c["next_72h_high_usdt"] == 84898
    assert c["next_72h_low_usdt"] == 80939.54
    assert c["next_72h_high_day_utc"] == "2026-10-21"
    assert c["next_72h_low_day_utc"] == "2026-10-22"
    assert c["next_72h_high_pct"] == 3.612
    assert c["peak_to_later_trough_pct"] == -4.663
    assert c["status"] == "RETROSPECTIVE_DESCRIPTIVE_NOT_PUBLICATION_ANCHORED"

def test_immutable_archive_survives_newer_flow_window_and_deduplicates(tmp_path):
    root=tmp_path/"spot_v4_etf_btc_reaction_v1"
    root.mkdir()
    snap={"historical_descriptive":[sample()],"etf_source_hash":"a"*64}
    assert x._archive_historical_cases(root,snap) == 1
    assert x._archive_historical_cases(root,snap) == 0
    archive=x._read_case_archive(root)
    assert len(archive) == 1
    assert archive[0]["metrics"]["ibit_usdm"] == 665.2
    assert archive[0]["publication_timestamp_verified"] is False
    assert archive[0]["decision_authority"] == "NONE"
    assert len(x._read_case_archive(root))==1
    # 15-day rolling window advances; historical case is still retained.
    snap["historical_descriptive"] = []
    assert x._archive_historical_cases(root,snap)==0
    assert len(x._read_case_archive(root))==1

def test_pending_or_partially_closed_case_not_archived(tmp_path):
    c=sample()
    c["completed_72h"]=False
    assert x._archive_historical_cases(tmp_path,
        {"historical_descriptive":[c],"etf_source_hash":"a"*64}) == 0
    assert x._read_case_archive(tmp_path)==[]

def test_tampered_archive_excluded_from_read_model(tmp_path):
    root=tmp_path/"spot_v4_etf_btc_reaction_v1"
    root.mkdir()
    x._archive_historical_cases(root,{"historical_descriptive":[sample()],
                                   "etf_source_hash":"a"*64})
    path=root/"cases/2026-10-19.json"
    doc=json.loads(path.read_text())
    doc["metrics"]["ibit_usdm"]=999999
    path.write_text(json.dumps(doc))
    assert x._read_case_archive(root)==[]

def test_archive_symlink_rejected(tmp_path):
    (tmp_path/"outside").mkdir()
    root=tmp_path/"root"
    root.mkdir()
    (root/"cases").symlink_to(tmp_path/"outside",target_is_directory=True)
    with pytest.raises(x.ReactionError,match="ARCHIVED_CASE_PATH_SYMLINK"):
        x._archive_historical_cases(root,{"historical_descriptive":[sample()],
                                         "etf_source_hash":"a"*64})
