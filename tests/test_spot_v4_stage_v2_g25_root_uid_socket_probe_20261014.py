"""Root test must NOT run from unprivileged SentinelX or alter production."""
from __future__ import annotations
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
PROBE=ROOT/"scripts/ops/spot_v4_s8_p1_g25_root_uid_socket_probe_20261014.py"

def test_refuses_to_self_elevate_or_provision_protected_paths():
    src=PROBE.read_text()
    for value in ("os.geteuid()!=0","socket.SOCK_SEQPACKET",
                  "SO_PEERCRED","SCM_CREDENTIALS","SO_PEERPIDFD_LINUX",
                  "listener.close()",
                  "os.setgid(973)","os.setuid(979)","0o710","0o660",
                  "0o600","TemporaryDirectory","G25_PRODUCTION_ROOT_BROKER_ATTESTED=NO"):
        assert value in src
    assert "/var/lib/bottrade" not in src
    assert "/etc/bottrade" not in src
    assert "systemctl" not in src
    assert "subprocess" not in src

def test_unprivileged_invocation_refuses_without_file_writes():
    assert os.geteuid()!=0
    result=subprocess.run([sys.executable,"-I",str(PROBE)],
                          capture_output=True,text=True,timeout=4)
    assert result.returncode==3
    assert result.stdout.strip()=="G25_ROOT_UID_SOCKET_PROBE=REQUIRES_UID0"
