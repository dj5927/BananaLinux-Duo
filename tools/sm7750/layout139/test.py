from pathlib import Path
import ast, ctypes as c, os, sys, tempfile
root, source, system, board, mode = sys.argv[1:]
folder=Path(source)/"usr/libexec/banana/sm7750"/system
sys.path.insert(0,str(folder))
import face139 as pad
assert board in pad.BOARDS
plus=board==pad.BOARDS[1]
def bits(codes):
    n=sum(1<<i for i in codes)
    return " ".join(f"{(n>>i)&((1<<64)-1):x}" for i in reversed(range(0,n.bit_length(),64)))
keys={0x130,0x131,0x133,0x134,0x136,0x137,*range(0x13a,0x13f),*range(0x220,0x224)}
if plus:keys.update((0x138,0x139))
axes={0,1,3,4} if plus else set(range(6))
with tempfile.TemporaryDirectory() as d:
    data=Path(d)
    dev=data/"input1"
    cap=dev/"capabilities"
    cap.mkdir(parents=True)
    (dev/"id").mkdir()
    (dev/"name").write_text(pad.NAME)
    (dev/"phys").write_text("rsinput-gamepad/input0")
    for field,val in zip(["bustype","vendor","product","version"],["0003","2022","3001","0000"]):
        (dev/"id"/field).write_text(val)
    (cap/"key").write_text(bits(keys))
    (cap/"abs").write_text(bits(axes))
    (data/"banana").mkdir()
    settings=data/"banana/settings.conf"
    settings.write_text("face_layout=individual")
    env={"BANANA_FACE_LAYOUT":"old"}
    pad.configure(env,board,settings,data)
    settings.write_text("face_layout=individual\n face_layout = "+mode+"\n")
    pad.configure(env,pad.BOARDS[int(not plus)],settings,data)
    (dev/"phys").write_text("external")
    pad.configure(env,board,settings,data)
    assert env=={"BANANA_FACE_LAYOUT":"old"}
    (dev/"phys").write_text("rsinput-gamepad/input0")
    tree=ast.parse((folder/"supervisor.py").read_text())
    call,=[n for n in ast.walk(tree) if isinstance(n,ast.Expr) and ast.unparse(n).startswith("face139.configure(")]
    class Mock:
        def configure(self,env,b,path):
            pad.configure(env,b,path,data)
    exec(compile(ast.Module([call],[]),"test","exec"),
         {"env" if system=="psp" else "ee":env,"board":board,"DATA":data,"face139":Mock()})
    assert env["BANANA_FACE_LAYOUT"]==mode
    os.environ.update(env)
    row=env["SDL_GAMECONTROLLERCONFIG"]
    alternate=pad.bindings(board,keys,axes,"xbox" if mode=="nintendo" else "nintendo")
    assert row.split(",")[6:]==alternate.split(",")[6:]
    assert "dpup:h0.1" in pad.bindings(board,keys-set(range(0x220,0x224)),axes|{16,17},mode)
    assert pad.bindings(board,keys-{0x13c},axes,mode) is None

sdl=c.CDLL(str(Path(root)/f"usr/lib/banana/sm7750-{system}-test/libSDL3.so.0"))
class Guid(c.Structure):
    _fields_=[("data",c.c_ubyte*16)]
assert sdl.SDL_crc16(0,pad.NAME.encode(),len(pad.NAME))==0x90fc
sdl.SDL_Init.restype=c.c_bool
assert sdl.SDL_Init(0x2000)
sdl.SDL_GetGamepadMappingForGUID.argtypes=[Guid]
sdl.SDL_GetGamepadMappingForGUID.restype=c.c_char_p
sdl.SDL_AddGamepadMapping(alternate.encode())
result=sdl.SDL_GetGamepadMappingForGUID(Guid.from_buffer_copy(bytes.fromhex(pad.GUID)))
assert result
fields=result.decode().split(",")
wanted="a:b1,b:b0,x:b2,y:b3" if mode=="nintendo" else "a:b0,b:b1,x:b3,y:b2"
assert fields[2:6]==wanted.split(","),fields
for pair in row.split(",")[6:]:
    assert pair in fields
for pair in (["lefttrigger:b6","righttrigger:b7","guide:b10","rightx:a2","righty:a3"] if plus else
             ["lefttrigger:a2","righttrigger:a5","guide:b8","rightx:a3","righty:a4"]):
    assert pair in fields
sdl.SDL_Quit()
print("PASS",system,board,mode,wanted)
