from pathlib import Path
import hashlib,sys,shutil
src=Path(sys.argv[1])
assert hashlib.sha256(src.read_bytes()).hexdigest()=='71b27e8861adf5a9f9ed4960b2f06bc52cde9ca0104369e5509211b1e84d9ad7'
s=src.read_text()
assert s.count('|| !owner_drop()')==1
shutil.copy2(Path(__file__).with_name('offline.h'),src.parent/'offline.h')
s=s.replace('#include "beta3-owner-devices.h"','#include "beta3-owner-devices.h"\n#include "offline.h"')
src.write_text(s.replace(' || !owner_drop()', ''') _exit(126);
        if (!dc_offline()) dprintf(2,"Dreamcast private network unavailable\\n");
        if (!owner_drop()'''))
