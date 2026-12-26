"""Apply to a disposable copy of the Lite or shared 121 UI source."""
import hashlib
from pathlib import Path
import sys

src = Path(sys.argv[1])
pins = {'input.h':'3dab39cd6cb025cf9e338680de3f9f733f84453e6247fbe886825d9fa583d3a2',
        'input.cpp':'f920ef4f3847fae546921b2d79e09f8bd540895b0d3a522ad953aef46679e21d'}
for name, pin in pins.items():
    if hashlib.sha256((src/name).read_bytes()).hexdigest() != pin:
        raise ValueError(name)


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(before)
    return text.replace(before,after)


header, impl, main = [src/name for name in ('input.h','input.cpp','main.cpp')]
args = 'int fd, const std::function<void(const InputEvent&)>& sink, int multiScreen'
decl = 'void read('+args+' = -1);'
new = 'readMonitored('+args+', bool monitorPs2Pad)'
h = once(header.read_text(),decl,decl+'\n\t\tvoid '+new+';')
definition = 'void Input::read('+args+')'
c = once(impl.read_text(),definition,definition+'''
    {
        readMonitored(fd,sink,multiScreen,false);
    }

    void Input::'''+new)
anchor = 'const input_event& e = ev[i];'
c = once(c,anchor,anchor+'''
                // A lost F-up can leave the PS2 panel in chord mode. Abandon
                // this stream and reopen it outside the current poll batch.
                if (monitorPs2Pad && !dv->touch && !dv->slotTouch &&
                    e.type == EV_SYN && e.code == SYN_DROPPED) {
                    rescan = true;
                    return;
                }''')
start = 'input.read(fds[i].fd, [&](const InputEvent& ev)\n'
end = '}, pc98::tracksContacts(gameSysId) && paint ? panelScreen : -1);'
m = once(main.read_text(),start,start.replace('input.read','input.readMonitored'))
m = once(m,end,end[:-2]+', monitorPs2Pad);')
for path, data in ((header,h),(impl,c),(main,m)):
    path.write_text(data)
