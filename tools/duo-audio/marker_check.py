"""Match a file-backed stereo probe by frame, including the location of cuts."""
FRAMES = 12 * 960


def signature():
    value = 1
    result = bytearray()
    for _ in range(FRAMES):
        value = (value * 1664525 + 1013904223) & 0xffffffff
        result.append(value >> 31)
    return bytes(result)


EXPECTED = signature()


def check(data, level):
    if len(data) % 2:
        raise ValueError('incomplete stereo frame')
    active = [i for i in range(0, len(data), 2) if abs(abs(data[i])-level) < 80]
    if not active:
        raise ValueError('missing signal')
    first, last = active[0], active[-1]
    if last-first != 2*(len(active)-1):
        raise ValueError('interrupted signal')
    if any(abs(abs(data[i+1])-level) >= 80 for i in active):
        raise ValueError('right channel amplitude mismatch')
    observed = bytes(int(data[i+1] > 0) for i in active)
    start = EXPECTED.find(observed)
    if start < 0 or EXPECTED.find(observed, start+1) >= 0:
        raise ValueError('interior loss, duplicated frames or ambiguous signature')
    for offset, i in enumerate(active):
        want = level if ((start+offset)//24) % 2 else -level
        if abs(data[i]-want) >= 80:
            raise ValueError('left channel phase mismatch')
    if start or len(active) != FRAMES:
        raise ValueError(f'leading_loss_frames={start} trailing_loss_frames={FRAMES-start-len(active)}')
    return len(active)
