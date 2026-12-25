#!/usr/bin/env python3
"""Manifest-only local staging fixtures. Never an approval or image."""
import copy,hashlib,io,json,runpy,stat,tarfile,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parents[2]/"tools/duolite/prepare-expanded-owner-manifests.py"
M=runpy.run_path(str(P))
def sha(x):return hashlib.sha256(x).hexdigest()
class Prep(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()
    def tearDown(self):self.tmp.cleanup()
    def tar(self,rows):
        p=self.root/"source.tar"
        with tarfile.open(p,"w") as t:
            for rel,mode,raw in rows:
                m=tarfile.TarInfo(rel);m.size=len(raw);m.mode=mode;t.addfile(m,io.BytesIO(raw))
        return p
    def test_exact_archive(self):
        raw=b"#!/bin/sh\n"
        with tarfile.open(self.tar([("system/rootfs/s",0o755,raw)])) as t:
            self.assertEqual(M["archive_bytes"](t,"system/rootfs/s",sha(raw),len(raw),0o755),raw)
            with self.assertRaises(ValueError):M["archive_bytes"](t,"system/rootfs/s",sha(raw),len(raw),0o644)
            with self.assertRaises(ValueError):M["archive_bytes"](t,"system/rootfs/s","a"*64,len(raw),0o755)
    def test_duplicate_archive(self):
        with tarfile.open(self.tar([("same",0o644,b"a"),("same",0o644,b"a")])) as t:
            with self.assertRaises(ValueError):M["archive_bytes"](t,"same",sha(b"a"),1,0o644)
    def test_copy_regular_exact(self):
        p=self.root/"src";p.write_bytes(b"exact");p.chmod(0o644)
        out=self.root/"out";out.mkdir()
        row=M["X"]["file_info"](p)
        M["stage_file"](out,"usr/share/file",p,row)
        self.assertEqual(M["X"]["file_info"](out/"usr/share/file"),row)
        with self.assertRaises(ValueError):M["stage_file"](out,"usr/share/file",p,row)
        p.write_bytes(b"changed")
        with self.assertRaises(ValueError):M["stage_file"](out,"usr/share/another",p,row)
    def test_copy_relative_alias(self):
        src=self.root/"src";src.symlink_to("libQt6Core.so.6.12.1")
        out=self.root/"out";out.mkdir()
        row={"kind":"symlink","mode":0o777,"target":"libQt6Core.so.6.12.1"}
        M["stage_file"](out,"usr/lib/libQt6Core.so.6",src,row)
        self.assertEqual((out/"usr/lib/libQt6Core.so.6").readlink().as_posix(),row["target"])
        row["target"]="../../../secret"
        bad=self.root/"bad";bad.symlink_to(row["target"])
        with self.assertRaises(ValueError):M["stage_file"](out,"usr/lib/escape",bad,row)
    def test_hardlink_input_refused(self):
        import os
        p=self.root/"src";p.write_bytes(b"x");p.chmod(0o644)
        os.link(p,self.root/"alias")
        out=self.root/"out";out.mkdir()
        with self.assertRaises(ValueError):M["stage_file"](out,"usr/share/file",p,M["X"]["file_info"](p))
    def test_qt_probe_marker_only(self):
        X=M["X"];marker=X["QT_WIDGET_MARKER"];h="a"*64
        base={"one":{"kind":"script"}};dirs=[]
        groups={k:{"receipt_sha256":h,"source_commits":["b"*40]} for k in X["GROUPS"]}
        fixed={"usr/bin/weston","usr/lib/libweston-14/headless-backend.so","usr/lib/weston/kiosk-shell.so",*X["BRIDGE_ELFS"],X["QT_QPA"]}
        old={k:{"group":"qt6","before":None,"after":{"kind":"file","mode":0o755,"bytes":9,"sha256":h}} for k in fixed}
        self.assertEqual(M["widget_probe"]({"qt_widget_probe":None},base,old,groups,dirs)["enabled"],False)
        new=dict(old);new[marker]={"group":"qt-widget-bridge","before":None,"after":{"kind":"file","mode":0o444,"bytes":len(X["QT_WIDGET_BYTES"]),"sha256":sha(X["QT_WIDGET_BYTES"])}}
        with self.assertRaises(ValueError):M["widget_probe"]({"qt_widget_probe":None},base,new,groups,dirs)
        root=self.root/"inert-root";root.write_bytes(b"synthetic packed candidate only")
        ident={"bytes":root.stat().st_size,"sha256":sha(root.read_bytes())}
        before=self.root/"inert-receipt.json"
        previous={"format":"duolite-current-expanded-unprofiled-root-v1","candidate_root":ident,
                  "qt_widget":{"enabled":False,"probe_sha256":None,"candidate_sha256":None},
                  "root_only":True,"no_sd_image":True,"private_ota_profile_present":False,"ota_enabled":False,
                  "public_distribution_approved":False,"physical_runtime_qualified":False,"private_component_deltas":base,
                  "expanded_components":old,"expanded_directories":dirs,"expanded_source_groups":groups}
        before.write_text(json.dumps(previous));probe=self.root/"probe.json"
        actual={"scope":"actual fixed target QEMU software compositor/Widget capture only","model":"lite","candidate":ident,"geometry":[1707,960],
                "review_sha256":h,"generation":"1"*32,"actual_three_exit_codes":[0,0,0],"actual_qpa_trace":True,
                "actual_device_open_attempts":False,"physical_scanout_qualified":False,"physical_input_qualified":False,
                "distribution_approved":False,"artifacts":{k:{"bytes":9,"sha256":h} for k in fixed},
                "observations":[{"state":state,"actual_frame_sha256":h,"actual_pixels":[[24,56,96],[216,40,60],[35,170,90],color]}
                for state,color in zip(("initial","confirm","pointer"),([42,42,42],[245,220,65],[42,42,42]))]}
        def run():
            probe.write_text(json.dumps(actual))
            plan={"qt_widget_probe":{"probe_path":str(probe),"probe_sha256":sha(probe.read_bytes()),
                  "candidate_path":str(root),"candidate_sha256":ident["sha256"],"candidate_bytes":ident["bytes"],
                  "stage1_receipt_path":str(before),"stage1_receipt_sha256":sha(before.read_bytes())}}
            return M["widget_probe"](plan,base,new,groups,dirs)
        self.assertTrue(run()["enabled"])
        actual["observations"][1]["actual_pixels"][3]=[0,0,0]
        with self.assertRaises(ValueError):run()
        actual["observations"][1]["actual_pixels"][3]=[245,220,65]
        new[next(iter(old))]=copy.deepcopy(old[next(iter(old))]);new[next(iter(old))]["after"]["sha256"]="e"*64
        with self.assertRaises(ValueError):run()
if __name__=="__main__":unittest.main()
