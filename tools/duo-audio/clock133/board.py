"""Check the known private Lite DTB from the FAT boot partition, without flashing it."""
import hashlib
import struct
import subprocess
import sys

b=subprocess.check_output(['mtype','-i',sys.argv[1]+'@@16777216',
                           '::/dtbs/qcom/sm6125-retroid-pocket-duo-lite.dtb'])
if hashlib.sha256(b).hexdigest()!='d8af94a455f28b2b7e273931c867750033b3d21fdd8b959238c6902da5d156e0':
    raise ValueError('review new board tree before reading the clock tables')
_,size,i,s=struct.unpack_from('>IIII',b)
nodes={}
stack=[]
while i<size:
    t=int.from_bytes(b[i:i+4],'big');i+=4
    if t==1:
        e=b.index(0,i)
        stack.append(b[i:e].decode())
        i=(e+4)&~3
        nodes['/'.join(stack)]={}
    elif t==2:stack.pop()
    elif t==3:
        n,off=struct.unpack_from('>II',b,i);i+=8
        key=b[s+off:b.index(0,s+off)].decode()
        nodes['/'.join(stack)][key]=b[i:i+n]
        i=(i+n+3)&~3
    elif t==9:break
    elif t!=4:raise ValueError(t)

gpu='/soc@0/gpu@5900000'
table=gpu+'/opp-table'
if (nodes[gpu]['status']!=b'okay\0' or nodes[gpu]['compatible'].split(b'\0')[0]!=b'qcom,adreno-610.0'
        or nodes[gpu]['operating-points-v2']!=nodes[table]['phandle']):
    raise ValueError('GPU table not active')
hz=sorted(struct.unpack('>Q',v['opp-hz'])[0] for k,v in nodes.items()
          if k.startswith(table+'/opp-') and v.get('status',b'okay\0')==b'okay\0')
if hz!=[n*1000000 for n in (320,465,600,745,820,900,950)]:
    raise ValueError(hz)
print('PASS enabled Adreno 610 OPPs in Hz',hz)
controller=nodes['/soc@0/cpufreq@f521000']
if b'qcom,sm6125-cpufreq-hw' not in controller['compatible'].split(b'\0'):
    raise ValueError('CPU clock source')
domains={0:[],1:[]}
for k,v in nodes.items():
    if not k.startswith('/cpus/cpu@') or k.count('/')!=2:
        continue
    provider,index=struct.unpack('>4sI',v['qcom,freq-domain'])
    if provider!=controller['phandle'] or v.get('status',b'okay\0')!=b'okay\0':
        raise ValueError(k)
    domains[index].append(k)
if [len(items) for items in domains.values()]!=[4,4]:
    raise ValueError(domains)
print('PASS hardware frequency domains',domains)
