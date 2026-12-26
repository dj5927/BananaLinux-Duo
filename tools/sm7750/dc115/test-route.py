"""Exercise the exact staged command parser on a synthetic board without a display."""
import configparser, subprocess, sys, tempfile
from pathlib import Path

root,src=map(lambda a:Path(a).resolve(),sys.argv[1:])
cfg=configparser.ConfigParser(interpolation=None)
cfg.read(root/'etc/banana/systems.conf')
run=cfg['dreamcast']['run']
assert run=='/usr/libexec/banana/run-flycast %ROM%'
assert (root/'etc/banana/sm7750-flycast-owner-test').read_bytes()==b'sm7750-flycast-owner-test-v1\n'
assert (root/'usr/libexec/banana/run-flycast').stat().st_mode&0o111
assert not (root/'etc/banana/update-enabled').exists()
with tempfile.TemporaryDirectory() as name:
    tmp=Path(name)
    h=(src/'sm7750-game-caps.h').read_text().replace('/etc/banana/sm7750-flycast-owner-test',str(tmp/'marker'))
    h=h.replace('access("/usr/libexec/banana/run-flycast"',f'access("{root}/usr/libexec/banana/run-flycast"')
    (tmp/'caps.h').write_text(h)
    (tmp/'sm7750-owner-test.h').write_text('''#include <string_view>
#include <cstdlib>
namespace banana::sm7750owner {
bool admitted(std::string_view m) {
    return getenv("TEST_BOARD") && m==getenv("TEST_BOARD");
}
}''')
    (tmp/'check.cpp').write_text('''#include "caps.h"
#include <cassert>
int main(int argc,char** argv) {
    using namespace banana::sm7750caps;
    const std::string run=argv[1];
    assert(gameRun("dreamcast",run)==(argc==3));
    for(auto sys:{"psx","ps2","flycast2","scummvm",""}) assert(!gameRun(sys,run));
    for(auto suffix:{" "," extra"," %ROM%","\\n"}) assert(!gameRun("dreamcast",run+suffix));
}''')
    subprocess.run(['g++','-std=c++17','check.cpp','-o','check'],cwd=tmp,check=True)
    marker=tmp/'marker'
    def check(board,allowed):
        subprocess.run([str(tmp/'check'),run]+(['yes'] if allowed else []),env={'TEST_BOARD':board},check=True)
    check('retroid-duo',False)
    marker.write_bytes(b'sm7750-flycast-owner-test-v1\n')
    marker.chmod(0o644)
    for model in ('retroid-duo','retroid-duo-lite-plus','duolite','unknown'):
        check(model,model.startswith('retroid-'))
    marker.chmod(0o666)
    check('retroid-duo',False)
    marker.chmod(0o644)
    marker.write_bytes(b'sm7750-flycast-owner-test-v2\n')
    check('retroid-duo',False)
    marker.unlink()
    marker.symlink_to(root/'etc/banana/sm7750-flycast-owner-test')
    check('retroid-duo',False)
print('PASS Flycast command, owner selection, marker modes, contents and symlinks')
