#!/usr/bin/env python3
import runpy,unittest
from pathlib import Path
g=runpy.run_path(str(Path(__file__).resolve().parent/"prepare-source-witness.py"))
class SourceOnly(unittest.TestCase):
    def model(self,profile,**kw):
        d=g["MODELS"][profile]
        a=dict(profile=profile,selection=profile,fdt_model=d["fdt_model"],compatible=d["compatible"],top=g["TOP"],bottom=g["BOTTOM"],top_touch=d["top_touch"],bottom_touch=("i2c6","focaltech,ft5452"),refresh=60)
        a.update(kw);return g["model_plan"](**a)
    def test_models(self):
        for model in g["MODELS"]:
            p=self.model(model);self.assertFalse(p["runtime_admitted"]);self.assertFalse(p["compile_admitted"]);self.assertFalse(p["physical_qualified"])
    def test_cross_selection(self):
        with self.assertRaises(ValueError):self.model("retroid-duo",selection="retroid-duo-lite-plus")
    def test_wrong_fdt(self):
        with self.assertRaises(ValueError):self.model("retroid-duo-lite-plus",compatible=g["MODELS"]["retroid-duo"]["compatible"])
    def test_lite_bottom(self):
        with self.assertRaises(ValueError):self.model("retroid-duo",bottom=("DP-1",1280,960,0,1280,960))
    def test_cross_touch(self):
        with self.assertRaises(ValueError):self.model("retroid-duo-lite-plus",top_touch=g["MODELS"]["retroid-duo"]["top_touch"])
    def test_refresh(self):
        self.assertFalse(self.model("retroid-duo",refresh=120)["runtime_admitted"])
        with self.assertRaises(ValueError):self.model("retroid-duo-lite-plus",refresh=120)
    def test_master(self):
        with self.assertRaises(ValueError):self.model("retroid-duo",full_master=True)
    def test_wrong_main(self):
        with self.assertRaises(ValueError):g["guard_only"](b"int main(){}")
if __name__=="__main__":unittest.main()
