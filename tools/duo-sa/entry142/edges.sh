#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/edges142.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
ln -s "$PWD/horizontal59" "$tmp/horizontal59"
mkdir "$tmp/ui" "$tmp/ui/obj"
cp -a ui142/{src,build.py,rnds,third_party} "$tmp/ui/"
cp ui142/final/{input,sound-a1,carts,settings_gamepanel}.o "$tmp/ui/obj/"
cd "$tmp/ui"
python3 -B - "$here" <<'PY'
from pathlib import Path
import sys
o=Path(sys.argv[1])
probe=(o.parent/'selection137/probe.inc').read_text()
probe=probe[:probe.index('                auto pad=')]+"""
                Settings::GameAction action=Settings::G_NONE;
                int pipeFd[2];
                if(pipe2(pipeFd,O_NONBLOCK|O_CLOEXEC))return 2;
                Input replay;
                replay.addTestPad(pipeFd[0]);
"""+(o/'pad.inc').read_text()+probe[probe.index('                auto touch='):probe.index('                for(int row:')]+(o/'probe.inc').read_text().replace('logf("PASS entry','close(pipeFd[1]);logf("PASS entry')
for name,key,add in [('input.h','std::vector<Dev> devs;',"""public:
        void addTestPad(int fd){
            Dev d; d.fd=fd;d.builtinPad=true;d.stick=true;d.stickHalf[0]=d.stickHalf[1]=100;
            devs.push_back(d);
        }
    private:
        """),('main.cpp','        else if (op == "fork-standalone-style-check")',probe),('settings.h','        bool ownerPageOpen()', '        int testRow() const {return gSaRow;}\n')]:
    p=Path('src')/name
    s=p.read_text()
    assert s.count(key)==1
    p.write_text(s.replace(key,add+key))
PY
python3 -B build.py "$PWD/obj"
sed 's|ui142/$1/banana-ui|./banana-ui|;s/root-Start141/root-Entry142/' "$here/test.sh" >check.sh
unset TEST_BUTTON TEST_STICK TEST_F1
for fn in mode f1;do
    if [[ $fn == f1 ]];then export TEST_F1=1;fi
    for axis in hat button stick;do
        unset TEST_BUTTON TEST_STICK
        if [[ $axis == button ]];then export TEST_BUTTON=1;fi
        if [[ $axis == stick ]];then export TEST_STICK=1;fi
        unshare -m --propagation private bash check.sh fixed
        echo "PASS $fn $axis"
    done
done
