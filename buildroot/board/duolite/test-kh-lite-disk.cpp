#include "kh_lite_working_disk.h"
#include <cstdio>
#include <cstdlib>
int main(int argc,char **argv) {
    if(argc!=5)return 2;
    setenv("BANANA_KYUHACHI_LITE_SESSION","kyuhachi-lite-private-v1",1);
    setenv("BANANA_KYUHACHI_LITE_SOURCE",argv[1],1);
    setenv("BANANA_KYUHACHI_LITE_SAVE_ROOT",argv[2],1);
    setenv("BANANA_KYUHACHI_LITE_ROM_ID",argv[3],1);
    auto path=kh_lite_disk::direct_working_path(argv[4]);
    if(path.empty())return 69;
    if(kh_lite_disk::direct_working_path(argv[4])!=path)return 3;
    if(!kh_lite_disk::direct_working_path("/different/game.hdi").empty())return 4;
    std::puts(path.c_str());return 0;
}
