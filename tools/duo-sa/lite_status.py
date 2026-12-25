"""Atomic, PID-scoped status reports to BananaFront's lower display."""
import os
from pathlib import Path
import tempfile


def report(detail, caps='quit', phase='running'):
    dest = Path('/run/banana')/('mkxp-status-'+str(os.getpid()))
    if os.getenv('BANANA_EASY_STATUS_FILE') != str(dest):
        return False
    if caps not in ('quit', 'quit,menu') or phase not in ('running', 'failed'):
        raise ValueError('unsupported status')
    if not detail.isascii() or not detail.isprintable() or len(detail) >= 64:
        raise ValueError('bad detail')
    fd, tmp = tempfile.mkstemp(dir=dest.parent, prefix='.front-status-')
    try:
        with os.fdopen(fd, 'w', encoding='ascii') as stream:
            stream.write(phase+'\n'+detail+'\nBANANA_SA_CAPS_V1:'+caps+'\n')
        os.replace(tmp, dest)
    finally:
        Path(tmp).unlink(missing_ok=True)
    return True
