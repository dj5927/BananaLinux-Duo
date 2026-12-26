"""SM7750 owner controls. Read the built-in device without opening evdev."""
from pathlib import Path

NAME = "Retroid Pocket Duo Gamepad"
GUID = "0300fc90222000000130000000000000"
BOARDS = ("retroid-duo", "retroid-duo-lite-plus")


def bitmap(path):
    # Linux input sysfs prints the high word first, without leading zeros.
    value = 0
    for word in path.read_text().split():
        value = (value << 64) | int(word, 16)
    return {i for i in range(value.bit_length()) if value & (1 << i)}


def bindings(board, keys, axes, mode):
    if board not in BOARDS or mode not in ("nintendo", "xbox"):
        return None
    plus = board == BOARDS[1]
    buttons = sorted(k for k in keys if k >= 0x120)
    if buttons[:4] != [0x130, 0x131, 0x133, 0x134]:
        return None
    if axes & set(range(6)) != ({0,1,3,4} if plus else set(range(6))):
        return None
    if keys & {0x138,0x139} != ({0x138,0x139} if plus else set()):
        return None
    if plus and buttons[6:8] != [0x138,0x139]:
        return None
    fields = ["a:b1,b:b0,x:b2,y:b3" if mode=="nintendo" else "a:b0,b:b1,x:b3,y:b2"]
    for key, label in enumerate(("leftshoulder","rightshoulder","lefttrigger","righttrigger",
                                 "back","start","guide","leftstick","rightstick"), 0x136):
        if key in keys:
            fields.append(f"{label}:b{buttons.index(key)}")
        elif key not in (0x138,0x139,0x13d,0x13e):
            return None
    if {0x220,0x221,0x222,0x223} <= keys:
        for key,label in enumerate(("dpup","dpdown","dpleft","dpright"),0x220):
            fields.append(f"{label}:b{buttons.index(key)}")
    elif {16,17} <= axes:
        fields.append("dpup:h0.1,dpdown:h0.4,dpleft:h0.8,dpright:h0.2")
    else:
        return None
    fields.append("leftx:a0,lefty:a1")
    fields.append("rightx:a2,righty:a3" if plus else
                  "lefttrigger:a2,rightx:a3,righty:a4,righttrigger:a5")
    return ",".join([GUID,NAME,*fields,"platform:Linux",""])


def configure(env, board, settings, inputs=Path("/sys/class/input")):
    if board not in BOARDS:
        return
    mode = ""
    try:
        with settings.open(encoding="utf-8",errors="replace") as stream:
            for line in stream:
                key, sep, value = line.partition("=")
                if sep and key.strip()=="face_layout":
                    mode = value.strip()
    except OSError:
        pass
    if mode=="individual":
        return
    if mode!="xbox":
        mode="nintendo"
    matches=[]
    for path in inputs.glob("input[0-9]*"):
        try:
            if (path/"name").read_text().strip()!=NAME:
                continue
            identity=tuple(int((path/"id"/key).read_text(),16)
                           for key in ("bustype","vendor","product","version"))
            if identity!=(3,0x2022,0x3001,0):
                continue
            if (path/"phys").read_text().strip()!="rsinput-gamepad/input0":
                return
            cap=path/"capabilities"
            matches.append(bindings(board,bitmap(cap/"key"),bitmap(cap/"abs"),mode))
        except (OSError,ValueError):
            continue
    if len(matches)!=1 or not matches[0]:
        return
    other=[line for line in env.get("SDL_GAMECONTROLLERCONFIG","").splitlines()
           if line.strip() and line.partition(",")[0].strip().lower()!=GUID]
    env["SDL_GAMECONTROLLERCONFIG"]="\n".join(other+[matches[0]])
    env["BANANA_FACE_LAYOUT"]=mode
