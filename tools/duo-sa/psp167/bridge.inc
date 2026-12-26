CAPS167='quit,save,load,menu,fast'
def translate167(cmd,playing):
    if not playing:return None
    if cmd==b"MENU_TOGGLE":return b"P"
    if cmd==b"FAST_FORWARD":return b"T"
    for verb,tag in ((b"SAVE_STATE ",b"S"),(b"LOAD_STATE ",b"L")):
        if len(cmd)==len(verb)+1 and cmd.startswith(verb) and cmd[-1] in b"12345":
            return tag+cmd[-1:]
    return None
def state167(packet):
    return (packet in (b'G',b'F'), 'Fast forward on' if packet==b'F' else 'Fast forward off' if packet==b'G' else 'PPSSPP')
