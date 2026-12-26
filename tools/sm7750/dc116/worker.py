#!/usr/bin/python3 -I
"""One fixed guest executable, private SD only. Never perform network requests."""
import ctypes
import json
import os
from pathlib import Path
import select
import signal
import socket
import stat
import struct
import sys

RUN=Path('/run/banana')
SOCKET='/run/banana-dc.sock'
GUEST='/usr/libexec/banana/sm7750/dc/guest'
ROM='/data/roms/dreamcast/'
MUTED='/usr/share/banana/sm7750/muted-alsa.conf'
MODELS=('retroid-duo','retroid-duo-lite-plus')
BASE={'BANANA_SYSTEM':'dreamcast','BANANA_TOP':'DSI-1','BANANA_BOTTOM':'DSI-2',
      'BANANA_TOP_ROTATION':'270','BANANA_RA_CMD':'/run/banana/retroarch.cmd',
      'BANANA_FLYCAST_OWNER_TEST_SESSION':'sm7750-flycast-owner-test-v1'}
def need(ok):
    if not ok: raise ValueError('invalid Dreamcast handoff')

def peer(conn):
    pid,uid,gid=struct.unpack('3i',conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
    need(pid>1 and uid==gid==1000)
    return pid

def status(pid):
    return RUN/('mkxp-status-'+str(pid))

def check(model,path,key,lease):
    need(model in MODELS and isinstance(path,str) and isinstance(key,str))
    need(path.startswith(ROM) and Path(path).suffix.lower() in ('.cdi','.chd','.gdi','.cue'))
    need(len(os.fsencode(path))<4096 and len(os.fsencode(key))<2048 and
         all(ord(c)>=32 for c in path+key))
    need(str(Path(path).resolve(strict=True))==path and Path(path).is_file())
    need(lease>=3 and stat.S_ISCHR(os.fstat(lease).st_mode))

def launch(model,path,key,lease):
    parent=os.getpid()
    pid=os.fork()
    if pid: return pid
    try:
        if ctypes.CDLL(None).prctl(1,signal.SIGKILL,0,0,0) or os.getppid()!=parent:
            os._exit(126)
        os.set_inheritable(lease,True)
        env=dict(BASE,PATH='/usr/sbin:/usr/bin:/sbin:/bin',LC_ALL='C.UTF-8',
                 BANANA_BOARD=model,BANANA_SM7750_SA_TOP_LEASE=model,
                 BANANA_GAME_KEY=key,BANANA_DRM_LEASE_FD=str(lease),
                 BANANA_EASY_STATUS_FILE=str(status(os.getpid())),ALSA_CONFIG_PATH=MUTED)
        os.execve(GUEST,[GUEST,path],env)
    finally:
        os._exit(126)

def supervise(conn,client,pid):
    src=status(pid)
    done=False
    try:
        while True:
            result,code=os.waitpid(pid,os.WNOHANG)
            if result:
                done=True
                return code>>8 if os.WIFEXITED(code) else 128+os.WTERMSIG(code)
            if select.select([conn],[],[],0.05)[0]:
                return 69
            try:
                st=src.lstat()
                need(stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_nlink==1)
                os.replace(src,status(client))
            except FileNotFoundError:
                pass
    finally:
        if not done:
            os.kill(pid,signal.SIGKILL)
            os.waitpid(pid,0)
        src.unlink(missing_ok=True)

def serve(conn,model):
    client=peer(conn)
    conn.settimeout(2)
    body,fds,flags,_=socket.recv_fds(conn,8192,1,socket.MSG_CMSG_CLOEXEC)
    try:
        need(not flags & (socket.MSG_TRUNC|socket.MSG_CTRUNC) and len(fds)==1)
        packet=json.loads(body)
        need(isinstance(packet,list) and len(packet)==3 and packet[0]==model)
        check(*packet,fds[0])
        pid=launch(*packet,fds[0])
    finally:
        for fd in fds: os.close(fd)
    return supervise(conn,client,pid)

def worker():
    need(os.getuid()==os.geteuid()==os.getgid()==1000)
    ns=os.stat('/proc/self/ns/net')
    need(Path('/run/banana-dc-net').read_text()==f'{ns.st_dev}:{ns.st_ino}\n')
    model=Path('/etc/banana/board').read_text().strip()
    need(model in MODELS)
    with socket.socket(fileno=3) as server:
        os.set_inheritable(3,False)
        need(server.getsockname()==SOCKET)
        server.listen(1)
        while True:
            conn,_=server.accept()
            with conn:
                try: rc=serve(conn,model)
                except (OSError,ValueError,TypeError,RecursionError): rc=69
                try: conn.send(bytes([rc]))
                except OSError: pass

def client(path):
    need(all(os.getenv(k)==v for k,v in BASE.items()))
    model=os.environ['BANANA_BOARD']
    need(os.getenv('BANANA_SM7750_SA_TOP_LEASE')==model and
         os.getenv('BANANA_EASY_STATUS_FILE')==str(status(os.getpid())))
    lease=int(os.environ['BANANA_DRM_LEASE_FD'])
    key=os.getenv('BANANA_GAME_KEY','')
    check(model,path,key,lease)
    body=json.dumps([model,path,key],ensure_ascii=False).encode()
    need(len(body)<=8192)
    with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as conn:
        conn.settimeout(2)
        conn.connect(SOCKET)
        peer(conn)
        need(socket.send_fds(conn,[body],[lease])==len(body))
        conn.settimeout(None)
        reply=conn.recv(2)
        return reply[0] if len(reply)==1 else 69

if __name__=='__main__':
    try:
        if len(sys.argv)==1 and sys.argv[0].endswith('/dc/worker.py'):
            worker()
        need(len(sys.argv)==2)
        sys.exit(client(sys.argv[1]))
    except (OSError,ValueError,KeyError):
        sys.exit(69)
