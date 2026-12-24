#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>
#include "vdp2.h"
#include "vdp1.h"
static std::vector<unsigned> dirty;
static void changed(u32 addr){dirty.push_back(addr);}
VideoInterface_struct fake={};
extern "C" { VideoInterface_struct* VIDCore=&fake; }
int main(){
    alignas(8) static u8 ram[0x1000];Vdp2ColorRam=ram;fake.OnUpdateColorRamWord=changed;
    Vdp2Internal.ColorMode=1;
    Vdp2ColorRamWriteWord(0x10,0x1234);Vdp2ColorRamWriteWord(0x810,0xabcd);
    assert(T2ReadWord(ram,0x10)==0x1234&&T2ReadWord(ram,0x810)==0xabcd);
    Vdp2Internal.ColorMode=0;dirty.clear();
    // Lower byte unchanged but high bank differs: must still repair mirror.
    Vdp2ColorRamWriteByte(0x10,0x12);
    assert(T2ReadByte(ram,0x810)==0x12&&dirty.size()==1&&dirty[0]==0x810);
    dirty.clear();Vdp2ColorRamWriteWord(0x810,0x5678);
    assert(T2ReadWord(ram,0x10)==0x5678&&T2ReadWord(ram,0x810)==0x5678&&dirty.size()==2);
    // Cross a bank and wrap the last physical address; same word order as RG DS.
    Vdp2ColorRamWriteLong(0x7fe,0x11223344);
    assert(T2ReadWord(ram,0x7fe)==0x1122&&T2ReadWord(ram,0xffe)==0x1122);
    assert(T2ReadWord(ram,0)==0x3344&&T2ReadWord(ram,0x800)==0x3344);
    Vdp2ColorRamWriteLong(0xffe,0x98765432);
    assert(T2ReadWord(ram,0xffe)==0x9876&&T2ReadWord(ram,0x7fe)==0x9876);
    assert(T2ReadWord(ram,0)==0x5432&&T2ReadWord(ram,0x800)==0x5432);
    Vdp2Internal.ColorMode=2;dirty.clear();Vdp2ColorRamWriteLong(0x120,0x01020304);
    assert(T2ReadLong(ram,0x120)==0x01020304&&dirty.size()==1);
    dirty.clear();Vdp2ColorRamWriteLong(0xffe,0x11aa22bb);
    assert(T2ReadWord(ram,0xffe)==0x11aa&&T2ReadWord(ram,0)==0x22bb&&dirty.size()==2);
    puts("PASS actual Pirry VDP2 CRAM object: independent mode1/2, both-bank mode0, same-value repair, wrap/renderer dirty");
}
