"""Root-only recursive state/ledger inventory synthetic tests. No real state reads."""
from __future__ import annotations
import importlib.util
from pathlib import Path
import hashlib
import json
import types

import pytest

SRC=Path(__file__).resolve().parents[1] / "scripts/ops/spot_v4_s8_recursive_state_ledger_readonly_inventory_v1.py"


def module():
    spec=importlib.util.spec_from_file_location("s8_recursive_inventory",SRC)
    assert spec and spec.loader
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def test_recursive_inventory_sees_nested_ledger_telegram_dedup_without_content(tmp_path):
    m=module()
    p=tmp_path/"state";p.mkdir()
    (p/"telegram").mkdir()
    (p/"events").mkdir()
    (p/"telegram"/"messages.json").write_text("FAKE ONLY")
    (p/"events"/"events.jsonl").write_text('{"FAKE":true}\n')
    (p/"ready_feed.json").write_text("{}")
    row=m.scan_tree(p)
    assert row["complete"] is True
    assert row["file_count"]==3
    assert set(row["nested_subdirectories"])=={"telegram","events"}
    assert "telegram/messages.json" in row["dedup_like_files"]
    assert "events/events.jsonl" in row["ledger_like_files"]
    assert row["total_file_bytes"]>0


def test_missing_root_is_not_reported_as_complete(tmp_path):
    m=module();r=m.scan_tree(tmp_path/"missing")
    assert r["exists"] is False and r["complete"] is False
    assert r["errors"]==["ROOT_MISSING_OR_INACCESSIBLE"]


def test_symlink_not_followed_and_inventory_incomplete(tmp_path):
    m=module();p=tmp_path/"state";p.mkdir()
    (p/"events.jsonl").write_text("FAKE")
    (p/"private").symlink_to("/etc/passwd")
    row=m.scan_tree(p)
    assert row["symlinks_or_nonregular"]==1
    assert row["complete"] is False
    assert row["file_count"]==1


def test_hardlinked_ledger_detected(tmp_path):
    m=module();p=tmp_path/"state";p.mkdir()
    a=p/"events.jsonl";a.write_text("FAKE")
    (p/"duplicate.jsonl").hardlink_to(a)
    row=m.scan_tree(p)
    assert row["hardlinked_files"]==2
    assert row["complete"] is False


def test_bounded_metadata_scan_fails_closed(monkeypatch,tmp_path):
    m=module();p=tmp_path/"state";p.mkdir()
    for i in range(4):(p/f"{i}.jsonl").write_text("FAKE")
    monkeypatch.setattr(m,"MAX_ENTRIES",2)
    row=m.scan_tree(p)
    assert row["complete"] is False and row["errors"]


def test_root_refuses_nonroot_without_scan(monkeypatch,capsys):
    m=module()
    monkeypatch.setattr(m.os,"geteuid",lambda:994)
    monkeypatch.setattr(m,"collect",lambda:(_ for _ in ()).throw(AssertionError("must not collect")))
    assert m.main()==40
    assert json.loads(capsys.readouterr().out)["cutover_authorized"] is False


def test_root_json_can_never_approve_cutover(monkeypatch,capsys):
    m=module()
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    monkeypatch.setattr(m,"collect",lambda:{"cutover_authorized":False,
        "verdict":"BLOCKED_NO_S8_PAPER_CUTOVER","rollback_restore_tested":False})
    assert m.main()==4
    out=json.loads(capsys.readouterr().out)
    assert out["cutover_authorized"] is False
    assert out["rollback_restore_tested"] is False
