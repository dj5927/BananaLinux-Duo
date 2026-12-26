"""Measure software attenuation on the isolated synthetic stereo sink."""
import json
import subprocess as sp
import time
from pathlib import Path


def exercise_gain(cmd, env, client, guard=None):
    def output(name,*args):
        return sp.run(cmd(name,*args),env=env,capture_output=True,check=True,timeout=10).stdout

    nodes = [obj for obj in json.loads(output('pw-dump'))
             if obj['type']=='PipeWire:Interface:Node'
             and obj['info']['props'].get('media.class')=='Audio/Sink']
    if len(nodes)!=1 or nodes[0]['info']['props'].get('node.name')!='banana-local':
        raise ValueError('expected one private file sink')
    sink = str(nodes[0]['id'])

    from level import Level
    def invoke(op, *values):
        return output('wpctl', op, sink, *values)
    if guard is None:
        volume = Level(invoke)
    else:
        from guarded import open_level
        child, pinned, validate = guard
        volume = open_level(child, pinned, validate, invoke, child.terminate)

    def play(ident):
        sp.run(cmd(Path('probe').resolve(),str(ident),'4800'),
               env=dict(env,ALSA_CONFIG_PATH=str(client)),check=True,timeout=12)
        time.sleep(.15)

    play(3)
    volume.command('set',50)
    play(1)
    volume.command('down',50)
    play(3)
    volume.command('up',75)
    play(2)
    volume.command('set',0)
    play(3)


    if guard is not None and volume.command("get") != 0:
        raise ValueError("expected muted writer at shutdown")

def verify_gain(data):
    active=[i for i in range(0,len(data),2) if max(abs(data[i]),abs(data[i+1]))>5]
    print('active',len(active),'peak', max(map(abs,data),default=0),flush=True)
    if len(active)!=9600:
        raise ValueError('unexpected active frame count')
    for ident,volume in enumerate((.50,.75),1):
        block=active[(ident-1)*4800:ident*4800]
        for j,i in enumerate(block):
            signal=3000*ident+(900 if j==0 else 500 if j==4799 else 0)
            expected=signal*volume**3*(-1 if j//24%2 else 1)
            if i!=block[0]+2*j or abs(data[i]-expected)>5 or abs(data[i+1]+expected/2)>5:
                raise ValueError((ident,j,data[i:i+2],expected))
    print('PASS muted probes and stereo attenuation')
