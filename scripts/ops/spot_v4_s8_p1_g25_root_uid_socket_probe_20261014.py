#!/usr/bin/env python3
"""G2.5 operator-run ROOT EPHEMERAL UID0 vs spotv4bs UID979 SEQPACKET probe.

No repo imports, server daemon, signature, market input, services, production
paths, orders, or approval marker. Requires explicit operator sudo action.
Root creates a PRIVATE /tmp temporary directory, listens on a root-owned
group-connectable AF_UNIX SOCK_SEQPACKET and forks a child that drops to
spotv4bs UID/GID before connecting. Root verifies SO_PEERCRED and per-message
SCM_CREDENTIALS; UID979 cannot open root-only ledger for writing.
"""
from __future__ import annotations

import grp
import os
import pwd
import select
import socket
import stat
import struct
import tempfile
from pathlib import Path

CRED=struct.Struct("3i")
FRAME=b'{"probe":"WATCH_ONLY_UID979"}\n'
ACK=b'WATCH_ONLY_VERIFIED\n'
READY=b'ROOT_LISTENER_CREDENTIALS_ARMED\n'
SO_PEERPIDFD_LINUX=77  # Linux x86_64, kernel 6.5+, matching T11 contract


def main() -> int:
    if os.geteuid()!=0 or os.getuid()!=0:
        print("G25_ROOT_UID_SOCKET_PROBE=REQUIRES_UID0")
        return 3
    if os.uname().sysname!="Linux":
        print("G25_ROOT_UID_SOCKET_PROBE=LINUX_REQUIRED")
        return 4
    user=pwd.getpwnam("spotv4bs")
    group=grp.getgrnam("spotv4bs")
    if user.pw_uid!=979 or user.pw_gid!=973 or group.gr_gid!=973:
        print("G25_ROOT_UID_SOCKET_PROBE=IDENTITY_MISMATCH")
        return 5
    with tempfile.TemporaryDirectory(prefix="bsg25-root-only-",dir="/tmp") as tmp:
        root=Path(tmp)
        os.chown(root,0,973)
        os.chmod(root,0o710)
        ledger=root/"native_ledger"
        fd=os.open(ledger,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        try:
            os.write(fd,b"WATCH_ONLY_NOT_NATIVE_RECEIPT\n")
            os.fsync(fd)
        finally:
            os.close(fd)
        path=root/"broker.sock"
        with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as listener:
            listener.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
            listener.settimeout(4)
            listener.bind(str(path))
            os.chown(path,0,973,follow_symlinks=False)
            os.chmod(path,0o660,follow_symlinks=False)
            st=os.stat(path,follow_symlinks=False)
            assert stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==973
            listener.listen(1)
            child=os.fork()
            if child==0:
                try:
                    # The producer may not retain a broker listening FD
                    # inherited across fork; only the client connect path.
                    listener.close()
                    os.setgroups([])
                    os.setgid(973)
                    os.setuid(979)
                    try:
                        wfd=os.open(ledger,os.O_WRONLY|os.O_APPEND|os.O_NOFOLLOW)
                    except PermissionError:
                        pass
                    else:
                        os.close(wfd)
                        os._exit(9)
                    with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as s:
                        s.settimeout(3)
                        s.connect(str(path))
                        # Do not send until root has enabled SO_PASSCRED on
                        # the accepted descriptor; no ancillary timing race.
                        if s.recv(128)!=READY:
                            os._exit(13)
                        s.sendall(FRAME)
                        if s.recv(128)!=ACK:
                            os._exit(10)
                    os._exit(0)
                except BaseException:
                    os._exit(11)
            pidfd=-1
            result=False
            try:
                conn,_=listener.accept()
                with conn:
                    conn.settimeout(3)
                    conn.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
                    conn.sendall(READY)
                    identity=conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,CRED.size)
                    pid,uid,gid=CRED.unpack(identity)
                    pidfd_raw=conn.getsockopt(socket.SOL_SOCKET,SO_PEERPIDFD_LINUX,struct.calcsize("i"))
                    pidfd=struct.unpack("i",pidfd_raw)[0]
                    data,cmsgs,flags,_=conn.recvmsg(4096,socket.CMSG_SPACE(CRED.size))
                    if (pid!=child or uid!=979 or gid!=973 or data!=FRAME
                            or flags & (socket.MSG_TRUNC|socket.MSG_CTRUNC)
                            or len(cmsgs)!=1
                            or cmsgs[0][0]!=socket.SOL_SOCKET
                            or cmsgs[0][1]!=socket.SCM_CREDENTIALS
                            or CRED.unpack(cmsgs[0][2])!=(child,979,973)):
                        raise RuntimeError("KERNEL_CREDENTIAL_OR_FRAME_MISMATCH")
                    watcher=select.poll()
                    watcher.register(pidfd,select.POLLIN|select.POLLHUP|select.POLLERR)
                    if watcher.poll(0):
                        raise RuntimeError("PEER_EXITED_BEFORE_ATTESTATION")
                    conn.sendall(ACK)
                    result=True
            finally:
                if pidfd>=0:
                    os.close(pidfd)
                _,status=os.waitpid(child,0)
            if not result or not os.WIFEXITED(status) or os.WEXITSTATUS(status)!=0:
                print("G25_ROOT_UID_SOCKET_PROBE=FAIL")
                return 12
    print("G25_EPHEMERAL_ROOT_UID979_SEQPACKET=PASS")
    print("G25_PRODUCTION_ROOT_BROKER_ATTESTED=NO")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
