"""Apply to a disposable copy of the two tested BananaFront source trees."""
import hashlib
from pathlib import Path
import sys

base = Path(sys.argv[1]).resolve()
models = {
    '1ff777c644fb3db9e8b16d8d8b55a4503e53a507dfb9b7b0e66616f5309d72dd':
        '(ownerExitOnly && gameSysId=="ps2")',
    '50618795ff1abc7e83ba76faf667d2fe9098c828e81787a1b664c8ff2ff07e50': 'smPs2',
}
main = base/'main.cpp'
header = base/'settings.h'
condition = models[hashlib.sha256(main.read_bytes()).hexdigest()]
src = main.read_text()
settings = header.read_text()
anchor = '        void ownerDismiss()'
if settings.count(anchor) != 1:
    raise ValueError('unexpected settings')
settings = settings.replace(anchor, '''        // The old device may never send the matching button-up.
        void ownerPadDetached(){
            gSaHeld.clear();
            gStandaloneMenuTap.reset();
            gRpgFHeld=false;
            gDown=gSaDown=-1;
        }
''' + anchor)
start = src.index('        banana::Ps2Release ps2Release;')
pos = src.index('            pollfd fds[40];', start)
end = src.index('\n', src.index('            if (poll(fds, nf, ps2Pending', pos))
read = src.index('if (fds[i].revents & POLLIN)', end)
src = (src[:start] + '''        bool ps2PadLost=false;
''' + src[start:pos] + '''            // Refresh only between poll batches. Never re-use an fd number
            // while the old batch can still dispatch events for that number.
            const bool monitorPs2Pad=''' + condition + ''';
            if(monitorPs2Pad && (input.rescanDue() || ps2PadLost)){
                input.open(o.touch,disp.width(),disp.height(),disp.width(0)==disp.width()?0:disp.width(0));
                ps2PadLost=false;
                std::lock_guard<std::mutex> lock(worker.uiLock);
                settingsView.ownerPadDetached();
                want=true;
            }
''' + src[pos:end] + '''
            if(monitorPs2Pad){
                for(int k=1;k<=ni;++k){
                    if(fds[k].revents & (POLLERR|POLLHUP|POLLNVAL)){
                        ps2PadLost=true;
                        fds[k].revents=0;
                    }
                }
            }''' + src[end:])
if 'input.read' not in src[src.index('if (fds[i].revents & POLLIN)', end):][:140]:
    raise ValueError('unexpected input dispatch')
main.write_text(src)
header.write_text(settings)
