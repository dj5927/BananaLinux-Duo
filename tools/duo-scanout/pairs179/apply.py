from pathlib import Path
import sys
p=Path(sys.argv[1])/'duolite-neon.h'
s=p.read_text()
a=s.index('uint64x2_t ab0=vreinterpretq_u64_u32')
b=s.index('d+=32;',a)
assert 'rows[4]' in s[a:b] and 'band<960' in s[:a]
space=s[s.rindex('\n',0,a)+1:a]
lines=['/* Each pair already contains two source rows. Duplicate before storing. */']
for side in ('ab','ce'):
    for half in (1,2):
        lines.append(f'uint32x4_t {side}{half}=vzip{half}q_u32({side[0]},{"b" if side=="ab" else "e"});')
# Stop GCC folding the two shuffles into table lookups with extra constant loads.
lines.append('__asm__("" : "+w"(ab1), "+w"(ab2), "+w"(ce1), "+w"(ce2));')
for i in range(4):
    h=2-i//2
    z=2-i%2
    lines+=[
        '{',
        f'    uint8_t *o=d+{i*2}*(size_t)op;',
        f'    uint8x16_t lo=vreinterpretq_u8_u32(vzip{z}q_u32(ab{h},ab{h}));',
        f'    uint8x16_t hi=vreinterpretq_u8_u32(vzip{z}q_u32(ce{h},ce{h}));',
        '    vst1q_u8(o,lo);vst1q_u8(o+16,hi);vst1q_u8(o+op,lo);vst1q_u8(o+op+16,hi);',
        '}']
p.write_text(s[:a]+('\n'+space).join(lines)+ '\n'+space+s[b:])
