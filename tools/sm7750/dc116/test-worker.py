"""Isolated host test. Only anonymous test files, a simulated guest and /dev/null."""
import ctypes
import os
import json
import shutil
import socket
import sys
import tempfile
import time
from pathlib import Path
import worker as w

def drop():
    os.setgroups([])
    os.setgid(1000)
    os.setuid(1000)

def host():
    with tempfile.TemporaryDirectory() as name:
        tmp=Path(name)
        w.RUN=tmp
        w.SOCKET=str(tmp/'dc.sock')
        w.ROM=str(tmp/'roms')+'/'
        w.GUEST=str(tmp/'guest')
        tmp.chmod(0o755)
        data=tmp/'roms'
        data.mkdir()
        game=data/'한글 게임.chd'
        game.touch()
        (data/'alias.chd').symlink_to(game)
        app=tmp/'guest'
        app.write_text("""#!/usr/bin/python3
import os,sys,pathlib,time
p=pathlib.Path
e=os.environ
folder=p(sys.argv[1]).parent.parent
assert 'INJECTED' not in e
assert e['BANANA_GAME_KEY']=='한글'
assert os.fstat(int(e['BANANA_DRM_LEASE_FD'])).st_rdev==os.stat('/dev/null').st_rdev
assert e['BANANA_BOARD']==e['BANANA_SM7750_SA_TOP_LEASE']
assert e['BANANA_EASY_STATUS_FILE']==str(folder/('mkxp-status-'+str(os.getpid())))
(folder/'guest-net').write_text(str(os.stat('/proc/self/ns/net').st_ino))
p(e['BANANA_EASY_STATUS_FILE']).write_text('running')
time.sleep(.3)
sys.exit(17)
""")
        app.chmod(0o755)
        os.chown(tmp,1000,1000)
        original=os.stat('/proc/self/ns/net').st_ino
        with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as listener:
            listener.bind(w.SOCKET)
            os.chown(w.SOCKET,1000,1000)
            pid=os.fork()
            if not pid:
                if ctypes.CDLL(None).unshare(0x40000000): os._exit(126)
                drop()
                listener.listen(1)
                for i in range(7):
                    conn,_=listener.accept()
                    with conn:
                        try: rc=w.serve(conn,w.MODELS[0])
                        except (ValueError,OSError):rc=69
                        try: conn.send(bytes([rc]))
                        except OSError:pass
                os._exit(0)
        try:
            child=os.fork()
            if not child:
                drop()
                time.sleep(.1)
                model=w.MODELS[0]
                with open('/dev/null') as lease:
                    os.environ.update(w.BASE,BANANA_BOARD=model,BANANA_SM7750_SA_TOP_LEASE=model,
                        BANANA_GAME_KEY='한글',BANANA_EASY_STATUS_FILE=str(w.status(os.getpid())),
                        BANANA_DRM_LEASE_FD=str(lease.fileno()),INJECTED='no')
                    def raw(row,fds,abandon=False):
                        with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as c:
                            c.connect(w.SOCKET)
                            socket.send_fds(c,[json.dumps(row).encode()],fds)
                            if not abandon: assert c.recv(2)==bytes([69])
                    req=[model,str(game),'한글']
                    raw(req,[])
                    raw([w.MODELS[1],str(game),'한글'],[lease.fileno()])
                    raw([model,str(data/'alias.chd'),'한글'],[lease.fileno()])
                    with game.open() as f: raw(req,[f.fileno()])
                    raw(req+[1],[lease.fileno()])
                    raw(req,[lease.fileno()],True)
                    assert w.client(str(game))==17
                    assert w.status(os.getpid()).read_text()=='running'
                    assert int((tmp/'guest-net').read_text())!=original==os.stat('/proc/self/ns/net').st_ino
                    os._exit(0)
            assert os.waitpid(child,0)[1]==0
            assert os.waitpid(pid,0)[1]==0
            pid=0
        finally:
            if pid:
                try: os.kill(pid,9)
                except ProcessLookupError: pass
        print('PASS namespace split, status, exit, client disconnect and five invalid handoffs')

if __name__=='__main__': host()
