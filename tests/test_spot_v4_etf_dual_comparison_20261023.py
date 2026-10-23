"""Display-only 1D/5D/15D comparison: BlackRock IBIT vs ALL US BTC ETFs.

Explicit October source fixture checks signed flows. No BTC coin purchases or trading.
"""
from __future__ import annotations
import json
from datetime import UTC,datetime
from pathlib import Path

import pytest
from spot_v4_web import etf_flow_radar as etf

# Published Farside Oct 22 actuals in US$ millions (15 trading dates).
TRADING = [
    ("2026-10-02", 158.2, 189.9),
    ("2026-10-05", 69.9, -89.8),
    ("2026-10-06", 122.0, 118.8),
    ("2026-10-07", -207.7, -484.9),
    ("2026-10-08", -5.5, -244.1),
    ("2026-10-09", 22.4, 21.1),
    ("2026-10-12", -65.4, -65.4),
    ("2026-10-13", 65.9, 175.7),
    ("2026-10-14", -110.9, -261.4),
    ("2026-10-15", 16.8, 5.1),
    ("2026-10-16", -71.8, -82.4),
    ("2026-10-19", 665.2, 526.7),
    ("2026-10-20", 29.9, 23.2),
    ("2026-10-21", 235.0, 524.8),
    ("2026-10-22", -254.1, -635.6),
]


def evidence():
    data = {
        "schema": etf.MODEL,
        "as_of_trade_date": TRADING[-1][0],
        "history_15d": [
            {"date": d, "ibit_usdm": b, "net_usdm": all_}
            for d, b, all_ in TRADING
        ],
        "ibit_net_usdm": -254.1, "total_net_usdm": -635.6,
        "net_5d_usdm": 356.7, "net_15d_usdm": -278.3,
        "flow_class": "BROAD_OUTFLOW",
        **etf.NONE,
    }
    data["content_hash"] = etf._hash(data)
    return data


def test_farside_signed_periods_exact():
    result = etf._period_comparison(evidence())
    assert result == {
        "1d": {
            "trading_days": 1, "start_trade_date": "2026-10-22",
            "end_trade_date": "2026-10-22", "ibit_net_usdm": -254.1,
            "all_etf_net_usdm": -635.6, "non_ibit_net_usdm": -381.5
        },
        "5d": {
            "trading_days": 5, "start_trade_date": "2026-10-16",
            "end_trade_date": "2026-10-22", "ibit_net_usdm": 604.2,
            "all_etf_net_usdm": 356.7, "non_ibit_net_usdm": -247.5
        },
        "15d": {
            "trading_days": 15, "start_trade_date": "2026-10-02",
            "end_trade_date": "2026-10-22", "ibit_net_usdm": 669.9,
            "all_etf_net_usdm": -278.3, "non_ibit_net_usdm": -948.2
        },
    }


def test_valid_immutable_evidence_view_adds_periods_without_mutation(tmp_path):
    record=evidence()
    root=tmp_path/"spot_v4_institutional_flow_radar_v1"
    (root/"evidence").mkdir(parents=True)
    evidence_path=root/"evidence"/(record["content_hash"]+".json")
    evidence_path.write_text(json.dumps(record))
    (root/"latest.json").write_text(json.dumps({
        "schema":"SPOT_V4_ETF_FLOW_ACTIVE_V1",
        "evidence_hash":record["content_hash"],
        "as_of_trade_date":"2026-10-22"
    }))
    saved=evidence_path.read_bytes()
    result=etf.read_flow(tmp_path,now=datetime(2026,10,23,6,tzinfo=UTC))
    assert result["status"]=="AVAILABLE"
    assert result["snapshot"]["period_comparison"]["15d"]["ibit_net_usdm"] == 669.9
    assert result["snapshot"]["period_comparison"]["15d"]["all_etf_net_usdm"] == -278.3
    assert result["snapshot"]["content_hash"] == record["content_hash"]
    assert evidence_path.read_bytes()==saved
    assert result["decision_authority"]=="NONE"
    assert result["ready_effect"]=="NONE"
    assert result["execution_effect"]=="NONE"
    stale=etf.read_flow(tmp_path,now=datetime(2026,10,28,6,tzinfo=UTC))
    assert stale["status"]=="STALE"
    assert stale["snapshot"]["period_comparison"]==result["snapshot"]["period_comparison"]


@pytest.mark.parametrize("corrupt", [
    lambda d: d.update(net_5d_usdm=888.1),
    lambda d: d.update(ibit_net_usdm=888.1),
    lambda d: d["history_15d"].pop(),
    lambda d: d["history_15d"][4].update(ibit_usdm=None),
    lambda d: d["history_15d"][5].update(net_usdm=float("inf")),
    lambda d: d["history_15d"][5].update(date="2026-10-02"),
])
def test_fail_closed_for_mismatched_windows(corrupt):
    r=evidence()
    corrupt(r)
    with pytest.raises((etf.SourceUnavailable, TypeError, ValueError)):
        etf._period_comparison(r)


def test_immutable_snapshot_writer_does_not_include_display_only_periods():
    from test_spot_v4_macro_etf_flow_radar_v1 import html_fixture, NOW
    r=etf.build_snapshot(html_fixture(),now=NOW)
    assert "period_comparison" not in r
    assert r["content_hash"]==etf._hash(r)


def test_ui_keeps_1d_5d_15d_ibits_separate():
    from html.parser import HTMLParser
    class IDs(HTMLParser):
        def __init__(self):
            super().__init__()
            self.ids={}
            self.headers=[]
        def handle_starttag(self,tag,attrs):
            attrs=dict(attrs)
            if "id" in attrs:
                assert attrs["id"] not in self.ids
                self.ids[attrs["id"]]=tag
            if tag=="th":
                self.headers.append(attrs.get("scope"))
    folder=Path(__file__).parents[1]/"spot_v4_web"/"static"
    for path, prefix in [("macro.html","macroEtf"),("index.html","macroSummaryEtf")]:
        p=IDs();p.feed((folder/path).read_text())
        if path=="macro.html":
            ids=["macroEtfIbit","macroEtfTotal","macroEtfIbit5d","macroEtf5d",
                 "macroEtfIbit15d","macroEtf15d"]
            assert p.ids["macroEtfIbit15d"]=="strong"
        else:
            ids=["macroSummaryEtfIbit","macroSummaryEtfTotal",
                 "macroSummaryEtfIbit5d","macroSummaryEtfTotal5d",
                 "macroSummaryEtfIbit15d","macroSummaryEtfTotal15d"]
        assert all(x in p.ids for x in ids)
        assert len(set(ids))==6
        assert "row" in p.headers and "col" in p.headers
    for path in ["macro.js","macro-summary-modal.js"]:
        js=(folder/path).read_text()
        assert 'item?.period_comparison' in js
        assert 'windows["15d"].ibit_net_usdm' in js
        assert 'windows["15d"].all_etf_net_usdm' in js
