from pathlib import Path
import sys,hashlib
base=Path(sys.argv[1])
def edit(name,pin,anchor,replacement):
    p=base/name
    if hashlib.sha256(p.read_bytes()).hexdigest()!=pin:raise ValueError(name)
    text=p.read_text()
    if text.count(anchor)!=1:raise ValueError(anchor)
    p.write_text(text.replace(anchor,replacement))

(base/'trial.h').write_bytes(Path(__file__).with_name('trial.h').read_bytes())
a='static int shared_openabl_model_matches(const char *model)'
p='beta3-shared-initial-firmware.h'
edit(p,'637d79666ef2b56810953022f53f9855a94ac9b562402ce9473946f684a63fac',a,
     '#include "trial.h"\nstatic int counted158;\n'+a)
q=base/p
s=q.read_text()
a='    ok=shared_model_var_matches(data,(size_t)n,model);'
assert s.count(a)==1
q.write_text(s.replace(a,a+'\n    counted158=ok && trial158(dirfd);'))
a='    error=mount_choices(fd,&choices,ROOT,recheck_card,&d,&chosen);'
edit('init23.c','f3cd750ec6fb1a7e6eee9e0e1476adbcdd1331c8e3996084c0af5c8be3e7c522',a,
'''#if LAB_SLOT != 66
#error trial158 is only for the isolated B trial
#endif
    restrict158(counted158,&choices.first_ok);
'''+a)
