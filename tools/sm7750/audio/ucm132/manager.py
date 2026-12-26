"""One libasound UCM handle per ELIZA playback session."""
from ctypes import CDLL, POINTER, byref, c_char_p, c_int, c_void_p
from contextlib import contextmanager

DEVICES = ('Speaker', 'Headphones')
Strings = POINTER(c_char_p)


def require_success(code, op):
    if code < 0:
        raise OSError(-code, 'ALSA UCM ' + op)
    return code


def api():
    lib = CDLL('libasound.so.2')
    signatures = {
        'mgr_open': [POINTER(c_void_p), c_char_p],
        'mgr_close': [c_void_p],
        'set': [c_void_p, c_char_p, c_char_p],
        'get_list': [c_void_p, c_char_p, POINTER(Strings)],
        'free_list': [Strings, c_int],
    }
    for name, args in signatures.items():
        fn = getattr(lib, 'snd_use_case_' + name)
        fn.argtypes = args
        fn.restype = c_int
    return lib


class Playback:
    def __init__(self, lib, handle):
        self.lib = lib
        self.handle = handle
        self.active = False
        self.device = None

    def enabled(self):
        if not self.handle.value:
            raise RuntimeError('UCM closed')
        items = Strings()
        n = require_success(self.lib.snd_use_case_get_list(
            self.handle, b'_enadevs', byref(items)), 'get enabled')
        try:
            return tuple(items[i].decode('ascii') for i in range(n))
        finally:
            if items:
                self.lib.snd_use_case_free_list(items, n)

    def __call__(self, op, value):
        if not self.handle.value:
            raise RuntimeError('UCM closed')
        if op == '_verb' and value == 'HiFi' and not self.active:
            self.active = True
        elif op == '_enadev' and self.active and self.device is None and value in DEVICES:
            # Track a partial enable for cleanup even if ALSA returns an error.
            self.device = value
        elif op == '_disdev' and self.device is not None and self.device == value:
            pass
        elif op == '_verb' and value == 'Inactive' and self.active:
            pass
        else:
            raise ValueError('invalid playback transition')
        require_success(self.lib.snd_use_case_set(
            self.handle, op.encode('ascii'), value.encode('ascii')), op)
        if op == '_verb' and value == 'Inactive':
            self.device = None
            self.active = False
            return
        if op == '_disdev':
            self.device = None
        if self.enabled() != ((self.device,) if self.device else ()):
            raise ValueError('ALSA device selection mismatch')

    def shutdown(self):
        try:
            if self.device:
                self('_disdev', self.device)
        finally:
            if self.active:
                self('_verb', 'Inactive')


@contextmanager
def playback():
    """Use a dedicated process with the audited playback-only UCM tree."""
    lib = api()
    handle = c_void_p()
    require_success(lib.snd_use_case_mgr_open(
        byref(handle), b'ELIZA-RetroidPocket-I2S'), 'open')
    try:
        mixer = Playback(lib, handle)
        try:
            yield mixer
        finally:
            mixer.shutdown()
    finally:
        code = lib.snd_use_case_mgr_close(handle)
        handle.value = None
        require_success(code, 'close')
