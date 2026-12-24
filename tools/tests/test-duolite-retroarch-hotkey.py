#!/usr/bin/env python3
"""Real SDL virtual joypad + production profile; no device or full RetroArch."""
import ctypes as C
from pathlib import Path
import os
import re

ROOT=Path(__file__).resolve().parents[2]
BOARD=ROOT/"buildroot/board/duolite"
profile=dict(re.findall(r'(?m)^(input_[a-z_]+) = "(.*?)"$',(BOARD/"retroid-sdl2.cfg").read_text()))
mapping=(BOARD/"rootfs/usr/share/banana/portmaster/gamecontrollerdb-duolite.txt").read_text().strip()
assert profile["input_driver"]=="sdl2"
assert profile["input_device"]=="Retroid Pocket Duo Lite Gamepad"
assert (profile["input_enable_hotkey_btn"],profile["input_exit_emulator_btn"],profile["input_start_btn"])==("5","6","6")
assert "guide:b10" in mapping and "start:b9" in mapping

class Guid(C.Structure):
    _fields_=[("data",C.c_uint8*16)]

lib=C.CDLL("libSDL2-2.0.so.0")
def fn(name,restype,*argtypes):
    f=getattr(lib,name);f.restype=restype;f.argtypes=argtypes;return f

init=fn("SDL_Init",C.c_int,C.c_uint32)
attach=fn("SDL_JoystickAttachVirtual",C.c_int,C.c_int,C.c_int,C.c_int,C.c_int)
guid=fn("SDL_JoystickGetDeviceGUID",Guid,C.c_int)
guidstr=fn("SDL_JoystickGetGUIDString",None,Guid,C.c_char_p,C.c_int)
mapadd=fn("SDL_GameControllerAddMapping",C.c_int,C.c_char_p)
opengame=fn("SDL_GameControllerOpen",C.c_void_p,C.c_int)
getjoy=fn("SDL_GameControllerGetJoystick",C.c_void_p,C.c_void_p)
setbutton=fn("SDL_JoystickSetVirtualButton",C.c_int,C.c_void_p,C.c_int,C.c_uint8)
update=fn("SDL_GameControllerUpdate",None)
button=fn("SDL_GameControllerGetButton",C.c_uint8,C.c_void_p,C.c_int)
close=fn("SDL_GameControllerClose",None,C.c_void_p)
detach=fn("SDL_JoystickDetachVirtual",C.c_int,C.c_int)
quit=fn("SDL_Quit",None)

# Use actual SDL GameController canonical IDs and same native raw mapping,
# replacing only the synthetic controller GUID. RA v1.22.2 sdl_pad_get_button
# uses this exact SDL_GameControllerGetButton function for mapped controllers.
assert init(0x2000)==0
index=attach(1,4,17,0)
assert index>=0
g=C.create_string_buffer(64);guidstr(guid(index),g,64)
assert mapadd((g.value.decode()+","+mapping.split(",",1)[1]).encode())>=0
game=opengame(index);assert game
joy=getjoy(game);assert joy
down=False;fires=0
try:
    # Derive the binding states from the real SDL runtime, test the standard
    # hotkey-gate rising-edge policy independently of renderer/runtime timing.
    sequence=[(0,0,0),(0,1,0),(0,1,0),(0,0,0),(1,0,0),(1,1,1),
              (1,1,0),(1,0,0),(0,0,0),(0,1,0),(0,0,0),(1,0,0),(1,1,1),(0,0,0)]
    for f,start,want in sequence:
        assert setbutton(joy,10,f)==0
        assert setbutton(joy,9,start)==0
        update()
        actual=(button(game,5),button(game,6))
        assert actual==(f,start),(actual,(f,start))
        armed=bool(button(game,int(profile["input_enable_hotkey_btn"])) and
                   button(game,int(profile["input_exit_emulator_btn"])))
        fired=armed and not down
        assert int(fired)==want,(f,start,want,fired)
        fires+=fired;down=armed
    assert fires==2
finally:
    close(game);assert detach(index)==0;quit()
print("PASS real SDL virtual native mapping F/Guide5 + Start6: no plain Start or F quit, one edge per held chord")
