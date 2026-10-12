"""Synthetic Telegram UDS separation tests: no bot token, Internet or order."""
from __future__ import annotations
import ast
import json
import os
from pathlib import Path
import socket
import threading
from types import SimpleNamespace
import pytest

from screener_v33.spot_v4 import s8_telegram_uds_client_v1 as tg
ROOT=Path(__file__).resolve().parents[1]
SIGNAL=ROOT/"scripts/spot_v4_canonical_signal_dev_paper_v1.py"


def fake_env(socket_path, uid=None):
    return {
        "SPOT_V4_S8_TRUSTED_CODE_ROOT": "/opt/exact/app",
        tg.SOCKET_ENV: str(socket_path),
        tg.BROKER_UID_ENV: str(os.geteuid() if uid is None else uid),
    }


def payload():
    return {"chat_id": "-1001", "message_thread_id": 9,
            "text": "Synthetic test only", "parse_mode": "HTML",
            "disable_web_page_preview": True}


def unix_test_broker(tmp_path, responder):
    path=tmp_path/"notifier.sock"
    server=socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(str(path));os.chmod(path,0o660);tmp_path.chmod(0o750);server.listen(1)
    incoming=[]
    def run():
        try:
            server.settimeout(3)
            c,_=server.accept()
            with c:
                raw=c.recv(8192)
                incoming.append(raw)
                responder(c,raw)
        finally:server.close()
    thread=threading.Thread(target=run,daemon=True);thread.start()
    return path,incoming,thread


def test_positive_synthetic_telegram_unix_no_real_http(monkeypatch,tmp_path):
    monkeypatch.setattr(tg, "DIR", tmp_path)
    def reply(c,raw):
        c.sendall(b'{"ok":true,"result":{"message_id":12345}}\n')
    p,incoming,t=unix_test_broker(tmp_path,reply)
    result=tg.candidate_notify("sendMessage",payload(),delivery_key="a"*64,environment=fake_env(p))
    t.join(timeout=2)
    assert result["result"]["message_id"]==12345
    assert json.loads(incoming[0])["operation"]=="sendMessage"
    assert json.loads(incoming[0])["delivery_key"]=="a"*64
    assert b"bot_token" not in incoming[0].lower()


@pytest.mark.parametrize("operation",["postOrder","deleteMessage","", "SENDMESSAGE"])
def test_unlisted_ops_denied_before_socket(operation):
    with pytest.raises(tg.MarketOnlyRejected):
        tg.candidate_notify(operation,payload(),environment=fake_env("/tmp/notifier.sock"))


def test_invalid_peer_uid_rejected_without_message(monkeypatch,tmp_path):
    monkeypatch.setattr(tg,"DIR",tmp_path)
    p,incoming,t=unix_test_broker(tmp_path,lambda *_:None)
    with pytest.raises(tg.MarketOnlyRejected,match="UID mismatch"):
        tg.candidate_notify("sendMessage",payload(),delivery_key="b"*64,environment=fake_env(p,uid=999999))
    t.join(timeout=2)
    assert incoming==[b""]


@pytest.mark.parametrize("packet",[
    {"bot_token":"FAKE_ONLY"},
    {"api_key":"FAKE_ONLY"},
    {"url":"https://api.telegram.org"},
    {"text":"x"*4097},
])
def test_reject_credentials_and_oversize(packet):
    p=payload();p.update(packet)
    with pytest.raises(tg.MarketOnlyRejected):
        tg.candidate_notify("sendMessage",p,environment=fake_env("/tmp/notifier.sock"))


def script_post_func():
    tree=ast.parse(SIGNAL.read_text())
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)
            and n.name=="_s8_telegram_post")
    namespace={"Any":object}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),
                 str(SIGNAL),"exec"),namespace)
    return namespace["_s8_telegram_post"]


def test_candidate_signal_does_not_send_direct_network(monkeypatch):
    from screener_v33.spot_v4 import s8_telegram_uds_client_v1
    observed=[]
    monkeypatch.setattr(s8_telegram_uds_client_v1,"candidate_notify",
                        lambda op,data,**kwargs: (observed.append((op,kwargs.get("delivery_key"))) or {"ok":True,"result":{"message_id":1}}))
    func=script_post_func()
    func.__globals__.update({
        "_S8_TRUSTED_ROOT": "/opt/exact/app",
        "requests":SimpleNamespace(post=lambda *a,**kw: (_ for _ in ()).throw(AssertionError("HTTPS_FORBIDDEN"))),
    })
    response=func("sendMessage",payload(),"FAKE_ONLY",delivery_key="a"*64)
    assert response.ok is True and response.json()["result"]["message_id"]==1
    assert observed==[("sendMessage","a"*64)]


def test_legacy_telegram_path_preserved_offline():
    recorded=[]
    func=script_post_func()
    func.__globals__.update({
        "_S8_TRUSTED_ROOT":"",
        "requests":SimpleNamespace(post=lambda *a,**kw: recorded.append((a,kw))),
    })
    func("sendMessage",payload(),"FAKE_TEST_TOKEN")
    assert recorded[0][0][0].endswith("/botFAKE_TEST_TOKEN/sendMessage")
    assert recorded[0][1]["json"]["text"]=="Synthetic test only"
