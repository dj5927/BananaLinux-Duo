"""Bounded private playback restart. No device access until run is called."""
from collections import deque
import time

def run(broker, plan, route, library, root, model, acquire, *, clock=time.monotonic, stop=None):
    """acquire(generation) supplies a fresh context for each playback route.

    Its context manager owns the dedicated control and command descriptors,
    a new UCM session, muted server startup and generation-specific dispatch.
    It must close the previous server and command queue on exit.
    """
    generation = 0
    recent = deque()
    while True:
        if stop is not None and stop.is_set():
            return generation
        restart = False
        with acquire(generation) as resources:
            control, commands, mixer, start, dispatch = resources
            try:
                broker.serve(plan, route, library, root, model, control,
                             commands, mixer, start, dispatch, **({} if stop is None else {"stop":stop}))
            except broker.JackTransition as exc:
                # Cleanup can sample the same transition while muting. Never
                # convert a different underlying failure into a restart.
                cause = exc.__context__
                while isinstance(cause, broker.JackTransition):
                    cause = cause.__context__
                if cause is not None:
                    raise
                restart = True
        if not restart or (stop is not None and stop.is_set()):
            return generation
        now = clock()
        while recent and now - recent[0] >= 2:
            recent.popleft()
        if len(recent) >= 3:
            raise RuntimeError('repeated jack changes, playback stopped')
        recent.append(now)
        generation += 1
