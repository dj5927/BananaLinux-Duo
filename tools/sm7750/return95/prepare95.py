from pathlib import Path
import hashlib, sys
ui,graph=map(Path,sys.argv[1:])
src=(ui/'src/sound.cpp').read_text()
if hashlib.sha256(src.encode()).hexdigest()!='58a780dc5263c70df25e0202bb560951d448336727741173f8491f34cd411495':
    raise ValueError('expected Lab94 sound')
left,right=src.rsplit('const int TAIL = 15;',1)
assert right.count('TAIL')==3
Path('short.cpp').write_text(left+'''auto tailBlocks = [&] {
            return latencyUs==40000 && openRate==48000 && openCh==2 &&
                routeConf.find("type pipewire")!=std::string::npos ? 6 : 15;
        };'''+right.replace('TAIL','tailBlocks()'))
menu=(graph/'menu-handoff.cpp').read_text()
i=menu.index('        sound.play("select");')
j=menu.index('    };',i)
Path('ready.cpp').write_text(menu[:i]+'''        sound.playAnimation("ready");
        std::this_thread::sleep_for(360ms);
        const auto start = std::chrono::steady_clock::now();
        sound.release(false);
        if (!sound.waitReleased(2500)) return false;
        std::fprintf(stderr,"ready_release_ms=%lld\\n",(long long)std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-start).count());
        return true;
'''+menu[j:])
for f,old,new in [('graph.py','"select.wav"','"ready.wav"'),('handoff.py','            if ui.returncode:', '''            print([line for line in (t/'home.log').read_text().splitlines() if 'ready_release_ms=' in line],flush=True)
            if ui.returncode:''')]:
    p=Path(f)
    s=p.read_text()
    if s.count(old)!=1:raise ValueError(f)
    p.write_text(s.replace(old,new))
