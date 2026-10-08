"""S8R-4F statically inspect source, never perform runtime exchange calls."""
from __future__ import annotations

import contextlib
import importlib.util
from io import StringIO
import json
import pathlib
import sys
import tempfile
from unittest.mock import patch

MODULE_PATH = pathlib.Path(__file__).resolve().parents[1] / "scripts/spot_v4_s8_exchange_order_boundary_readonly_v1.py"
spec = importlib.util.spec_from_file_location("s8r4f_order_boundary", MODULE_PATH)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


def _sample(root: pathlib.Path, *, trade: bool = False, dynamic: bool = False, shell: bool = False):
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    (root / "screener_v33" / "spot_v4").mkdir(parents=True, exist_ok=True)
    source = (
        "from screener_v33.spot_v4.safe import marker\n"
        "RUNNER = 'safe_runner.py'\n"
        "def runner():\n"
        "  import subprocess\n"
        "  subprocess.run(['python3', RUNNER])\n"
    )
    if dynamic:
        source += "  import requests\n  requests.post('https://dynamic.example/any')\n"
    (root / audit.ENTRYPOINTS[0]).write_text(source)
    (root / audit.ENTRYPOINTS[1]).write_text(
        "import requests\n"
        "def send():\n"
        "  return requests.post(f'https://api.telegram.org/bot{1}/sendMessage')\n"
    )
    (root / "screener_v33/spot_v4/safe.py").write_text("marker = 'SAFE'\n")
    (root / "scripts/safe_runner.py").write_text(
        "ORDER_ENDPOINT = '/api/v3/order'\n" if trade else "MODE = 'PAPER'\n"
    )
    if shell:
        (root / audit.ENTRYPOINTS[0]).write_text(source + "SHELL = 'nested.sh'\n")
        (root / "scripts/nested.sh").write_text("python3 scripts/safe_runner.py\n")


def test_safe_fixture_is_still_never_deploy_authorized():
    with tempfile.TemporaryDirectory(prefix="s8r4f_") as d:
        p=pathlib.Path(d);_sample(p)
        r=audit.inspect(p)
    assert r["verdict"] == "INCONCLUSIVE_STATIC_EVIDENCE_ONLY_NO_DEPLOY"
    assert r["deployment_acceptance"] == "NOT_AUTHORIZED"
    assert r["scanned_files"] == 4
    assert r["telegram_post_calls_identified"] == 1
    assert not r["explicit_trade_endpoint_literals"]
    assert r["transitive_order_capability"] == "NOT_ATTESTED"
    assert r["calls_exchange"] is False


def test_order_endpoint_literal_requires_review():
    with tempfile.TemporaryDirectory(prefix="s8r4f_") as d:
        p=pathlib.Path(d);_sample(p,trade=True)
        r=audit.inspect(p)
    assert r["explicit_trade_endpoint_literals"][0]["file"] == "scripts/safe_runner.py"
    assert r["deployment_acceptance"] == "NOT_AUTHORIZED"


def test_dynamic_network_call_is_unresolved():
    with tempfile.TemporaryDirectory(prefix="s8r4f_") as d:
        p=pathlib.Path(d);_sample(p,dynamic=True)
        r=audit.inspect(p)
    assert r["dynamic_call_counts"]["requests.post"] == 1
    assert r["dynamic_call_counts"]["subprocess.run"] == 1


def test_shell_source_marks_inconclusive():
    with tempfile.TemporaryDirectory(prefix="s8r4f_") as d:
        p=pathlib.Path(d);_sample(p,shell=True)
        r=audit.inspect(p)
    assert any(x["reason"] == "SHELL_RUNTIME_UNRESOLVED" for x in r["unresolved"])
    assert r["transitive_order_capability"] == "NOT_ATTESTED"


def test_missing_entrypoint_does_not_pass():
    with tempfile.TemporaryDirectory(prefix="s8r4f_") as d:
        r=audit.inspect(pathlib.Path(d))
    assert r["scanned_files"] == 0
    assert r["unresolved_count"] == 2
    assert r["deployment_acceptance"] == "NOT_AUTHORIZED"


def test_truncated_graph_fails_closed():
    with tempfile.TemporaryDirectory(prefix="s8r4f_") as d:
        p=pathlib.Path(d);_sample(p)
        r=audit.inspect(p,max_files=1)
    assert r["traversal_truncated"]
    assert r["deployment_acceptance"] == "NOT_AUTHORIZED"


def test_explicit_trade_client_method_is_captured():
    with tempfile.TemporaryDirectory(prefix="s8r4f_") as d:
        p=pathlib.Path(d);_sample(p)
        with (p/audit.ENTRYPOINTS[1]).open("a") as f:
            f.write("\ndef maybe():\n  return exchange.create_order(symbol='BTCUSDT')\n")
        r=audit.inspect(p)
    assert r["explicit_trade_client_methods"][0]["method"] == "exchange.create_order"


def test_main_never_zero_and_avoids_secret_output():
    with tempfile.TemporaryDirectory(prefix="s8r4f_") as d:
        p=pathlib.Path(d);_sample(p)
        with patch.object(sys,"argv",["readonly-order-audit","--app-root",str(p)]), \
             contextlib.redirect_stdout(StringIO()) as out:
            rc=audit.main()
        report=json.loads(out.getvalue())
    assert rc == 4
    assert report["deployment_acceptance"] == "NOT_AUTHORIZED"
    assert report["calls_exchange"] is False
