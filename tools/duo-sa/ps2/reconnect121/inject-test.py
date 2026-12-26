"""Only for the replay106 tree. This binary must not be installed."""
from pathlib import Path
p = Path('src/main.cpp')
s = p.read_text()
a = s.index('            if(monitorPs2Pad){')
b = s.index('\n            }',a)+len('\n            }')
detector = s[a:b]
anchor = '                    logf("PASS PS2 pending evdev chords");'
if s.count(anchor) != 1 or detector.count('POLLHUP') != 1:
    raise ValueError('wrong replay source')
s = s.replace(anchor, anchor + '''
                    // Drop the F release as the old controller disappears.
                    if(!fnEdge(true))return 2;
                    ::close(pipeFd[1]);
                    const bool monitorPs2Pad=true;
                    bool ps2PadLost=false;
                    const int ni=1;
                    pollfd fds[3]={{-1,POLLIN,POLLERR},{pipeFd[0],POLLIN,0},{-1,POLLIN,POLLHUP}};
                    if(poll(&fds[1],1,100)!=1)return 2;
''' + detector + '''
                    if(!ps2PadLost || fds[1].revents || !fds[0].revents || !fds[2].revents)return 2;
                    replay.close();
                    if(pipe2(pipeFd,O_NONBLOCK|O_CLOEXEC))return 2;
                    replay.addTestPad(pipeFd[0]);
                    settings.ownerPadDetached();
                    if(!settings.ownerPageOpen() || settings.ownerPs2Ready || settings.saQuickSlot()!=3)return 2;
                    if(!pad(Key::A) || !settings.ownerPageOpen())return 2;
                    logf("PASS PS2 disconnect while F held pending pause");
''')
p.write_text(s)
