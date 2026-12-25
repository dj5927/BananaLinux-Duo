"""Offline cross-check of the private staged menu and launcher. Use trusted sources only."""
import itertools, subprocess, tempfile, sys, configparser
from pathlib import Path

def check(root,src,tmp):
    cfg=configparser.ConfigParser(interpolation=None)
    cfg.read(root/'etc/banana/systems.conf')
    defaults={s:cfg[s]['run'].split()[1] for s in cfg
              if cfg[s].get('run','').startswith('/usr/libexec/banana/run-retroarch ')}
    assert len(defaults)==21
    expected=set(defaults.items())|{('gba','mgba'),('nes','fceumm'),('megadrive','genesis_plus_gx'),('psx','swanstation')}
    lib=root/'usr/lib/libretro'
    for c in set(defaults.values())|{c for _,c in expected}:
        p=lib/(c+'_libretro.so')
        assert not p.is_symlink()
        with p.open('rb') as f:h=f.read(20)
        assert h[:6]==bytes.fromhex('7f454c460201') and h[16:20]==bytes.fromhex('0300b700')
    header=(src/'sm7750-game-caps.h').read_text().replace('/usr/lib/libretro/',str(lib)+'/')
    (tmp/'caps.h').write_text(header)
    (tmp/'sm7750-owner-test.h').write_text('#include <string_view>\nnamespace banana::sm7750owner {bool admitted(std::string_view){return true;}}')
    (tmp/'check.cpp').write_text('''#include "caps.h"
#include <iostream>
int main(){std::string s,c;while(std::cin>>s>>c)
std::cout<<banana::sm7750caps::gameRun(s,"/usr/libexec/banana/run-retroarch "+c+" %ROM%");}''')
    subprocess.run(['g++','-std=c++17','check.cpp','-o','check'],cwd=tmp,check=True)
    script=(root/'usr/libexec/banana/duolite-launch-hardware').read_text()
    part=script[script.index('sm7750_game_core()'):].split('\n}',1)[0]+'\n}\n'
    part=part.replace('/usr/lib/libretro/',str(lib)+'/').replace('$(cat /etc/banana/board)','retroid-duo')
    script='sm_owner_test(){ return 0; }\n'+part+'''
while read -r s c; do
 if sm7750_game_core "$s" "/usr/lib/libretro/${c}_libretro.so"; then printf 1; else printf 0; fi
done'''.replace('/usr/lib/libretro/',str(lib)+'/')
    (tmp/'test.sh').write_text(script)
    pairs=list(itertools.product(sorted(set(defaults)|{'unknown'}),sorted({c for _,c in expected}|{'missing','../gpsp','gpsp;false'})))
    for cmd in [['./check'],['sh','test.sh']]:
        out=subprocess.run(cmd,input=''.join(f'{s} {c}\n' for s,c in pairs),text=True,cwd=tmp,stdout=subprocess.PIPE,check=True).stdout
        assert len(out)==len(pairs)
        for pair,v in zip(pairs,out):assert v==str(int(pair in expected)),(cmd,pair,v)
    print('PASS',len(pairs),'pairs per gate,',len(expected),'allowed')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    with tempfile.TemporaryDirectory() as d:check(*(Path(p).resolve() for p in sys.argv[1:]),Path(d))
