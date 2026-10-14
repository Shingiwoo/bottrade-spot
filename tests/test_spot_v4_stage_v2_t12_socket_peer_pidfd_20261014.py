"""T12: kernel socket peer PIDFD prevents late PID lookup / process reuse."""
from pathlib import Path
import os
import socket
import struct
import pytest
from test_spot_v4_stage_v2_t11_kernel_peer_identity_20261014 import M,pair,REPO


def test_real_socket_peer_kernel_pidfd_tracks_actual_pid():
    with pair() as (a,b):
        fd=M._socket_peer_pidfd(b,os.getpid())
        try:
            assert fd >= 0
            assert str(os.getpid()).encode() in Path('/proc/self/fdinfo/'+str(fd)).read_bytes()
        finally:
            os.close(fd)


def test_real_peer_wrong_pid_fails_closed_and_does_not_leak_fd():
    with pair() as (a,b):
        before=len(os.listdir('/proc/self/fd'))
        with pytest.raises(M.PeerIdentityRejected,match='PEERPIDFD_PEER_MISMATCH'):
            M._socket_peer_pidfd(b,os.getpid()+1234)
        assert len(os.listdir('/proc/self/fd'))==before


class BadPeer:
    def __init__(self,value=None,error=None):
        self.value=value
        self.error=error
    def getsockopt(self,*args):
        if self.error is not None:
            raise self.error
        return self.value


@pytest.mark.parametrize('value,code',[
    (b'','PEERPIDFD_BAD_RESULT'),
    (b'x'*3,'PEERPIDFD_BAD_RESULT'),
    (struct.pack('=i',-1),'PEERPIDFD_BAD_DESCRIPTOR'),
    (0,'PEERPIDFD_BAD_RESULT'),
])
def test_absent_malformed_or_negative_socket_peerpidfd_is_denied(value,code):
    with pytest.raises(M.PeerIdentityRejected,match=code):
        M._socket_peer_pidfd(BadPeer(value=value),os.getpid())


def test_unavailable_kernel_option_is_denied_without_unsafe_pid_lookup():
    with pytest.raises(M.PeerIdentityRejected,match='SO_PEERPIDFD_UNAVAILABLE'):
        M._socket_peer_pidfd(BadPeer(error=OSError(92,'no sockopt')),os.getpid())


def test_non_pidfd_fd_is_rejected_and_closed():
    fd=os.open('/dev/null',os.O_RDONLY)
    with pytest.raises(M.PeerIdentityRejected,match='PEERPIDFD_PEER_MISMATCH'):
        M._socket_peer_pidfd(BadPeer(value=struct.pack('=i',fd)),os.getpid())
    with pytest.raises(OSError):
        os.fstat(fd)


def test_actual_inspector_requires_no_pid_lookup_fallback():
    code=(REPO/'scripts/ops/spot_v4_s8_p1_v2_t11_peer_identity_20261014.py').read_text()
    assert 'SO_PEERPIDFD' in code
    assert 'os.pidfd_open(' not in code
    assert 'SO_PEERPIDFD_UNAVAILABLE' in code
    assert '_socket_peer_pidfd(connected_socket,pid)' in code
    once=(REPO/'scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py').read_text()
    assert 'UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY' in once
    assert 'return 0' not in once
