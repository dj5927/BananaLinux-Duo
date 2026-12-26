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
