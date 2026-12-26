from contextlib import contextmanager,ExitStack
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from unittest.mock import patch
from types import SimpleNamespace
import os,sys
base=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(base/name) for name in ('session173','broker126','restart153')]
import session,broker,restart
stop=Event()
entered=Event()
def absent(*_):
    entered.set()
    raise FileNotFoundError
plan=SimpleNamespace(discover=absent)
with ThreadPoolExecutor(1) as pool:
    for before in (True,False):
        stop.clear()
        if before:stop.set()
        f=session.start(pool,restart,broker,plan,None,None,None,None,None,stop=stop)
        if not before:
            assert entered.wait(2)
            stop.set()
        assert f.result(1)==0
        assert entered.is_set()!=before
print('PASS cancellation before and during card discovery')
@contextmanager
def sample(*args):
    yield lambda:0
plan.jack_reader=sample
@contextmanager
def route_session(*args):
    entered.set()
    yield 0
class Monitor:
    def __init__(self,*_):pass
    def read(self,*_):return 0
    def close(self):trace.append('monitor')
@contextmanager
def acquire(generation):
    assert generation==0
    with ExitStack() as stack:
        a,b=os.pipe()
        c,d=os.pipe()
        for fd in (a,b,c,d):stack.callback(os.close,fd)
        yield a,c,None,None,lambda level:trace.append('command')
    trace.append('closed')
with patch.object(broker,'Monitor',Monitor),ThreadPoolExecutor(1) as pool:
    for i in range(32):
        entered.clear()
        stop.clear()
        trace=[]
        f=pool.submit(restart.run,broker,plan,SimpleNamespace(session=route_session),None,None,None,acquire,stop=stop)
        assert entered.wait(1)
        stop.set()
        assert f.result(1)==0 and trace==['monitor','closed']
print('PASS 32 idle stops without a synthetic command or change of output')
@contextmanager
def generation(generation):
    assert generation==0
    try:
        yield (None,)*5
    finally:
        stop.set()
def transition(*args,**kw):
    raise broker.JackTransition('output changed')
stop.clear()
with patch.object(broker,'serve',transition):
    assert restart.run(broker,None,None,None,None,None,generation,stop=stop)==0
print('PASS stop during jack cleanup prevents another acquisition')
