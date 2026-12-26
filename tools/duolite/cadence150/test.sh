#!/bin/bash
set -euo pipefail
here=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d /dev/shm/cadence150.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
export TMPDIR=$tmp
cp bf140/src/{main.c,kms.c,video.h,fbneo-dual-picture.h,fbneo-dual-transport.h} "$tmp/"
python3 -B "$here/../rows149/render.py" "$tmp/fbneo-dual-picture.h"
python3 -B "$here/apply.py" "$tmp"
python3 - "$here/../../../buildroot/board/duolite/test-fbneo-producer.py" "$tmp/test.py" <<'PY'
import sys,pathlib
s=pathlib.Path(sys.argv[1]).read_text()
s=s.replace('static double now;', '''static double now,ack_at;
static int action;
static void tick(unsigned us){
 assert(us==250); now+=0.25;
 if(action && now>=ack_at){
   if(action==1)assert(fbneo_dual_displayed(FB.t,23,FB.seq,fbneo_dual_epoch(FB.t,23)));
   else fbneo_dual_set_paused(FB.t,true);
   action=0;
 }
}
#define usleep tick''')
s=s.replace('fbneo_dual_release(slot);assert(fbneo_dual_displayed(t,23,1,epoch));','''fbneo_dual_release(slot);
#ifdef SERIES
 K.last_flip=100;now=102;ack_at=108;action=1;
 assert(fbneo_split_draw(&b,false)==1 && now==108 && FB.retry_wait_ms==6);
 for(unsigned i=2;i<=60;i++){
   K.pending=(i%2)+1;
   now=100+(i-1)*16.667;
   on_flip(3,i,0,0,19,NULL);
   assert(fbneo_dual_load(&t->top_seq)==i);
   slot=fbneo_dual_take(t,23,i-1,epoch,&frame);assert(slot);
   fbneo_dual_release(slot);
   if(i==60)break;
   ack_at=now+8;now+=2;action=1;
   assert(fbneo_split_draw(&b,false)==1 && FB.pending && now>=ack_at && now<=ack_at+0.251);
 }
 puts("PASS 60 consecutive upper flips, 2ms attempt and 8ms lower acknowledgement");
 now=K.last_flip+2;
 assert(fbneo_split_draw(&b,false)==-1 && !FB.pending);
 free(t);free(b.map);return 0;
#endif
 now=108;
 assert(fbneo_dual_displayed(t,23,1,epoch));
 assert(fbneo_dual_load(&t->top_seq)==1);''')
s=s.replace('now=1;assert(fbneo_split_draw(&b,false)==-1);','''now=110;
 assert(fbneo_split_draw(&b,false)==-1 && now==120 && !FB.pending);
 assert(FB.retry_wait_ms==10 && !FB.failed);
 K.last_flip=121;now=122;ack_at=123;action=2;
 assert(fbneo_split_draw(&b,false)==0 && now==123 && !FB.pending && !FB.failed);
 fbneo_dual_set_paused(t,false);
 epoch=fbneo_dual_epoch(t,23);
 fbneo_dual_store(&t->top_epoch,epoch);
 now=140;assert(fbneo_split_draw(&b,false)==-1);''').replace('now=52;', 'now=191;')
assert 'now==108' in s and 'now==123' in s
pathlib.Path(sys.argv[2]).write_text(s)
PY
python3 -B "$tmp/test.py" "$tmp"
python3 - "$tmp/test.py" <<'PYTHON'
import sys,pathlib
p=pathlib.Path(sys.argv[1])
s=p.read_text().replace('["cc","-O2"', '["cc","-DSERIES","-O2"')
assert '-DSERIES' in s
p.write_text(s)
PYTHON
python3 -B "$tmp/test.py" "$tmp"
out=$(realpath ../lite-734*/work/out)
python3 - "$tmp/test.py" "$out/host/bin/aarch64-linux-gcc" <<'PYTHON'
import sys,pathlib
p=pathlib.Path(sys.argv[1])
s=p.read_text().replace('"cc","-DSERIES"',repr(sys.argv[2])+',"-DSERIES"').replace('"-fsanitize=undefined"','"-static"').replace('run([str(p/"test")','run(["qemu-aarch64","-cpu","cortex-a53",str(p/"test")')
assert 'qemu-aarch64' in s and sys.argv[2] in s
p.write_text(s)
PYTHON
python3 -B "$tmp/test.py" "$tmp"
echo PASS host and ARM64 cadence
