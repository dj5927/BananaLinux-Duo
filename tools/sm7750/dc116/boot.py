"""Only apply to the disposable private Lab115 init tree."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])
assert sha256(p.read_bytes()).hexdigest()=='a6ebd22a6d08d4d034710c22e018eb2fb3326d38971e767cd2b7bdb661014184'
s=p.read_text()
a=s.index('        if (!dc_offline())')
b=s.index('        if (!owner_drop())',a)
s=s[:a]+'''        /* The menu stays in the original namespace. Only the sandbox
           gets an isolated network. The legacy B root has no worker. */
        if (access("/etc/banana/sm7750-flycast-owner-test",F_OK)==0) {
            pid_t ui=getpid();
            pid_t worker=fork();
            if (worker<0) dprintf(2,"Dreamcast worker unavailable\\n");
            if (!worker) {
                if (!dc_offline() || !dc_bind() || !owner_drop() ||
                    prctl(PR_SET_PDEATHSIG,SIGTERM,0,0,0) || getppid()!=ui) _exit(126);
                char *const args[]={"/usr/bin/python3","-I","-B",
                    "/usr/libexec/banana/sm7750/dc/worker.py",NULL};
                char *const vars[]={"PATH=/usr/sbin:/usr/bin:/sbin:/bin","LC_ALL=C.UTF-8",
                    "HOME=/data","XDG_RUNTIME_DIR=/run/banana",NULL};
                execve(args[0],args,vars);
                _exit(126);
            }
        }
'''+s[b:]
import shutil
shutil.copy2(Path(__file__).with_name("listener.h"),p.parent/"listener.h")
p.write_text(s.replace('#include "offline.h"', '#include "offline.h"\n#include "listener.h"'))
