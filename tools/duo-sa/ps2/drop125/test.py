"""Extend the 121 real inotify test with an evdev overflow and a stale action."""
from pathlib import Path
import sys

base = Path(__file__).resolve().parent.parent/'reconnect121'/'test-watch.py'
code = base.read_text()
anchor = '        assert(hits==1);'
if code.count(anchor) != 1:
    raise ValueError('wrong 121 test')
code = code.replace(anchor,anchor+'''
        int writer=::open(path.c_str(),O_APPEND|O_WRONLY);
        assert(writer>=0);
        input_event seq[68]{};
        seq[0].type=EV_KEY;seq[0].code=BTN_MODE;seq[0].value=1;
        seq[1].type=EV_SYN;seq[1].code=SYN_DROPPED;
        seq[2].type=EV_KEY;seq[2].code=BTN_START;seq[2].value=1;
        seq[3].type=EV_SYN;seq[3].code=SYN_REPORT;
        seq[67]=seq[2];
        assert(write(writer,seq,sizeof seq)==sizeof seq);
        close(writer);
        int keys=0;
        input.readMonitored(fds[0],[&](const InputEvent& ev){
            assert(ev.key==Key::MENU && ev.type==InputEvent::PRESS);
            ++keys;
        },-1,true);
        assert(keys==1 && !want);
        refresh();
        assert(want && settingsView.cleared==3*k+2);
        want=false;
        assert(input.fds(fds,32)==2);
''').replace('cleared==2*k+2','cleared==3*k+3').replace('cleared==201','cleared==301')
if '--baseline' in sys.argv:
    # The 121 code has no monitor entrypoint. Feed the identical sequence
    # to its normal evdev reader and prove the stale START reaches the sink.
    code = code.replace('input.readMonitored(', 'input.read(').replace('},-1,true);','},-1);')
    code = code.replace('ev.key==Key::MENU &&', '(keys==0?ev.key==Key::MENU:ev.key==Key::START) &&')
    code = code.replace('assert(keys==1 && !want);','assert(keys==3 && !want);')
    code = code.replace('assert(want && settingsView.cleared==3*k+2);',
                        'assert(!want && settingsView.cleared==2*k+1);')
    code = code.replace('cleared==3*k+3','cleared==2*k+2').replace('cleared==301','cleared==201')
    exec(compile(code,str(base),'exec'))
    print('BASELINE 100 stale START presses plus 100 later presses delivered without rescan')
    raise SystemExit(0)
exec(compile(code,str(base),'exec'))
print('PASS 100 F-down overflows, stale START actions rejected, rescan and panel reset')
