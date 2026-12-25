# SPDX-License-Identifier: MIT
"""Executable protocol design fixture. No compositor/device/image activation."""
from dataclasses import dataclass
import fcntl
import os
import socket
import stat
import struct

MAGIC=b"BQF1"
VERSION=1
FRAME=1
STOPPED=2
SESSION_READY=3
XRGB8888=0x34325258
# Explicit little-endian layout: magic, version, kind, reserved, generation,
# sequence, width, height, stride, fourcc, payload bytes. No path or arbitrary FD.
PACKET=struct.Struct("<4sBBH16sQIIIIQ")
CRED=struct.Struct("3i")
MAX_BYTES=8*1024*1024
MAX_SEQ=(1<<64)-1
SEALS=fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_SEAL
# Parent consumes power, home/F/menu and device-specific system hotkeys.
# Virtual seat may receive only a small already-normalized control vocabulary.
KEYS=frozenset(("up","down","left","right","confirm","cancel","tab","backtab"))


def need(ok,msg):
    if not ok:raise ValueError(msg)


@dataclass(frozen=True)
class Geometry:
    width:int
    height:int

    def __post_init__(self):
        need(type(self.width) is int and type(self.height) is int and 1<=self.width<=2048 and 1<=self.height<=2048 and
             self.bytes<=MAX_BYTES,"invalid parent-owned geometry")

    @property
    def stride(self):return self.width*4
    @property
    def bytes(self):return self.stride*self.height


class CaptureAuthority:
    """Model exact libweston wl_client* + one headless output identity.

    Actual module must construct the client on the inherited dedicated fd
    using wl_client_create; Qt connects separately to the private named socket.
    Not a PID, uid or allow-all-debug check.
    """
    def __init__(self, bridge_identity, output_identity):
        need(bridge_identity is not None and output_identity is not None,"missing capture identities")
        self.bridge=bridge_identity;self.output=output_identity;self.active=True

    def allowed(self,who,output):
        return self.active and who is self.bridge and output is self.output

    def revoke(self):
        self.active=False


def frame_packet(generation,seq,geometry):
    return PACKET.pack(MAGIC,VERSION,FRAME,0,generation,seq,geometry.width,geometry.height,geometry.stride,XRGB8888,geometry.bytes)


def stop_packet(generation,seq):
    return PACKET.pack(MAGIC,VERSION,STOPPED,0,generation,seq,0,0,0,0,0)


def ready_packet(generation,geometry):
    return PACKET.pack(MAGIC,VERSION,SESSION_READY,0,generation,0,geometry.width,geometry.height,geometry.stride,XRGB8888,0)


def make_parent_buffer(geometry):
    fd=os.memfd_create("banana-qt-parent-pixman",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
    try:
        os.ftruncate(fd,geometry.bytes)
        fcntl.fcntl(fd,fcntl.F_ADD_SEALS,SEALS)
        return fd
    except BaseException:
        os.close(fd);raise


def checked_recv(sock):
    # Per-message kernel credentials, NOT SO_PEERCRED from a prefork socketpair.
    # Frame ready/control traffic does not carry descriptors. Close any
    # unsolicited SCM_RIGHTS even when the message itself is refused.
    raw,anc,flags,_=sock.recvmsg(PACKET.size,socket.CMSG_SPACE(CRED.size)+socket.CMSG_SPACE(8*4),socket.MSG_CMSG_CLOEXEC)
    creds=[];foreign=False
    for level,typ,data in anc:
        if level==socket.SOL_SOCKET and typ==socket.SCM_CREDENTIALS and len(data)==CRED.size:
            creds.append(CRED.unpack(data))
        elif level==socket.SOL_SOCKET and typ==socket.SCM_RIGHTS:
            foreign=True
            for offset in range(0,len(data)-len(data)%4,4):
                os.close(struct.unpack_from("i",data,offset)[0])
        else:foreign=True
    need(not flags&(socket.MSG_TRUNC|socket.MSG_CTRUNC) and not foreign and len(creds)==1 and len(raw)==PACKET.size,
         "wrong packet length/credentials or unsolicited ancillary FD")
    return raw,creds[0]


class Session:
    def __init__(self,geometry,generation,peer,buffer_fd,require_ready=False):
        need(isinstance(geometry,Geometry) and isinstance(generation,bytes) and len(generation)==16 and any(generation),
             "invalid session geometry/generation")
        need(isinstance(peer,tuple) and len(peer)==3 and all(type(x) is int and x>=0 for x in peer) and peer[0]>1,
             "exact supervised peer kernel credentials required")
        self.geometry=geometry;self.generation=generation;self.peer=peer;self.fd=buffer_fd
        s=os.fstat(self.fd)
        self.identity=(s.st_dev,s.st_ino)
        self.seq=0;self.state="starting" if require_ready else "idle";self.verify_buffer()

    def verify_buffer(self):
        s=os.fstat(self.fd)
        need(stat.S_ISREG(s.st_mode) and (s.st_dev,s.st_ino)==self.identity and s.st_size==self.geometry.bytes and
             fcntl.fcntl(self.fd,fcntl.F_GET_SEALS)&SEALS==SEALS,"parent buffer identity/size/seals changed")

    def fail(self):
        self.state="failed"

    def next_seq(self):
        need(self.seq<MAX_SEQ,"sequence exhausted")
        self.seq+=1;return self.seq

    def capture(self):
        need(self.state=="idle","one outstanding capture permitted")
        self.verify_buffer();self.state="capturing"
        return self.next_seq()

    def ready(self,data,credentials):
        try:
            need(credentials==self.peer and len(data)==PACKET.size,"wrong exact supervised sender")
            magic,version,kind,reserved,gen,seq,w,h,stride,fmt,size=PACKET.unpack(data)
            if self.state=="starting":
                need((magic,version,kind,reserved,gen,seq,w,h,stride,fmt,size)==
                     (MAGIC,VERSION,SESSION_READY,0,self.generation,0,self.geometry.width,self.geometry.height,
                      self.geometry.stride,XRGB8888,0),"wrong capture peer startup handshake")
                self.verify_buffer();self.state="idle";return None
            need(magic==MAGIC and version==VERSION and reserved==0 and gen==self.generation and seq==self.seq and seq!=0,
                 "stale/foreign/malformed frame")
            if self.state=="stopping":
                need(kind==STOPPED and (w,h,stride,fmt,size)==(0,0,0,0,0),"stop reply not exact")
                self.state="stopped";return None
            need(self.state=="capturing" and kind==FRAME and
                 (w,h,stride,fmt,size)==(self.geometry.width,self.geometry.height,self.geometry.stride,XRGB8888,self.geometry.bytes),
                 "unexpected frame geometry, type or state")
            self.verify_buffer()
            # Parent copies into its own KMS staging, not a guest-provided
            # pointer/FD. Do not permit another capture until it acknowledges.
            pixels=os.pread(self.fd,self.geometry.bytes,0)
            need(len(pixels)==self.geometry.bytes,"short parent buffer")
            self.state="ready";return pixels
        except (ValueError,OSError,struct.error):
            self.fail();raise

    def displayed(self,seq):
        need(self.state=="ready" and seq==self.seq,"no matching completed frame to acknowledge")
        self.state="idle"

    def stop(self):
        need(self.state in ("starting","idle","capturing","ready"),"not an active session")
        self.state="stopping"
        return self.next_seq()

    def peer_exit(self):
        # Real parent must join exact child/group and restore normal menu after
        # stopping or failed capture. No permanent graphical ownership claim.
        self.state="closed"


class Input:
    """Selected parent actions only; no raw keyboard/evdev/system hotkey injection."""
    def __init__(self,geometry):
        self.geometry=geometry;self.pressed=set();self.seq=0

    def key(self,seq,name,down):
        need(type(seq) is int and seq==self.seq+1 and name in KEYS and type(down) is bool,
             "stale or forbidden virtual key")
        need(down != (name in self.pressed),"duplicate press/release")
        self.seq=seq
        if down:self.pressed.add(name)
        else:self.pressed.remove(name)

    def point(self,seq,x,y):
        need(type(seq) is int and seq==self.seq+1 and type(x) is int and type(y) is int and
             0<=x<self.geometry.width and 0<=y<self.geometry.height,"invalid virtual pointer position")
        self.seq=seq

    def release_all(self):
        keys=tuple(sorted(self.pressed));self.pressed.clear();return keys

