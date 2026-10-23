"""Four narrow no-network acceptance checks for opt-in exclusive Web UDS."""
import base64
import json
import os
from pathlib import Path
import socket
import threading
from urllib.request import Request

import pytest

from spot_v4_web import g1b_governed_rest_uds_client_v1 as uds
from spot_v4_web import g1b_spot_rest_sender_telemetry_v1 as web

URL="https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT&symbolStatus=TRADING"


@pytest.fixture(autouse=True)
def reset(monkeypatch):
    monkeypatch.setenv("SPOT_V4_G1B_WEB_REST_BACKOFF","1")
    monkeypatch.setenv("SPOT_V4_G1B_WEB_REST_TELEMETRY","0")
    monkeypatch.delenv("SPOT_V4_G1B_WEB_REST_TRANSPORT", raising=False)
    monkeypatch.setattr(web,"_local_blocked_until_mono",0.0)


def test_direct_default_unchanged():
    assert web.observed_public_urlopen(Request(URL),timeout=3,
        opener=lambda *_a,**_kw:"DIRECT_UNCHANGED")=="DIRECT_UNCHANGED"


def test_governed_unavailable_denies_without_direct_fallback(monkeypatch):
    monkeypatch.setenv("SPOT_V4_G1B_WEB_REST_TRANSPORT","governed_uds")
    monkeypatch.setattr(uds,"UDS_SOCKET","/tmp/this-governor-uds-must-not-exist-913730.sock")
    with pytest.raises(uds.WebGovernorUnavailable):
        web.observed_public_urlopen(Request(URL),timeout=3,
            opener=lambda *_a,**_kw:pytest.fail("DIRECT_REST_BYPASS"))


def test_web_uds_returns_real_urllib_style_response(monkeypatch,tmp_path):
    path=tmp_path/"market.sock"
    listener=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
    listener.bind(str(path));listener.listen(1)
    errors=[]
    def server():
        try:
            c,_=listener.accept()
            with c:
                request=c.recv(4096)
                packet=json.loads(request)
                assert packet=={"method":"GET","path":"/api/v3/ticker/price",
                                "params":{"symbol":"BTCUSDT","symbolStatus":"TRADING"}}
                doc={"status":200,
                    "headers":{"Content-Type":"application/json",
                               "X-MBX-USED-WEIGHT-1M":"100"},
                    "body":base64.b64encode(b'{"symbol":"BTCUSDT","price":"1.23"}').decode()}
                c.sendall(json.dumps(doc).encode()+b"\n")
        except Exception as e:errors.append(e)
        finally:listener.close()
    thread=threading.Thread(target=server,daemon=True);thread.start()
    monkeypatch.setattr(uds,"UDS_SOCKET",str(path))
    monkeypatch.setattr(uds,"BROKER_UID",os.getuid())
    monkeypatch.setenv("SPOT_V4_G1B_WEB_REST_TRANSPORT","governed_uds")
    with web.observed_public_urlopen(Request(URL),timeout=3,
            opener=lambda *_a,**_kw:pytest.fail("DIRECT_REST_BYPASS")) as response:
        assert response.status==200
        assert response.geturl()==URL
        assert response.headers.get("X-MBX-USED-WEIGHT-1M")=="100"
        assert json.load(response)["price"]=="1.23"
    thread.join(timeout=2)
    assert not errors


def test_signed_or_duplicate_query_rejected_before_socket():
    for url in [
      "https://api.binance.com/api/v3/order?symbol=BTCUSDT",
      URL+"&signature=abc",
      URL+"&symbol=ETHUSDT",
      "http://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT",
    ]:
        with pytest.raises(uds.WebGovernorUnavailable):
            uds.approved_public_request(Request(url))
