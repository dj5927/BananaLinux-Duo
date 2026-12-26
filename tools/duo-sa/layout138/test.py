import ast
import ctypes as c
import os
from pathlib import Path
import sys
import tempfile

root, out = map(Path,sys.argv[1:3])
sys.path.insert(0,str(out))
import face138

db = root / "usr/share/banana/portmaster"
a = (db/"gamecontrollerdb-duolite.txt").read_text().strip()
b = (db/"gamecontrollerdb-duolite-xbox.txt").read_text().strip()
external = "190000004b4800000111000000010000,External,a:b0,platform:Linux,"
assert a.split(",")[6:]==b.split(",")[6:]
assert a.split(",")[2:6]==["a:b1","b:b0","x:b2","y:b3"]
assert b.split(",")[2:6]==["a:b0","b:b1","x:b3","y:b2"]
with tempfile.TemporaryDirectory() as name:
    data=Path(name)
    (data/"banana").mkdir()
    settings=data/"banana/settings.conf"
    for script, var in [("run-owner-ppsspp","env"),("run-owner-armsx2","ee")]:
        tree=ast.parse((out/script).read_text())
        call,=[node for node in ast.walk(tree) if isinstance(node,ast.Expr) and ast.unparse(node).startswith("face138.configure(")]
        assert call.value.args[0].id==var
        for line, mode in [(None,"nintendo"),("face_layout = xbox","xbox"),("face_layout=individual","individual"),
                           ("face_layout=xbox\n face_layout = nintendo\r\n","nintendo"),("face_layout=bogus","nintendo")]:
            if line is None:
                settings.unlink(missing_ok=True)
            else:
                settings.write_text(line)
            wrong=b if mode=="nintendo" else a
            env={"BANANA_FACE_LAYOUT":"xbox","SDL_GAMECONTROLLERCONFIG":external+"\n"+wrong,
                 "SDL_GAMECONTROLLERCONFIG_FILE":"old","BANANA_GAME_KEY":"a"}
            saved=env.copy()
            class Mock:
                def configure(self,env,path):
                    face138.configure(env,path,db)
            exec(compile(ast.Module([call],[]),script,"exec"),{"DATA":data,var:env,"face138":Mock()})
            if mode=="individual":
                assert env==saved
            else:
                row=b if mode=="xbox" else a
                assert env["SDL_GAMECONTROLLERCONFIG"]==external+"\n"+row
                assert Path(env["SDL_GAMECONTROLLERCONFIG_FILE"]).read_text().strip()==row
                assert env["BANANA_FACE_LAYOUT"]==mode and env["BANANA_GAME_KEY"]=="a"
        print("PASS",script,"5 launch cases")
    mode=sys.argv[3]
    settings.write_text("face_layout="+mode)
    face138.configure(os.environ,settings,db)
    class Guid(c.Structure):
        _fields_=[("data",c.c_ubyte*16)]
    lib=c.CDLL(str(root/"usr/lib/banana/owner-gpu-test/libSDL3.so.0"))
    lib.SDL_GetError.restype=c.c_char_p
    lib.SDL_Init.restype=c.c_bool
    assert lib.SDL_Init(0x2000),lib.SDL_GetError()
    lib.SDL_GetGamepadMappingForGUID.argtypes=[Guid]
    lib.SDL_GetGamepadMappingForGUID.restype=c.c_char_p
    guid=Guid.from_buffer_copy(bytes.fromhex(face138.GUID))
    lib.SDL_AddGamepadMapping((a if mode=="xbox" else b).encode())
    result=lib.SDL_GetGamepadMappingForGUID(guid)
    assert result,lib.SDL_GetError()
    wanted=(b if mode=="xbox" else a).split(",")[2:]
    for entry in wanted:
        assert entry in result.decode().split(","),(entry,result)
    print("PASS SDL3",mode,result.decode()[:96])
    lib.SDL_Quit()
