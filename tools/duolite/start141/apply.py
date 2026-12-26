"""Patch the exact private Lite 140 settings reader. No change to core admission."""
import hashlib
from pathlib import Path
import sys

path = Path(sys.argv[1])
if hashlib.sha256(path.read_bytes()).hexdigest() != 'f0a21e99be1f1989c87815e36dd2c069795b59b00127eb44ea034ac1d5876886':
    raise ValueError("wrong settings reader")
s = path.read_text()
old = "        self.meta=self.metadata()"
new = '''        # Only the private, preflight-verified Lite FBNeo binary has a
        # known library name. The normal full payload check, one-use receipt
        # and isolated config are still required by the launchers.
        self.defer_fbneo = (
            getattr(args,'command',None)=='prepare' and self.game and
            self.system=='fbneo' and self.core_id=='fbneo' and
            self.core==system_path('/usr/lib/libretro/fbneo_libretro.so') and
            not os.environ.get('BANANA_RA_CORE_DIRS') and
            getattr(args,'frontend',None)=='bananafront' and
            os.environ.get('BANANA_BF_PROBE_RECEIPT') and
            os.environ.get('BANANA_BF_PROBE_PID') and
            owner_bf_profile_required('bananafront',self.system,self.core_id,self.duo_lite()) and
            os.statvfs(self.core).f_flag & os.ST_RDONLY)
        self.meta={'name':'FinalBurn Neo','options':[]} if self.defer_fbneo else self.metadata()'''
assert s.count(old)==1
s=s.replace(old,new)
old = """        allowed={o['key']:o for o in self.options()}
        swan=(backend=='retroarch'"""
new = """        # No explicit options means no values to validate. Native .opt,
        # .cfg and remap snapshots are still prepared further down.
        if self.defer_fbneo and (defaults or own):
            self.meta=self.metadata()
            self.name=self.meta['name']
            self.defer_fbneo=False
        allowed={o['key']:o for o in self.options()} if not self.defer_fbneo else {}
        swan=(backend=='retroarch'"""
assert s.count(old)==1
s=s.replace(old,new)
compile(s,str(path),'exec')
path.write_text(s)
