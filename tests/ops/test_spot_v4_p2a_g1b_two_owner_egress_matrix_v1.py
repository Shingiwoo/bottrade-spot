"""Adversarial original two-owner Gate A Spot/Futures/Telegram audit tests."""
from __future__ import annotations

import ast
import inspect

import pytest

from scripts.ops.spot_v4_p2a_g1b_two_owner_egress_matrix_v1 import (
    MODEL, WEIGHTS, closure, direct_http_function_edges, http_source_class,
    inventory, script_edges, string_literals,
)


def test_literal_child_graph_counts_only_existing_files():
    trees={
        "unified.py":ast.parse("x='one.py'"),
        "one.py":ast.parse("x='two.py'"),
        "two.py":ast.parse("x='ignored.py'"),
    }
    edges=script_edges(trees)
    assert closure(edges,"unified.py")=={"unified.py","one.py","two.py"}
    assert "ignored.py" not in closure(edges,"unified.py")


def test_dynamic_child_name_must_not_be_classified_as_static_complete():
    trees={
        "unified.py":ast.parse("x='one'+'.py'"),
        "one.py":ast.parse("pass"),
    }
    assert closure(script_edges(trees),"unified.py")=={"unified.py"}


def test_unknown_entry_blocks():
    with pytest.raises(ValueError,match="ORIGINAL_ENTRYPOINT_MISSING"):
        closure({}, "unified.py")


def test_telegram_post_not_mislabeled_as_binance_spot():
    source='''import requests
def send(token):
    return requests.post(f"https://api.telegram.org/bot{token}/sendMessage")
'''
    r=http_source_class(ast.parse(source))
    assert r["outbound_calls"]==[
        {"line":3,"operation":"requests.post",
         "classification":"TELEGRAM_OUT_OF_SPOT_SCOPE"}
    ]
    assert r["spot_endpoint_literals"]==[]


def test_major_mover_spot_price_separated_from_futures_weight_scope():
    source='''BINANCE_SPOT = "https://api.binance.com"
BINANCE_FUTURES = "https://fapi.binance.com"
def fetch():
    _http(BINANCE_SPOT,"/api/v3/ticker/price",symbol="BTCUSDT")
    _http(BINANCE_FUTURES,"/fapi/v1/premiumIndex",symbol="BTCUSDT")
    _http(unknown_base,computed_path)
'''
    tree=ast.parse(source)
    result=direct_http_function_edges(tree)
    assert result["resolved_literal_http_calls"]==[
        {"line":4,"scope":"BINANCE_SPOT_PUBLIC",
         "path":"/api/v3/ticker/price"},
        {"line":5,"scope":"BINANCE_FUTURES_SEPARATE_BUDGET",
         "path":"/fapi/v1/premiumIndex"},
        {"line":6,"scope":"DYNAMIC_HTTP_UNKNOWN"},
    ]
    r=http_source_class(tree)
    assert r["spot_endpoint_literals"]==["/api/v3/ticker/price"]
    assert r["futures_endpoint_literals"]==["/fapi/v1/premiumIndex"]
    assert r["futures_origin_literals"]==["https://fapi.binance.com"]


def test_dynamic_http_never_given_spot_weight_or_permit():
    t=ast.parse('''def run(base,route):
    _http(base, route, symbol="BTCUSDT")
''')
    r=direct_http_function_edges(t)
    assert r["unresolved_http_calls"]==1
    assert "weight" not in str(r)


def test_request_weight_reference_explicitly_parameter_dependent():
    assert "no symbol=80" in WEIGHTS["/api/v3/ticker/24hr"]
    assert "symbol=2" in WEIGHTS["/api/v3/ticker/price"]
    assert "capped" in WEIGHTS["/api/v3/ticker"]
    assert "limit" in WEIGHTS["/api/v3/depth"]
    assert "/api/v3/ticker/price" in WEIGHTS


def test_http_unclassified_unknown_stays_unknown():
    t=ast.parse('''import requests
def x(url):
    return requests.get(url)
''')
    data=http_source_class(t)
    assert data["outbound_calls"][0]["classification"]=="UNKNOWN_OTHER_NETWORK"


def test_only_original_app_may_be_audited(tmp_path):
    with pytest.raises(ValueError,match="ONLY_ORIGINAL_APP_PERMITTED"):
        inventory(tmp_path)


def test_source_audit_has_no_live_egress_service_mutations():
    import scripts.ops.spot_v4_p2a_g1b_two_owner_egress_matrix_v1 as module
    src=inspect.getsource(module)
    assert MODEL in src
    for forbidden in (
        "requests.get(", "requests.post(", "urllib.request.urlopen(",
        "socket.socket(", "create_order(", "systemctl restart",
        "systemctl start", "pip install", "git push", "git fetch",
    ):
        assert forbidden not in src
    for fail_closed in ('"global_weight_governor_installed": False',
                        '"g1b_owner_coverage_accepted": False',
                        '"four_coin_pilot_authorized": False',
                        '"new_binance_requests": 0'):
        assert fail_closed in src


def test_literal_identifier_preserves_spot_paths_only():
    t=ast.parse('''a="/api/v3/klines"
b="/fapi/v1/premiumIndex"
c="/api/v3/order"
''')
    assert string_literals(t)=={"/api/v3/klines","/fapi/v1/premiumIndex","/api/v3/order"}
