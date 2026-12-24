import ctypes as C,pathlib,re,json,sys,hashlib
E=C.CDLL('libEGL.so.1');G=C.CDLL('libGLESv2.so.2')
def sig(lib,name,rest,args):
 f=getattr(lib,name);f.restype=rest;f.argtypes=args;return f
P=C.c_void_p;I=C.c_int;U=C.c_uint;S=C.c_char_p
get=sig(E,'eglGetDisplay',P,[P]);d=get(None);major=I();minor=I();assert sig(E,'eglInitialize',U,[P,C.POINTER(I),C.POINTER(I)])(d,C.byref(major),C.byref(minor))
assert sig(E,'eglBindAPI',U,[U])(0x30A0)
attrs=(I*13)(0x3033,1,0x3040,4,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3038)
config=P();n=I();assert sig(E,'eglChooseConfig',U,[P,C.POINTER(I),C.POINTER(P),I,C.POINTER(I)])(d,attrs,C.byref(config),1,C.byref(n)) and n.value
surf=sig(E,'eglCreatePbufferSurface',P,[P,P,C.POINTER(I)])(d,config,(I*5)(0x3057,16,0x3056,16,0x3038));assert surf
ctx=sig(E,'eglCreateContext',P,[P,P,P,C.POINTER(I)])(d,config,None,(I*3)(0x3098,2,0x3038));assert ctx
assert sig(E,'eglMakeCurrent',U,[P,P,P,P])(d,surf,surf,ctx)
glget=sig(G,'glGetString',S,[U]);renderer=glget(0x1f01).decode();version=glget(0x1f02).decode()
create=sig(G,'glCreateShader',U,[U]);source=sig(G,'glShaderSource',None,[U,I,C.POINTER(S),C.POINTER(I)]);compile=sig(G,'glCompileShader',None,[U]);getiv=sig(G,'glGetShaderiv',None,[U,U,C.POINTER(I)]);log=sig(G,'glGetShaderInfoLog',None,[U,I,C.POINTER(I),P]);cp=sig(G,'glCreateProgram',U,[]);attach=sig(G,'glAttachShader',None,[U,U]);link=sig(G,'glLinkProgram',None,[U]);piv=sig(G,'glGetProgramiv',None,[U,U,C.POINTER(I)]);plog=sig(G,'glGetProgramInfoLog',None,[U,I,C.POINTER(I),P]);ds=sig(G,'glDeleteShader',None,[U]);dp=sig(G,'glDeleteProgram',None,[U])
root=pathlib.Path(sys.argv[1]);res=[]
for p in sorted(root.rglob('*.glsl')):
 raw=p.read_bytes();body='\n'.join(x for x in raw.decode().splitlines() if not re.match(r'^\s*#\s*version',x))+'\n';shaders=[];errs=[]
 for typ,stage in [(0x8B31,'VERTEX'),(0x8B30,'FRAGMENT')]:
  q=create(typ);b=('#version 100\n#define '+stage+'\n#define PARAMETER_UNIFORM\n'+body).encode();a=S(b);ln=I(len(b));source(q,1,C.byref(a),C.byref(ln));compile(q);ok=I();getiv(q,0x8B81,C.byref(ok));shaders.append(q)
  if not ok.value:
   z=C.create_string_buffer(4096);log(q,4096,None,z);errs.append(stage+': '+z.value.decode(errors='replace')[:1000])
 if not errs:
  pr=cp();[attach(pr,q) for q in shaders];link(pr);ok=I();piv(pr,0x8B82,C.byref(ok))
  if not ok.value:z=C.create_string_buffer(4096);plog(pr,4096,None,z);errs.append('LINK: '+z.value.decode(errors='replace')[:1000])
  dp(pr)
 [ds(q) for q in shaders];res.append({'shader':p.relative_to(root).as_posix(),'target_sha256':hashlib.sha256(raw).hexdigest(),'ok':not errs,'errors':errs})
print(json.dumps({'renderer':renderer,'gles':version,'fixture':'GLSL ES 100 vertex/fragment compile+link with PARAMETER_UNIFORM, not physical device/RetroArch runtime','results':res},indent=2));assert len(res)==15 and all(x['ok'] for x in res)
