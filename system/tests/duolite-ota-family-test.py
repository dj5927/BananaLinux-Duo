#!/usr/bin/env python3
"""New family archive boundary and disabled development OTA (no SD operations)."""
import hashlib, io, json, os, shutil, subprocess, tarfile, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
LIB=ROOT/"system/rootfs/usr/libexec/banana"
PREFLIGHT=LIB/"duolite-ota-preflight"
VERSION="0.8.0.41-duo-alpha.1"
FAMILY=b"duolite-rgds-v1\n"
DTB="sm6125-retroid-pocket-duo-lite.dtb"

class Family(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="duolite-family-");self.d=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def archive(self,board=FAMILY,family=FAMILY,extra=None,missing=None,bad=False,version=VERSION,wrongname=False,symlink=False,duplicate=False):
        stem="banana-duolite-rgds-"+version+".update"
        path=self.d/(("banana-duolite-"+version if wrongname else stem.removesuffix(".update"))+".update.tar")
        files={"Image":b"kernel",DTB:b"dtb","rootfs.squashfs":b"squash","VERSION":(version+"\n").encode(),"board":board,"family":family}
        if missing:files.pop(missing)
        sums="".join(hashlib.sha256(data).hexdigest()+"  "+name+"\n" for name,data in files.items())
        files["sha256sums"]=sums.encode()
        if bad:files["Image"]=b"changed"
        with tarfile.open(path,"w") as tar:
            for name,data in files.items():
                m=tarfile.TarInfo(stem+"/"+name);m.size=len(data);tar.addfile(m,io.BytesIO(data))
            if extra:
                m=tarfile.TarInfo(extra);m.size=1;tar.addfile(m,io.BytesIO(b"x"))
            if symlink:
                m=tarfile.TarInfo(stem+"/shadow");m.type=tarfile.SYMTYPE;m.linkname="/etc/shadow";tar.addfile(m)
            if duplicate:
                m=tarfile.TarInfo(stem+"/Image");m.size=1;tar.addfile(m,io.BytesIO(b"x"))
        return path
    def run_preflight(self,path,ok):
        r=subprocess.run(["python3",str(PREFLIGHT),str(path)],capture_output=True,text=True)
        self.assertEqual(r.returncode==0,ok,r.stdout+r.stderr)
    def test_good(self):self.run_preflight(self.archive(),True)
    def test_exact_beta_version_and_monotonic_apply(self):
        beta=self.archive(version="0.8.0.41-beta1")
        self.run_preflight(beta,True)
        for current,ok in (("0.8.0.41-duo-alpha.6",True),("0.8.0.41-beta1",False),
                           ("0.8.0.41-beta2",False),("0.8.0.41-duo-beta.2",False)):
            result=subprocess.run(["python3",str(PREFLIGHT),str(beta),"--newer-than",current],
                                  capture_output=True,text=True)
            self.assertEqual(result.returncode==0,ok,result.stderr)
    def test_stable_after_beta(self):
        stable = self.archive(version="0.8.0.41")
        self.run_preflight(stable, True)
        for current, ok in (("0.8.0.41-beta10", True), ("0.8.0.41", False), ("0.8.0.42", False)):
            result = subprocess.run(["python3", str(PREFLIGHT), str(stable), "--newer-than", current],
                                    capture_output=True)
            self.assertEqual(result.returncode == 0, ok)

    def test_next_beta_rank_without_activation(self):
        beta=self.archive(version="0.8.0.41-beta2")
        for current,ok in (("0.8.0.41-beta1",True),("0.8.0.41-beta2",False),("0.8.0.41-beta3",False)):
            result=subprocess.run(["python3",str(PREFLIGHT),str(beta),"--newer-than",current],capture_output=True,text=True)
            self.assertEqual(result.returncode==0,ok,result.stderr)
    def test_exact_extraction_and_failed_hash_cleanup(self):
        archive=self.archive(version="0.8.0.41-beta1")
        dest=self.d/"staged"
        def extract(path,where):
            return subprocess.run(["python3",str(PREFLIGHT),str(path),"--newer-than","0.8.0.41-duo-alpha.6",
                                  "--extract",str(where)],capture_output=True,text=True)
        self.assertEqual(extract(archive,dest).returncode,0)
        self.assertEqual((dest/"Image").read_bytes(),b"kernel")
        self.assertEqual(set(p.name for p in dest.iterdir()),{"Image",DTB,"rootfs.squashfs","VERSION","board","family","sha256sums"})
        self.assertNotEqual(extract(archive,dest).returncode,0)
        self.assertEqual((dest/"Image").read_bytes(),b"kernel")
        for kwargs in ({"bad":True},{"extra":"../outside"}):
            bad=self.archive(version="0.8.0.41-beta1",**kwargs)
            other=self.d/"bad-stage"
            self.assertNotEqual(extract(bad,other).returncode,0)
            self.assertFalse(other.exists())
        self.assertFalse((self.d/"outside").exists())
    def test_foreign_version_reject(self):
        self.run_preflight(self.archive(version="0.8.0.41-beta0"),False)
        self.run_preflight(self.archive(version="0.8.0.41-beta.1"),False)
    def test_reject_old_board_even_if_family(self):self.run_preflight(self.archive(board=b"duolite\n"),False)
    def test_reject_wrong_family(self):self.run_preflight(self.archive(family=b"old\n"),False)
    def test_missing_reject(self):self.run_preflight(self.archive(missing="family"),False)
    def test_wrong_version(self):self.run_preflight(self.archive(version="0.8.0-alpha.5"),False)
    def test_bad_hash(self):self.run_preflight(self.archive(bad=True),False)
    def test_old_filename(self):self.run_preflight(self.archive(wrongname=True),False)
    def test_path_traversal(self):self.run_preflight(self.archive(extra="../system"),False)
    def test_symlink_duplicate(self):
        self.run_preflight(self.archive(symlink=True),False)
        self.run_preflight(self.archive(duplicate=True),False)
    def guard_script(self):
        f=self.d/"etc";f.mkdir();(f/"board").write_text("duolite\n");(f/"release").write_text(VERSION+"\n");(f/"update-family").write_bytes(FAMILY)
        run=self.d/"run";data=self.d/"data";run.mkdir();data.mkdir()
        s=(LIB/"update-duolite-rgds").read_text().replace("/etc/banana/",str(f)+"/")
        # Any attempt to source boot helper, access network, or install is a failure.
        s=s.replace("/usr/libexec/banana/update-duolite-boot",str(self.d/"forbidden"))
        (self.d/"forbidden").write_text("echo BOOT_HELPER_CALLED; exit 88\n")
        script=self.d/"update";script.write_text(s)
        env=dict(os.environ,BANANA_RUN=str(run),BANANA_DATA=str(data))
        return script,env,data
    def test_development_disabled(self):
        script,env,data=self.guard_script()
        for command in ("apply","switch","download","beta-login","boot-trial","install-emmc","reinstall-emmc"):
            r=subprocess.run(["sh",str(script),command,"foo"],env=env,text=True,capture_output=True)
            self.assertNotEqual(r.returncode,0);self.assertNotIn("BOOT_HELPER_CALLED",r.stdout)
        r=subprocess.run(["sh",str(script),"check"],env=env,text=True,capture_output=True)
        self.assertNotEqual(r.returncode,0);self.assertIn("state=error",r.stdout)
        self.assertTrue((data/"updates/.check-duolite-rgds").is_file())
        self.assertNotIn("BOOT_HELPER_CALLED",r.stdout)
    @staticmethod
    def release(version, *, foreign=False, draft=False, prerelease=True, duplicate=False):
        tag="v"+version
        root=("https://github.com/other/foreign/releases/download/" if foreign else
              "https://github.com/dj5927/BananaLinux-Duo/releases/download/")+tag+"/"
        names=["banana-duolite-rgds-"+version+".update.tar","SHA256SUMS-duolite-rgds.txt"]
        assets=[dict(name=n,state="uploaded",size=100,browser_download_url=root+n) for n in names]
        if duplicate: assets.append(assets[0].copy())
        return dict(tag_name=tag,draft=draft,prerelease=prerelease,assets=assets,
                    body='hello\nstate=forged "tag_name": "evil"')
    def test_real_check_beta_selection_and_bad_feed(self):
        script,env,data=self.guard_script()
        (self.d/"etc/release").write_text("0.8.0.41-duo-alpha.6\n")
        (self.d/"etc/update-enabled").write_bytes(FAMILY)
        # Fixture-only immutable markers, never system state.
        (self.d/"forbidden").write_text(":\n")
        for name in ("duo-ota-feed-policy","duolite-ota-preflight"):
            shutil.copy2(LIB/name,self.d/name)
        bin=self.d/"bin";bin.mkdir()
        curl=bin/"curl"
        curl.write_text("""#!/bin/sh
set -eu
while [ "$#" -gt 0 ]; do
  case "$1" in
    -D) shift; printf 'ETag: "fixture"\\n' > "$1" ;;
    -o) shift; cp "$FIXTURE_FEED" "$1" ;;
  esac
  shift
done
printf 200
""")
        curl.chmod(0o755)
        source=self.d/"input.json"
        env.update(PATH=str(bin)+":"+env["PATH"],FIXTURE_FEED=str(source))
        source.write_text(json.dumps([
            self.release("0.8.0.41-duo-alpha.10"),
            self.release("0.8.0.41-beta1"),
            self.release("0.8.0.41-beta2",duplicate=True),
            self.release("0.8.0.41-beta3",draft=True),
            self.release("0.8.0.41-beta4",prerelease=False),
            self.release("9.9.9-beta1",foreign=True)]))
        def check():
            return subprocess.run(["sh",str(script),"check"],env=env,text=True,capture_output=True)
        result=check()
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn("state=newer\n",result.stdout)
        self.assertIn("latest=0.8.0.41-beta1\n",result.stdout)
        self.assertIn("file=banana-duolite-rgds-0.8.0.41-beta1.update.tar\n",result.stdout)
        self.assertNotIn("\nstate=forged",result.stdout)
        cached=data/"updates/.feed-duolite-front-v2.json"; old=cached.read_bytes()
        verified=subprocess.run(["python3",str(self.d/"duo-ota-feed-policy"),str(cached),
                                 "--board","duolite","--current","0.8.0.41-duo-alpha.6","--prerelease","on",
                                 "--selection",str(data/"updates/.check-duolite-rgds")],capture_output=True,text=True)
        self.assertEqual(verified.returncode,0,verified.stderr)
        self.assertIn("file=banana-duolite-rgds-0.8.0.41-beta1.update.tar",verified.stdout)
        compact = self.release("0.8.0.41", prerelease=False)
        for asset in compact["assets"]:
            del asset["name"], asset["state"]
        source.write_text(json.dumps([compact]))
        result = check()
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("latest=0.8.0.41\n",result.stdout)
        self.assertIn("prerelease=0\n",result.stdout)
        source.write_bytes(old)
        self.assertEqual(check().returncode,0)
        source.write_text("[{ invalid json }]")
        result=check()
        self.assertNotEqual(result.returncode,0,result.stdout)
        self.assertIn("state=error",result.stdout)
        self.assertIn("last_state=newer",result.stdout)
        self.assertEqual(cached.read_bytes(),old)
        source.write_bytes(old)
        (self.d/"etc/release").write_text("0.8.0.41-beta1\n")
        result=check();self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("state=current",result.stdout)
        (data/"settings.conf").write_text("update_prerelease = off\n")
        result=check();self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("state=none",result.stdout)
    def test_exact_sd_data_mount_and_recovery_entry(self):
        mountinfo=self.d/"mountinfo"
        helper=LIB/"update-duolite-boot"
        def layout(start_a,start_b,dev,row):
            mountinfo.write_text(row+"\n")
            return subprocess.run(["sh","-c",'. "$1"; duolite_data_profile "$2" "$3" "$4" "$5"',
                               "fixture",str(helper),str(start_a),str(start_b),dev,str(mountinfo)]).returncode==0
        valid="30 20 179:4 / /data rw,noatime - exfat /dev/mmcblk0p4 rw"
        self.assertTrue(layout(557056,2654208,"179:4",valid))
        self.assertFalse(layout(1,2654208,"179:4",valid))
        self.assertFalse(layout(557056,2654208,"179:4",valid.replace("179:4","8:1")))
        self.assertFalse(layout(557056,2654208,"179:4",valid.replace("rw,noatime","ro,noatime")))
        self.assertFalse(layout(557056,2654208,"179:4",valid.replace("/ /data","/nested /data")))
        boot=self.d/"boot"; entries=boot/"loader/entries"; entries.mkdir(parents=True)
        (boot/"Image").write_bytes(b"original kernel")
        dtb=boot/"dtbs/qcom"/DTB;dtb.parent.mkdir(parents=True);dtb.write_bytes(b"original tree")
        entry=entries/"banana.conf"
        entry.write_text(f"title alpha6\nlinux /Image\ndevicetree /dtbs/qcom/{DTB}\noptions root=PARTLABEL=banana-root-a rootwait ro\n")
        original=entry.read_bytes()
        mock=self.d/"boot-helper";mock.write_text(helper.read_text().replace("/boot",str(boot)))
        result=subprocess.run(["sh","-c",'''fail(){ echo "$*" >&2; exit 1; }; boot_rw(){ :; }; boot_ro(){ :; };
             . "$1"; SLOT=a; duolite_prepare; test "$(default_slot)" = a;''',
             "fixture",str(mock)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(entry.read_bytes(),original)
        self.assertEqual((boot/"a/Image").read_bytes(),b"original kernel")
        recovery=entries/"banana-recovery.conf"
        self.assertIn("linux /a/Image",recovery.read_text())
        self.assertIn("root=PARTLABEL=banana-root-a",recovery.read_text())
        (boot/"b").mkdir(); (boot/"b/Image").write_bytes(b"new kernel")
        (boot/"b"/DTB).write_bytes(b"new tree")
        result=subprocess.run(["sh","-c",'''fail(){ echo "$*" >&2; exit 1; }; boot_rw(){ :; }; boot_ro(){ :; };
             . "$1"; SLOT=a; set_default b; test "$(default_slot)" = b;''',
            "fixture",str(mock)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("root=PARTLABEL=banana-root-b",entry.read_text())
        self.assertIn("root=PARTLABEL=banana-root-a",recovery.read_text())
        def run_slot(command, ok):
            script = 'fail(){ exit 1; }; boot_rw(){ :; }; boot_ro(){ :; }; . "$1"; ' + command
            r = subprocess.run(["sh","-c",script,"fixture",str(mock)],capture_output=True,text=True)
            self.assertEqual(r.returncode == 0, ok, r.stderr)
        run_slot("SLOT=a; duolite_invalidate b", False)
        run_slot("SLOT=b; duolite_invalidate b", False)
        self.assertEqual((boot/"b/Image").read_bytes(), b"new kernel")
        run_slot("SLOT=b; duolite_prepare b; set_default a", True)
        self.assertIn("root=PARTLABEL=banana-root-a",entry.read_text())
        self.assertIn("root=PARTLABEL=banana-root-b",recovery.read_text())
        run_slot("SLOT=a; duolite_prepare; duolite_invalidate b", True)
        self.assertFalse((boot/"b/Image").exists())
        self.assertIn("root=PARTLABEL=banana-root-a",recovery.read_text())
        run_slot("SLOT=a; set_default b", False)
        self.assertIn("root=PARTLABEL=banana-root-a",entry.read_text())
    def test_public_sealing_closed_even_without_images(self):
        package=ROOT/"tools/duolite/package-ota.py"
        result=subprocess.run(["python3",str(package),"--images",str(self.d/"missing"),
                               "--out",str(self.d/"out")],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn("public Duo OTA sealing disabled",result.stderr)
        self.assertFalse((self.d/"out").exists())
    def test_wrong_installed_family_rejects(self):
        script,env,_=self.guard_script();(self.d/"etc/update-family").write_text("other\n")
        r=subprocess.run(["sh",str(script),"apply","foo"],env=env,text=True,capture_output=True)
        self.assertNotEqual(r.returncode,0);self.assertIn("wrong hardware or family",r.stderr)
if __name__=="__main__":unittest.main(verbosity=2)
