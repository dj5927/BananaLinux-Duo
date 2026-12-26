# SPDX-License-Identifier: Zlib
from pathlib import Path
import sys,hashlib
tree=Path(sys.argv[1])
p=tree/'src/video/dummy/SDL_bananapanels.c'
pin={'dc':'1e7754028bd68e981acdc45a35d33038e5842d8067f172de20eb1dd66242a1c1','sat':'5c78637bb8b84c0ae93e43c22dd465f4df65f37c433e6484e66d95429db236e9'}
if hashlib.sha256(p.read_bytes()).hexdigest()!=pin[tree.name]:raise ValueError(p)
s=p.read_text()
def replace(a,b):
    global s
    if s.count(a)!=1:raise ValueError(a)
    s=s.replace(a,b)
anchor='static int bp_test_present('
replace(anchor,'''/* One outstanding exact flip. No scanout writes until its event is consumed. */
static int bp_overlap_drain(void)
{
    BP_Panel *pn=&bp_p[0];
    if(bp_exact_test.failed)return -1;
    if(!bp_exact_test.pending)return 0;
    if(!banana_test_flip_ack(&bp_exact_test,bp_test_ack(bp_exact_test.token,pn->crtc),
                             &pn->front,pn->front^1))
        return SDL_SetError("overlap151: missing previous flip");
    return 0;
}
'''+anchor)
replace('    int back=pn->front^1;','    int back;')
anchor='    if(!bp_single||bp_rotation!=270||pn->w!=1080||pn->h!=1920||'
replace(anchor,'''    const char *mode=SDL_getenv("BANANA_OVERLAP151");
    const char *owner151=SDL_getenv(PORTRAIT_OWNER);
    const char *gpu151=SDL_getenv("BANANA_PORTRAIT135");
    int deferred=gl==1 && mode && !SDL_strcmp(mode,"1") && owner151 &&
        !SDL_strcmp(owner151,"1") && gpu151 && !SDL_strcmp(gpu151,"0") && !bp_compact;
    if(bp_overlap_drain()<0)return -1;
    back=pn->front^1;
'''+anchor)
anchor='    if(!banana_test_flip_ack(&bp_exact_test,bp_test_ack(token,pn->crtc),&pn->front,back))'
replace(anchor,'''    if(deferred && token>1)return 0;
'''+anchor)
replace('    if(bp_exact_test.failed || bp_exact_test.pending)return -1;', '    if(bp_overlap_drain()<0)return -1;')
replace('    if (!bp_on) return;\n    bp_wait_flips();','''    if (!bp_on) return;
#ifdef SDL_BANANA_DUOLITE
    if(bp_exact_test.pending)(void)bp_overlap_drain();
#endif
    bp_wait_flips();''')
p.write_text(s)
