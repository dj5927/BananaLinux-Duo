"""Check the 460 ms launch chime, with the same strict stereo and xrun checks."""
from pathlib import Path
import sys
from margin import report


def ready(text):
    return check(text,launch=True)


if __name__ == '__main__':
    if len(sys.argv)!=6:
        raise SystemExit('usage: pixel.py STARTUP_DIR STOCK0 STOCK1 FAST0 FAST1')
    sys.path.insert(0,sys.argv[1])
    from check import check
    sys.exit(report(map(Path,sys.argv[2:]),ready))
