#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "scsp.h"
#include "banana-scsp-policy.h"
ScspDsp scsp_dsp={0};
static u8 ram[0x80000];
int main(){
    ScspSetDspEnabled(0);assert(!ScspGetDspEnabled());
    scsp_dsp.updated=1;assert(!BananaScspProgramActive(&scsp_dsp,ScspGetDspEnabled())&&scsp_dsp.last_step==0);
    ScspSetDspEnabled(1);assert(ScspGetDspEnabled());
    assert(!BananaScspProgramActive(&scsp_dsp,ScspGetDspEnabled()));
    union ScspDspInstruction ins={0};ins.part.ewt=1;ins.part.ewa=3;
    scsp_dsp.mpro[0]=ins.all;scsp_dsp.updated=1;
    assert(BananaScspProgramActive(&scsp_dsp,ScspGetDspEnabled())&&scsp_dsp.last_step==1);
    scsp_dsp.shift_reg=0x123400;g_dsp_prog_gen++;
    ScspDspRunSample(&scsp_dsp,scsp_dsp.last_step,ram);
    assert(scsp_dsp.efreg[3]==0x1234);
    ScspSetDspEnabled(0);
    assert(!BananaScspProgramActive(&scsp_dsp,ScspGetDspEnabled()));
    scsp_dsp.mpro[127]=ins.all;scsp_dsp.updated=1;
    ScspSetDspEnabled(1);
    assert(BananaScspProgramActive(&scsp_dsp,ScspGetDspEnabled())&&scsp_dsp.last_step==128);
    memset(scsp_dsp.mpro,0,sizeof scsp_dsp.mpro);scsp_dsp.updated=1;
    assert(!BananaScspProgramActive(&scsp_dsp,ScspGetDspEnabled())&&scsp_dsp.last_step==0);
    puts("PASS actual Pirry SCSP gate and DSP microinstruction: empty/off vs active, EFREG=0x1234, step127");
}
