"""Worker entry for the private ELIZA session. The caller supplies the board broker."""
from pathlib import Path
import runpy

playback_nodes=runpy.run_path(str(Path(__file__).resolve().parents[1]/'audit172/nodes.py'))['playback_nodes']

def serve(restart, broker, plan, route, library, root, board, acquire, *, stop=None, **options):
    # Node lifetime extends across jack transitions. Each generation gets
    # a fresh control fd, command channel and playback service from acquire.
    if stop is None:
        with playback_nodes(plan,root,board,**options):
            return restart.run(broker,plan,route,library,root,board,acquire)
    if stop.is_set():
        return 0
    class StoppedDiscovery(Exception):
        pass
    def delay(seconds):
        if stop.wait(seconds):
            raise StoppedDiscovery
    try:
        with playback_nodes(plan,root,board,sleep=delay,**options):
            return restart.run(broker,plan,route,library,root,board,acquire,stop=stop)
    except StoppedDiscovery:
        return 0

def start(executor, *args, **options):
    """Submit once to the owner's long-lived thread pool. Observe completion off UI."""
    return executor.submit(serve, *args, **options)
