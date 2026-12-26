"""One private playback session. No automatic retries or inherited volume."""
import ctypes as c
import select
import time


class JackTransition(ValueError):
    """Previously stable control reports a new, unconfirmed jack sample."""


class Monitor:
    def __init__(self, library):
        self.lib = c.CDLL(str(library.resolve(strict=True)))
        self.lib.eliza_create.argtypes = [c.c_int]
        self.lib.eliza_create.restype = c.c_void_p
        self.lib.eliza_next.argtypes = [c.c_void_p, c.c_int]
        self.lib.eliza_next.restype = c.c_int
        self.lib.eliza_destroy.argtypes = [c.c_void_p]
        self.lib.eliza_destroy.restype = None
        self.handle = None
        self.stable = False
        self.transition = False

    def read(self, fd):
        if self.transition:
            raise JackTransition("output changed during cleanup")
        if not self.handle:
            self.handle = self.lib.eliza_create(fd)
            if not self.handle:
                raise OSError('ELIZA subscription unavailable')
            first = self.lib.eliza_next(self.handle, fd)
            if first != -1:
                raise ValueError('invalid initial jack state')
            time.sleep(0.025)
        state = self.lib.eliza_next(self.handle, fd)
        if state == -1 and self.stable:
            self.transition = True
            raise JackTransition('output changed or unstable')
        if state not in (0, 1):
            raise ValueError('unstable or unavailable jack')
        self.stable = True
        return state

    def close(self):
        if self.handle:
            self.lib.eliza_destroy(self.handle)
            self.handle = None
            self.stable = False
        self.transition = False


def serve(plan, route, library, root, model, control, commands, ucm, start, dispatch, *, stop=None):
    """Use fresh dedicated FDs per session. Caller closes both on any return.

    dispatch(level) must not block. False ends the session. Never carry queued
    commands across a route change. Supply a new muted server on the next call.
    """
    if commands == control or min(control, commands) < 0:
        raise ValueError('distinct descriptors required')
    if stop is not None and stop.is_set():
        return
    poller = select.poll()
    for fd in (control, commands):
        poller.register(fd, select.POLLIN)
    monitor = Monitor(library)
    try:
        with plan.jack_reader(root, model, control, monitor.read) as sample:
            selected = sample()
            with route.session(plan, root, model, control, monitor.read,
                               ucm, start, selected) as level:
                while True:
                    if stop is not None and stop.is_set():
                        return
                    events = dict(poller.poll(25))
                    if stop is not None and stop.is_set():
                        return
                    if any(mask != select.POLLIN for mask in events.values()):
                        raise OSError('audio descriptor lost')
                    if sample() != selected:
                        raise ValueError('output changed')
                    if commands in events and not dispatch(level):
                        return
    finally:
        monitor.close()
