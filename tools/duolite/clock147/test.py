"""Run under host Python or target QEMU. All clock writes are intercepted."""
import json, os, sys, time
from pathlib import Path

root,tmp=map(Path,sys.argv[1:])
tmp.mkdir()
data=tmp/'clock-offset.json'
rtc=tmp/'counter'
src=root/'usr/libexec/banana'
s={}
exec(compile((src/'duolite-clock').read_bytes(),'duolite-clock','exec'),s)
s['RTC']=rtc
s['DATA']=data
wall=1798259200
writes=[]
class Clock:
    CLOCK_REALTIME=0
    def time(self):return now
    def clock_settime(self,which,value):
        assert which==0
        writes.append(value)
assert hasattr(time,'clock_settime')
s['time']=Clock()
run=s['main']
def restore(current,target):
    global now
    now=current
    writes.clear()
    assert run('restore')==0
    assert writes==([] if target is None else [target]),writes

restore(5,None)
rtc.write_text('999')
now=wall
assert run('save')==0
assert json.loads(data.read_text())=={'wall':wall,'rtc':999}
rtc.write_text('1060')
restore(10,wall+61)
restore(wall+90,None)
saved=data.read_bytes()
now=0
assert run('save')!=0 and data.read_bytes()==saved
for value in ['0','bad','-1','500000000','4294967296']:
    rtc.write_text(value)
    restore(0,wall)
rtc.unlink()
restore(0,wall)
now=wall+600
assert run('save')==0
assert json.loads(data.read_text())=={'wall':now,'rtc':None}
rtc.write_text('7000')
restore(0,wall+600)
saved=data.read_bytes()
replace=os.replace
def interrupted(*args):
    raise OSError('simulated write interruption')
try:
    os.replace=interrupted
    now=wall+800
    assert run('save')==1
finally:
    os.replace=replace
assert data.read_bytes()==saved and not list(tmp.glob('.clock-*'))
for bad in [b'{',b' '*513,b'{"wall":true,"rtc":42}',b'{"wall":1800000000,"rtc":false}',b'{"rtc":22}',b'{"wall":4102444800,"rtc":0}']:
    data.write_bytes(bad)
    writes.clear()
    assert run('restore')==1 and not writes
print('PASS clock continuity, missing/reset RTC, no backward step, interruption, damaged data')
wifi=(src/'wifi').read_text()
rcS=(root/'etc/init.d/rcS').read_text()
rcK=(root/'etc/init.d/rcK').read_text()
assert 'hwclock -w' not in wifi+rcK
assert wifi.count('duolite-clock save')==2
assert 'duolite-clock restore' in rcS
assert 'if [ -s /run/banana/time-synced ]; then' in rcK
assert rcK.index('duolite-clock save')<rcK.rindex('umount')
print('PASS both Wi-Fi sync sites, shutdown and boot hooks')
