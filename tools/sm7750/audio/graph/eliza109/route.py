"""Serialized lifecycle of one private ELIZA playback route."""
from contextlib import contextmanager
from ctypes import CDLL, c_int


def jack_function(library):
    fn = CDLL(str(library.resolve(strict=True))).eliza_jack
    fn.argtypes = [c_int]
    fn.restype = c_int
    return fn


@contextmanager
def session(plan, root, model, control, read, ucm, start, requested):
    """Use the playback-only UCM tree. start returns a new muted GuardedLevel.

    ucm(operation, value) must raise on failure. start(config, pin, validate)
    owns the server until close, including cleanup on a failed startup.
    """
    device = {'speaker':'Speaker', 'headphones':'Headphones'}[requested]
    with plan.jack_reader(root, model, control, read) as jack:
        def verify():
            if jack() != requested:
                raise ValueError('jack route changed')
        verify()
        with plan.playback_config(root, model, requested) as (config, pin, validate):
            def checked(fd):
                validate(fd)
                verify()
            checked(pin)
            try:
                ucm('_verb','HiFi')
                checked(pin)
                try:
                    ucm('_enadev',device)
                    checked(pin)
                    level = start(config, pin, checked)
                    try:
                        if level.command('get') != 0:
                            raise ValueError('new route is not muted')
                        yield level
                    finally:
                        try:
                            if not level.retired:
                                level.command('set',0)
                        finally:
                            level.close()
                finally:
                    ucm('_disdev',device)
            finally:
                ucm('_verb','Inactive')


class JackMonitor:
    """One dedicated nonblocking ALSA descriptor per session. Close it on exit."""
    def __init__(self, library):
        lib = CDLL(str(library.resolve(strict=True)))
        self.subscribe = lib.eliza_subscribe
        self.changes = lib.eliza_changes
        self.read = lib.eliza_jack
        for fn in (self.subscribe, self.changes, self.read):
            fn.argtypes = [c_int]
            fn.restype = c_int

    def sample(self, fd):
        if self.changes(fd) != 0:
            raise ValueError('ELIZA route invalidated')
        state = self.read(fd)
        if self.changes(fd) != 0:
            raise ValueError('ELIZA route changed while sampling')
        return state


def watch(plan, root, model, control, monitor, ucm, start, requested,
          commands, dispatch):
    """Process jack events before menu commands. dispatch handles one ready
    command and returns False to end the session. It must not block.
    The caller owns the dedicated control and command descriptors.
    """
    import select
    if control == commands:
        raise ValueError('separate menu and control descriptors required')
    poller = select.poll()
    poller.register(control, select.POLLIN)
    poller.register(commands, select.POLLIN)
    with plan.jack_reader(root, model, control, monitor.read) as initial:
        if initial() != requested or monitor.subscribe(control) != 0:
            raise ValueError('cannot monitor requested route')
    with plan.jack_reader(root, model, control, monitor.sample) as sample:
        with session(plan, root, model, control, monitor.sample, ucm, start, requested) as level:
            while True:
                events = dict(poller.poll(250))
                if any(mask & (select.POLLHUP | select.POLLERR | select.POLLNVAL)
                       for mask in events.values()):
                    raise OSError('audio supervisor descriptor lost')
                if sample() != requested:
                    raise ValueError('jack route changed')
                if events.get(commands, 0) & select.POLLIN and not dispatch(level):
                    return
