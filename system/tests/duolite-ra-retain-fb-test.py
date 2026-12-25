#!/usr/bin/env python3
"""Actual patch policy host fixture; no DRM device or game execution."""
import subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PATCH=ROOT/"buildroot/patches/retroarch/0017-duolite-retain-current-guest-fb.patch"
class Retain(unittest.TestCase):
    def test_actual_policy_header(self):
        text=PATCH.read_text()
        part=text.split("+++ b/gfx/common/banana-retain-fb.h\n",1)[1].split("--- a/command.c",1)[0]
        header="\n".join(line[1:] for line in part.splitlines() if line.startswith("+"))+"\n"
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"policy.h").write_text(header)
            (p/"test.c").write_text("""#include "policy.h"
#include <assert.h>
int main(void){
 assert(banana_retain_decide(false,false,5,5)==BANANA_RETAIN_STOCK);
 assert(banana_retain_decide(false,true,5,5)==BANANA_RETAIN_STOCK);
 assert(banana_retain_decide(true,true,5,5)==BANANA_RETAIN_UNCERTAIN);
 assert(banana_retain_decide(true,false,0,5)==BANANA_RETAIN_UNCERTAIN);
 assert(banana_retain_decide(true,false,5,0)==BANANA_RETAIN_UNCERTAIN);
 assert(banana_retain_decide(true,false,6,5)==BANANA_RETAIN_FOREIGN);
 assert(banana_retain_decide(true,false,5,5)==BANANA_RETAIN_CLOSE);
}
""")
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror",str(p/"test.c"),"-o",str(p/"test")],check=True)
            subprocess.run([str(p/"test")],check=True)
    def test_exact_source_order(self):
        text=PATCH.read_text()
        self.assertIn("if(drmModeCloseFB(drm->fd,guest)==0)",text)
        self.assertGreater(text.index("fb->fb_id=0"),text.index("if(drmModeCloseFB"))
        self.assertIn("if(!banana_lite_retain_guest(drm))",text)
        self.assertIn("drm->waiting_for_flip || banana_resume_waiting",text)
        self.assertIn("while(banana_resume_waiting && tries++<30)",text)
        self.assertIn("if(live!=guest)return false;",text)
        self.assertIn("if(!gfx_ctx_drm_banana_menu(false)){ok=false;break;}",text)
        self.assertIn("res->count_connectors!=1 || res->count_crtcs!=1",text)
        self.assertIn("original->count!=lease->count",text)
        self.assertIn("owner-local-test-only",text)
if __name__=="__main__":unittest.main()
