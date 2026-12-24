#!/usr/bin/env python3
"""Host mock tests for exact applied PMI632 functions; not physical gauge/power validation."""
from pathlib import Path
import subprocess,re,sys,tempfile
if len(sys.argv) != 2:
 raise SystemExit("usage: test-pmi632-estimate.py /path/to/patched/drivers/power/supply/qcom_smbx.c")
p=Path(sys.argv[1]);s=p.read_text()
def fn(name):
 start=re.search(r'^static (?:bool|void|int) '+name+r'\(',s,re.M).start()
 end=s.index('\n}',start)+2
 return s[start:end]
stub=r'''
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
typedef int64_t s64; typedef s64 ktime_t; typedef unsigned short __le16; typedef unsigned int __le32;
#define SMB_FG_STALE_MS 60000
#define SMB_FG_RECHECK_COUNT 5
#define QG_LAST_ADC_V_DATA0 1
#define QG_S3_GOOD_OCV_V_DATA0 2
#define QG_S7_PON_OCV_V_DATA0 3
#define QG_SDAM_SOC 4
#define QG_SDAM_FULL 5
#define QG_SDAM_MAGIC 6
#define QG_SDAM_MAGIC_VALUE 7
#define SMB_FG_SEED_DISAGREE 1000
#define cpu_to_le16(x) (x)
#define cpu_to_le32(x) (x)
#define ARRAY_SIZE(a) (sizeof(a)/sizeof(a[0]))
#define devm_mutex_init(a,b) 0
#define devm_delayed_work_autocancel(a,b,c) 0
#define schedule_delayed_work(a,b) do{}while(0)
#define dev_err_probe(a,b,...) (b)

#define guard(x)
#define scoped_guard(x,y) if(1)
#define READ_ONCE(x) (x)
#define WRITE_ONCE(x,y) ((x)=(y))
#define div64_s64(a,b) ((a)/(b))
#define clamp(a,l,h) ((a)<(l)?(l):(a)>(h)?(h):(a))
#define DIV_ROUND_CLOSEST(a,b) (((a)+(b)/2)/(b))
#define dev_dbg(...) do{}while(0)
#define dev_info(...) do{}while(0)
struct batt {int charge_full_design_uah;};
struct smb_chip {struct batt *batt_info; int fg_work; void *regmap; bool fg_ready,fg_estimate_pending,fg_charging; int soc_permyriad,fg_learn_soc,fg_good_ocv_uv,charge_full_uah; s64 fg_last,fg_learn_ua_ms,fg_residue; unsigned int fg_rechecks; void *dev; int fg_lock; };
static ktime_t now;
static int live_v=4000000,live_i=-300000,rest_v=4000000,rest_i=0;static bool readfail,restfail,full;static int anchors,learned;static bool restore;static int writes;
static s64 ktime_ms_delta(ktime_t a,ktime_t b){return a-b;}
static ktime_t ktime_get_boottime(void){return now;}
static int smb_qg_read_sample(struct smb_chip*c,int r,int*v,int*i){if(r==1){if(readfail)return -1;*v=live_v;*i=live_i;}else{if(restfail)return -1;*v=rest_v;*i=rest_i;}return 0;}
static bool smb_fg_track_completion(struct smb_chip*c){return full;}
static int smb_batt_ocv(struct smb_chip*c,int v,int i){return v;}
static int smb_ocv_to_permyriad(struct smb_chip*c,int v){return v/800;}
static bool smb_fg_sdam_restore(struct smb_chip*c,int*s){*s=5000;return restore;}
static void smb_fg_sdam_restore_full(struct smb_chip*c){}
static int regmap_write(void*r,int addr,int v){writes++;return 0;}
static int regmap_bulk_write(void*r,int addr,void*v,size_t n){writes++;return 0;}
static void smb_fg_anchor(struct smb_chip*c,int soc){anchors++;if(c->fg_learn_soc>=0)learned++;c->fg_learn_soc=soc;c->fg_learn_ua_ms=0;}
'''
tests=r'''
static struct batt pack={6134000};
static struct smb_chip fresh(void){return (struct smb_chip){.fg_ready=true,.soc_permyriad=5000,.fg_learn_soc=5000,.fg_good_ocv_uv=4000000,.charge_full_uah=6134000,.fg_last=1000,.fg_learn_ua_ms=123};}
int main(void){
 struct smb_chip c=fresh(); now=11000; live_i=-300000; assert(smb_fg_update(&c)==false);assert(c.soc_permyriad==4999&&c.fg_last==now&&!c.fg_estimate_pending);
 c=fresh();now=36001000;assert(smb_fg_update(&c));assert(c.soc_permyriad==5000&&c.fg_estimate_pending&&c.fg_learn_soc==-1&&c.fg_rechecks==5&&c.fg_last==now);
 now+=2000; int before=c.soc_permyriad;smb_fg_update(&c);assert(c.fg_estimate_pending&&c.soc_permyriad<=before);
 c=fresh();c.fg_charging=true;live_i=1200000;now=36001000;assert(smb_fg_update(&c));assert(c.soc_permyriad==5000&&c.fg_estimate_pending);
 c=fresh();readfail=true;now=36001000;assert(smb_fg_update(&c));assert(c.fg_estimate_pending&&c.soc_permyriad==5000);readfail=false;
 c=fresh();now=36001000;rest_v=3920000;anchors=learned=0;assert(smb_fg_update(&c));assert(c.soc_permyriad==4900&&!c.fg_estimate_pending&&anchors==1&&learned==0);
 c=fresh();now=36001000;rest_v=3920000;anchors=learned=0;bool changed=false;assert(smb_fg_take_good_ocv(&c,&changed)&&changed);assert(c.soc_permyriad==4900&&!c.fg_estimate_pending&&learned==0);
 c=fresh();now=36001000;rest_v=4000000;full=true;assert(smb_fg_update(&c));assert(c.soc_permyriad==5000&&c.fg_estimate_pending);full=false;
 c=fresh();now=999;assert(!smb_fg_update(&c));assert(c.soc_permyriad==5000&&c.fg_last==1000);
 c=fresh();c.fg_estimate_pending=true;writes=0;smb_fg_sdam_store(&c);assert(writes==0);c.fg_estimate_pending=false;smb_fg_sdam_store(&c);assert(writes==2);
 c=(struct smb_chip){.batt_info=&pack};restore=true;rest_v=4000000;now=1000;assert(smb_fg_start(&c)==0);assert(c.fg_estimate_pending&&c.fg_good_ocv_uv==rest_v&&c.soc_permyriad==5000);assert(!smb_fg_take_good_ocv(&c,&changed));writes=0;smb_fg_sdam_store(&c);assert(writes==0);
 c=(struct smb_chip){.batt_info=&pack};restore=false;rest_v=4000000;assert(smb_fg_start(&c)==0);assert(!c.fg_estimate_pending&&c.fg_ready&&c.fg_good_ocv_uv==rest_v);
 c=(struct smb_chip){.batt_info=&pack};restore=false;restfail=true;assert(smb_fg_start(&c)==0);assert(!c.fg_ready);live_v=4000000;now+=1000;smb_fg_update(&c);assert(c.fg_ready&&c.fg_estimate_pending&&c.fg_learn_soc==-1);restfail=false;
 puts("PASS thirteen actual extracted gauge function scenarios (host mocks, no physical hardware)");
}
'''
with tempfile.TemporaryDirectory(prefix='pmi632-fixture-') as tmp:
 d=Path(tmp);q=d/'gauge-fixture.c';q.write_text(stub+'\n'.join(fn(n) for n in ('smb_fg_mark_gap','smb_fg_take_good_ocv','smb_fg_update','smb_fg_sdam_store','smb_fg_start'))+tests)
 subprocess.run(['cc','-std=gnu11','-O0','-Werror=implicit-function-declaration','-o',str(d/'gauge-fixture'),str(q)],check=True)
 subprocess.run([str(d/'gauge-fixture')],check=True)
