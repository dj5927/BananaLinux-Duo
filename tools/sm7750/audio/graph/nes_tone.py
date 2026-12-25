"""Original mapper-0 audio diagnostic. No game or BIOS input."""
def image():
    code = bytearray([0x78, 0xd8])  # SEI, CLD
    def store(addr, value):
        code.extend([0xa9, value, 0x8d, addr & 255, addr >> 8])
    def wait(frames):
        # LDX #frames; BIT PPUSTATUS; BPL poll; DEX; BNE poll
        code.extend([0xa2, frames, 0x2c, 2, 0x20, 0x10, 0xfb, 0xca, 0xd0, 0xf8])
    store(0x2000, 0)
    store(0x2001, 0)
    store(0x4017, 0x40)
    store(0x4015, 0)
    wait(12)
    store(0x4015, 1)
    store(0x4000, 0xb8)
    store(0x4001, 0)
    for timer in [253, 126]:
        store(0x4002, timer)
        store(0x4003, 0x08)
        wait(12)
    store(0x4015, 0)
    pc = 0xc000 + len(code)
    code.extend([0x4c, pc & 255, pc >> 8])
    prg = bytes(code).ljust(16384-6, b'\xea') + b'\x00\xc0'*3
    return b'NES\x1a\x01\x01' + bytes(10) + prg + bytes(8192)


def command(cmd, root, t, core):
    if core not in ('banananes', 'fceumm'):
        raise ValueError('unexpected core')
    from pathlib import Path
    rom = t/'diagnostic.nes'
    rom.write_bytes(image())
    return cmd(root/'usr/bin/retroarch', '-v', '-c', str(Path('test.cfg').resolve()),
               '-L', str(root/'usr/lib/libretro'/(core+'_libretro.so')),
               '--max-frames=54', str(rom))


def verify(buf, blocks):
    if len(blocks) != 5:
        raise ValueError('expected four home cues around one NES tone pair')
    first, last = blocks[2][0], blocks[2][-1]
    data = buf[first:last+2:2]
    if not 18500 <= len(data) <= 25500:
        raise ValueError(('unexpected duration',len(data)))
    if any(abs(buf[i]-buf[i+1])>4 for i in range(first,last+1,2)):
        raise ValueError('unequal mono channels')
    for offset, hz in [(0,440),(9600,880)]:
        for step in range(4):
            start = offset + 240 + step*2280
            samples = data[start:start+2160]
            if len(samples)!=2160 or max(samples)-min(samples)<1500:
                raise ValueError('missing tone')
            edges = [i for i in range(1,len(samples)) if samples[i-1]<=0<samples[i]]
            if len(edges)<2 or any(abs(b-a-48000/hz)>3 for a,b in zip(edges, edges[1:])):
                raise ValueError(('unexpected tone period',hz,step,edges[:8]))
    print('PASS two NES pulse tones, stereo and duration',len(data))
    return blocks[:2]+blocks[3:]


def direct(cmd, env, root, t, core):
    from array import array
    import subprocess as sp
    recording = t/'reference.raw'
    conf = t/'reference.conf'
    conf.write_text('pcm.!default { type file slave.pcm { type null } file "' +
                    str(recording) + '" format "raw" }\n')
    proc = sp.run(command(cmd,root,t,core), env=dict(env,ALSA_CONFIG_PATH=str(conf)),
                  capture_output=True,timeout=18)
    (t/'reference.log').write_bytes(proc.stderr)
    proc.check_returncode()
    if b'Using FLOAT_LE' not in proc.stderr:
        raise ValueError('unexpected reference format')
    ref = [round(x*32768) for x in array('f',recording.read_bytes())]
    if not 84000 <= len(ref) <= 90000 or len(ref)%2:
        raise ValueError('short or incomplete stereo reference')
    return ref


def compare(buf, start, ref):
    first = next((i for i in range(0,len(ref),2) if abs(ref[i])>80), None)
    if first is None:
        raise ValueError('silent direct capture')
    pos = start-first
    if pos<0 or pos+len(ref)>len(buf):
        raise ValueError('truncated graph capture')
    error = max(abs(v-buf[pos+i]) for i,v in enumerate(ref))
    if error>4:
        raise ValueError(('direct and graph samples differ',error))
    print('PASS direct comparison',len(ref)//2,'frames, max difference',error)
