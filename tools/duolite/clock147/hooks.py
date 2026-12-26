"""Exercise the three installed shell branches with no network or system clock access."""
from pathlib import Path
import subprocess as sp
import sys,tempfile
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    synced=d/'time-synced'
    def read(name):
        return sp.check_output(['unsquashfs','-cat',sys.argv[1],name],text=True)
    wifi=read('usr/libexec/banana/wifi')
    shutdown=read('etc/init.d/rcK')
    calls=[line.strip() for line in wifi.splitlines() if 'duolite-clock save' in line]
    assert len(calls)==2
    start=shutdown.index('if [ -s /run/banana/time-synced ]; then')
    stop=shutdown.index('\nfi',start)+3
    close=shutdown[start:stop]
    def run(script,ntp,save):
        script=script.replace('/run/banana/time-synced',str(synced)).replace('/usr/libexec/banana/duolite-clock','clock')
        assert '/usr/' not in script and '/run/' not in script and 'hwclock' not in script
        mock="""
PATH=/nonexistent
timeout() { shift; "$@"; }
ntpd() { return %d; }
clock() { echo "$1"; return %d; }
date() { echo 1798259200; }
logger() { echo log; }
"""%(ntp,save)
        return sp.check_output(['/bin/sh','-c',mock+script+'\nwait\n'],text=True).splitlines()
    assert not run(close,0,0)
    for line in calls:
        assert not run(line,1,0) and not synced.exists()
        assert run(line,0,0)==['save'] and synced.read_text().strip()=='1798259200'
        assert run(close,0,0)==['save']
        synced.unlink()
        assert run(line,0,1)==['save','log'] and synced.exists()
        synced.unlink()
    print('PASS both installed sync branches, failed NTP, storage failure and conditional shutdown')
