from array import array
import wave

def reference(path):
    with wave.open(str(path)) as f:
        if (f.getsampwidth(),f.getnchannels(),f.getframerate())!=(2,1,44100):
            raise ValueError('expected RGDS mono 44.1kHz fixture')
        raw=array('h',f.readframes(f.getnframes()))
    result=[]
    for i in range(len(raw)*48000//44100):
        pos=i*44100/48000
        a=int(pos)
        result.append(int(raw[a]+(raw[min(a+1,len(raw)-1)]-raw[a])*(pos-a)))
    return result

def compare(stream,markers,path):
    expected=reference(path)
    nominal=markers[0]//2-next(i for i,x in enumerate(expected) if abs(x)>80)
    offsets=range(nominal-3,nominal+4)
    def error(offset):
        if offset<0 or (offset+len(expected))*2>len(stream):return 65536
        return max(abs(stream[(offset+i)*2+c]-x) for i,x in enumerate(expected) for c in (0,1))
    err=min(map(error,offsets))
    print(path.name,len(expected),'frames max difference',err,flush=True)
    if err>4:raise ValueError('menu output differs from reference')
