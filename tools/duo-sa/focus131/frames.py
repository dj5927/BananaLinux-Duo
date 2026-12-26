"""Validate expected focus-only changes against the 106 reference."""
from pathlib import Path
import sys
import ctypes as c

png=c.CDLL('libpng16.so.16')
def pixels(path):
    # png_image, libpng simplified API. First 5 fields, spare aligned storage.
    class Image(c.Structure):
        _fields_=[('opaque',c.c_void_p),('version',c.c_uint32),('w',c.c_uint32),
                  ('h',c.c_uint32),('fmt',c.c_uint32),('reserved',c.c_byte*128)]
    im=Image()
    im.version=1
    ptr=c.byref(im)
    if not png.png_image_begin_read_from_file(ptr,bytes(path)):
        raise ValueError(path)
    try:
        if (im.w,im.h)!=(1280,960):
            raise ValueError('unexpected size')
        im.fmt=2  # RGB
        buf=c.create_string_buffer(1280*960*3)
        if not png.png_image_finish_read(ptr,None,buf,0,None):
            raise ValueError(path)
        return buf.raw
    finally:
        png.png_image_free(ptr)

current,ref=map(Path,sys.argv[1:])
frames={p.name for p in current.glob('*.png')}
if len(frames)!=35 or frames!={p.name for p in ref.glob('*.png')}:
    raise ValueError('incomplete frame set')
changed={'saturn':4,'psp':6,'dreamcast':6,'duckstation':3}
for name in sorted(frames):
    row=changed.get(name.removesuffix('-changed.png')) if name.endswith('-changed.png') else None
    if row is None:
        if (current/name).read_bytes()!=(ref/name).read_bytes():
            raise ValueError(name)
        continue
    a,b=pixels(current/name),pixels(ref/name)
    stride=1280*3
    ys={y for y in range(960) if a[y*stride:(y+1)*stride]!=b[y*stride:(y+1)*stride]}
    def band(i):
        start=(106+34*i)*2
        return set(range(start-2,start+64))
    if ys-(band(0)|band(row)) or len(ys&band(0))<50 or len(ys&band(row))<50:
        raise ValueError((name,sorted(ys)))
    print('PASS',name,'focus 0 ->',row)
print('PASS 31 identical frames, four focus moves')
