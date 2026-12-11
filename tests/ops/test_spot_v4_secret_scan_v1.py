"""Tests for the export-log secret scanner (N4)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "secret_scan", ROOT / "scripts/ops/spot_v4_secret_scan_v1.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def test_clean_file_passes(tmp_path, capsys):
    path = tmp_path / "clean.md"
    path.write_text("no secrets here\njust a runbook\n")
    assert MODULE.main([str(path)]) == 0
    assert "findings=0" in capsys.readouterr().out


def test_password_assignment_is_found_and_masked(tmp_path, capsys):
    path = tmp_path / "leak.log"
    path.write_text("user: root\npassword: Sup3rS3cretValue\n")
    assert MODULE.main([str(path)]) == 1
    out = capsys.readouterr().out
    assert "PASSWORD_ASSIGN" in out
    assert "Sup3rS3cretValue" not in out
    assert "S" + "*" in out


def test_private_key_and_telegram_token_are_found(tmp_path):
    path = tmp_path / "dump.txt"
    path.write_text(
        "-----BEGIN OPENSSH PRIVATE KEY-----\n"
        "bot123456789:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw\n")
    assert MODULE.main([str(path), "--quiet"]) == 1


def test_directory_walk_skips_git(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text("password = hiddenvalue\n")
    (tmp_path / "ok.md").write_text("clean\n")
    assert MODULE.main([str(tmp_path)]) == 0
