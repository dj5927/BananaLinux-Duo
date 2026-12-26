from pathlib import Path
import json,os,runpy,sys,tempfile,time

root=Path(sys.argv[1]).resolve()
lib=root/"usr/libexec/banana"
owner=runpy.run_path(str(lib/"bf-owner-test.py"))
m=json.loads((root/owner["MARK"]).read_text())
assert not any(m[key] for key in ("physical_runtime_qualified","ota_enabled","public_distribution_approved"))
assert not (root/"etc/banana/duolite-fbneo-core-qualified.json").exists()
assert not (root/"etc/banana/duolite-fbneo-dual-qualified").exists()
for system in ("fbneo","pcengine","pcenginecd"):
    name=owner["SYSTEMS"][system][0]
    core=owner["CORE_PREFIX"]+name+"_libretro.so"
    snap=owner["immutable_snapshot"](root,system,core)
    then=time.monotonic()
    assert owner["verify_marker"](root,system,core)==name
    print("PASS complete private manifest",system,round((time.monotonic()-then)*1000,1),"ms in QEMU")
    assert owner["immutable_snapshot"](root,system,core)==snap
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp)
    code=(lib/"ra-settings.py").read_text()
    start=code.index("            src=self.data.parent/'bananafront'")
    end=code.index("            picture=read_cfg",start)
    import textwrap
    fragment=textwrap.dedent(code[start:end])
    class Stub:
        data=base/"banana"
        system="fbneo"
    for trial in (1,2):
        stage=base/str(trial)
        stage.mkdir()
        exec(fragment,dict(self=Stub(),data=stage,owner_bf=True))
        assert (stage/"fbneo-picture").is_symlink()
        layout=stage/"fbneo-picture"/"fixture"
        if trial==1:layout.write_text("2\n")
        assert layout.read_text()=="2\n"
        assert layout.resolve()==base/"bananafront/fbneo-picture/fixture"
    print("PASS persistent first-launch per-game picture directory")
