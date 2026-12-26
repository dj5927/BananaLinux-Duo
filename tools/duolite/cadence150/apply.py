# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib,sys
from pathlib import Path
src=Path(sys.argv[1])
def read(name,digest):
    data=(src/name).read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(name)
    return data.decode()
kms=read('kms.c','401b9773fce4afcccfbd6900ae73ee3d31a98cfbda570b4ab20c88e572425f6b')
main=read('main.c','72a08677337e20001b57cb8a81936a95d53b7caed68fd115afb8a6a0eef8dcac')
def replace(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b)
anchor='    if(!fbneo_dual_can_reserve(FB.t,FB.generation,epoch)) {'
kms=replace(kms,anchor,'''    /* Lite portrait only. The lower flip often arrives during this refresh.
     * Keep the original core frame until then, leaving ~4.7ms for upper
     * rendering at 60 Hz. Never publish before the matching lower ack. */
    FB.retry_wait_ms=0;
    if(!fbneo_dual_can_reserve(FB.t,FB.generation,epoch)) {
       const double start=bf_now_ms();
       if(!FB.wait_since)FB.wait_since=start;
       const double deadline=K.last_flip+12.0;
       for(unsigned i=0;i<48 && K.last_flip>0 && bf_now_ms()<deadline &&
           bf_now_ms()-FB.wait_since<50.0;i++) {
           usleep(250);
           if(fbneo_dual_epoch(FB.t,FB.generation)!=epoch){FB.wait_since=0;return 0;}
           if(fbneo_dual_can_reserve(FB.t,FB.generation,epoch))break;
       }
       FB.retry_wait_ms=bf_now_ms()-start;
    }
'''+anchor)
kms=replace(kms,'    double wait_since;','    double wait_since, retry_wait_ms;')
kms=replace(kms,'bool bf_video_commit(bool dupe)\n{','''double bf_video_lower_wait_ms(void){return FB.retry_wait_ms;}
bool bf_video_commit(bool dupe)
{
    FB.retry_wait_ms=0;''')
main=replace(main,'if (want_frame) usleep((useconds_t)(1e6 / refresh));','''if (want_frame) {
            const double remaining = 1e6 / refresh - 1000.0 * bf_video_lower_wait_ms();
            if (remaining > 0) usleep((useconds_t)remaining);
        }''')
header=(src/'video.h').read_text()
pos=header.index('bf_video_last_flip_ms(')
pos=header.rfind('\n',0,pos)+1
header=header[:pos]+'double bf_video_lower_wait_ms(void);\n'+header[pos:]
for name,data in [('video.h',header),('kms.c',kms),('main.c',main)]:
    (src/name).write_text(data)
