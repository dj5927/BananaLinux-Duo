"""Set the private shared shelf formats to the exact Lite lists verified by both cores."""
import configparser,os,sys
from pathlib import Path
def need(ok,msg):
    if not ok:raise ValueError(msg)
def config(root):
    cfg=configparser.ConfigParser(interpolation=None)
    with (root/'etc/banana/systems.conf').open() as f:cfg.read_file(f)
    return cfg
def cores(path):
    result={}
    for line in path.read_text().splitlines():
        name,label,ext,full,block=line.split('\t')
        need(name not in result and label and full in ('0','1') and block in ('0','1'),name)
        result[name]=set(ext.split('|'))
    need(len(result)==21,'core count')
    return result
def run(mode,shared,lite,first,second):
    need(mode in ('stage','check') and shared.resolve()!=Path('/'),'invalid mode or root')
    need((shared/'etc/banana/sm7750-shared-core-prototype-scope').is_file(),'expected private shared root')
    a,b=config(shared),config(lite)
    x,y=cores(first),cores(second)
    need(x==y,'different core extensions')
    path=shared/'etc/banana/systems.conf'
    original=path.read_text()
    text=original
    for system,core,excluded in [('pc98','kairo98',set()),('pcenginecd','mednafen_pce_fast',{'pce'})]:
        wanted=b[system]['ext']
        need(set(wanted.split())==x[core]-excluded,system)
        need(a[system]['run']==b[system]['run']==f'/usr/libexec/banana/run-retroarch {core} %ROM%',system)
        old=a[system]['ext']
        if mode=='check':
            need(old==wanted,system)
            continue
        pos=text.index('['+system+']\n')
        end=text.find('\n[',pos)
        need(end>pos and text[pos:end].count('ext = '+old+'\n')==1,system)
        text=text[:pos]+text[pos:end].replace('ext = '+old+'\n','ext = '+wanted+'\n')+text[end:]
    if mode=='stage' and text!=original:
        temp=path.with_suffix('.tmp87')
        with temp.open('x') as f:f.write(text)
        temp.chmod(path.stat().st_mode&0o777)
        os.replace(temp,path)
        return run('check',shared,lite,first,second)
    print('PASS 21 core format lists, PC98 and PC Engine CD shelves')
if __name__=='__main__':run(sys.argv[1],*map(Path,sys.argv[2:]))
