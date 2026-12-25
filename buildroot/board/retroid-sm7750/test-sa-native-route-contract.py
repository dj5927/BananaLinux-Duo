#!/usr/bin/env python3
import pathlib,runpy,unittest,copy,tempfile,json
H=pathlib.Path(__file__).resolve().parent
M=runpy.run_path(str(H/"sa-native-route-contract.py"))
G=runpy.run_path(str(H.parents[2]/"tools/sm7750/sa-source-gate.py"))
class Route(unittest.TestCase):
    def args(self,m):
        p=M["MODELS"][m]
        return dict(model=m,selection=m,fdt_model=p["fdt_model"],compatible=p["compatible"],top=M["TOP"],bottom=M["BOTTOM"],top_touch=p["top_touch"],bottom_touch=p["bottom_touch"],refresh=60,engine="bananads",controller=("2022","3001"))
    def test_both_exact_never_activate(self):
        for m in M["MODELS"]:
            for engine in M["ROUTES"]:
                q=self.args(m);q["engine"]=engine;r=M["plan"](**q)
                self.assertFalse(r["runtime_admitted"]);self.assertFalse(r["physical_qualified"])
    def test_duo_120_only(self):
        d,p=M["MODELS"];q=self.args(d);q["refresh"]=120;self.assertEqual(M["plan"](**q)["refresh"],120)
        q=self.args(p);q["refresh"]=120
        with self.assertRaises(ValueError):M["plan"](**q)
    def test_negative_dimensions(self):
        d,p=M["MODELS"];base=self.args(d);alt=self.args(p)
        for key,value in [("selection",p),("fdt_model",alt["fdt_model"]),("compatible",alt["compatible"]),("top",("DSI-1",1080,1920,0,1080,1920)),("bottom",("DP-1",1280,960,0,1280,960)),("top_touch",alt["top_touch"]),("controller",("2022","3002")),("engine","drastic"),("physical_qualified",True),("full_card_master",True)]:
            q={**base,key:value}
            with self.assertRaises(ValueError):M["plan"](**q)
    def test_unknown_board(self):
        q=self.args(next(iter(M["MODELS"])));q["model"]="duolite"
        with self.assertRaises(ValueError):M["plan"](**q)
class Config(unittest.TestCase):
    def config(self,t,flags=G["FLAGS"],bad=()):
        p=pathlib.Path(t)/".config"
        p.write_text("\n".join([k+"=y" for k in flags]+['BR2_GCC_TARGET_CPU="cortex-a53"']+[k+"=y" for k in bad])+"\n")
        return p
    def test_exact_source_flags(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(len(G["cfg_identity"](self.config(t))),64)
    def test_forbidden_and_missing(self):
        with tempfile.TemporaryDirectory() as t:
            for flag in G["DENY"]:
                with self.assertRaises(ValueError):G["cfg_identity"](self.config(t,bad=(flag,)))
            for flag in G["FLAGS"]:
                with self.assertRaises(ValueError):G["cfg_identity"](self.config(t,flags=tuple(k for k in G["FLAGS"] if k!=flag)))
    def test_wrong_cpu_hook(self):
        with tempfile.TemporaryDirectory() as t:
            p=self.config(t);p.write_text(p.read_text().replace("cortex-a53","cortex-a73"))
            with self.assertRaises(ValueError):G["cfg_identity"](p)
            p=self.config(t);p.write_text(p.read_text()+'BR2_ROOTFS_OVERLAY="/tmp/forbidden"\n')
            with self.assertRaises(ValueError):G["cfg_identity"](p)
    def test_source_lock_hard_null(self):
        root=H.parents[2];lock=json.loads((root/G["LOCK"]).read_text())
        self.assertIsNone(lock["approved_source_plan_sha256"])
        self.assertIsNone(lock["approved_actual_compile_permit_sha256"])
if __name__=="__main__":unittest.main()
