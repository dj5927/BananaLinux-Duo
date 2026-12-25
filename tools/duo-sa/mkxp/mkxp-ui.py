import os,sys,socket,subprocess
from pathlib import Path
root=Path(sys.argv[1]).resolve()
for lang in ('ko','en'):
 for op in ('mkxpkeyboardcheck','mkxppadcheck'):
    out=Path('test-'+root.name+'-'+lang+'-'+op)
    (out/'data').mkdir(parents=True)
    (out/'roms').mkdir()
    (out/'data/settings.conf').write_text('language = '+lang+'\n')
    parent,child=socket.socketpair(socket.AF_UNIX,socket.SOCK_DGRAM)
    cmd=['qemu-aarch64','-L',root,root/'usr/bin/banana-ui','--assets','menu-ui/assets/rnds','--banana','menu-ui/assets/banana','--systems',root/'etc/banana/systems.conf','--roms',out/'roms','--data',out/'data','--headless',str(out)+'/', '--script',op,'--size','1280x960']
    p=subprocess.run(cmd,env=dict(os.environ,BANANA_TEST_MKXP_TEXT_FD=str(child.fileno())),pass_fds=(child.fileno(),),timeout=100)
    parent.settimeout(.1)
    messages=[]
    try:
        while True:messages.append(parent.recv(256))
    except TimeoutError:pass
    assert p.returncode==0
    if op=="mkxpkeyboardcheck": assert messages==[b"Ta",b"T ","T한".encode(),"R글".encode(),b"B"]
    print(lang,op,p.returncode,messages,flush=True)
    parent.close();child.close()
