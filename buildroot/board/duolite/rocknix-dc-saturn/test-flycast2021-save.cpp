#include <cassert>
#include <cstdio>
#include <cstring>
#include <string>
#include <climits>
#include <fstream>
#include <sys/stat.h>
#include <unistd.h>
#include "banana-save-path.h"
char vmu_dir_no_slash[PATH_MAX],content_name[PATH_MAX];
unsigned per_content_vmus=0;
std::string get_writable_data_path(const std::string&);
std::string get_writable_vmu_path(const char*);
int main(int argc,char** argv) {
    assert(argc==2);
    std::string root=argv[1],bios=root+"/bios",saves=root+"/saves",d=saves+"/dreamcast",profile=d+"/flycast2021";
    assert(!mkdir(bios.c_str(),0700)&&!mkdir(saves.c_str(),0700)&&!mkdir(d.c_str(),0700)&&!mkdir(profile.c_str(),0700));
    assert(flycast_banana::directories(bios.c_str(),profile.c_str()));
    assert(!flycast_banana::directories(bios.c_str(),bios.c_str()));
    assert(!flycast_banana::directories(bios.c_str(),(bios+"/child").c_str()));
    assert(!flycast_banana::directories(nullptr,profile.c_str()));
    assert(!flycast_banana::directories(bios.c_str(),nullptr));
    const std::string title="한글 게임"; strcpy(vmu_dir_no_slash,profile.c_str());strcpy(content_name,title.c_str());
    assert(get_writable_data_path("")==profile+"/");
    assert(get_writable_data_path("dc_nvmem.bin")==profile+"/dc_nvmem.bin");
    assert(get_writable_vmu_path("A1")==profile+"/vmu_save_A1.bin");
    per_content_vmus=1;
    assert(get_writable_vmu_path("A1")==profile+"/"+title+".A1.bin");
    assert(get_writable_vmu_path("B1")==profile+"/vmu_save_B1.bin");
    per_content_vmus=2;
    assert(get_writable_vmu_path("B1")==profile+"/"+title+".B1.bin");
    assert(flycast_banana::profile(profile,title));
    const std::string flash=profile+"/dc_nvmem.bin",vm=profile+"/vmu_save_A1.bin";
    {std::ofstream out(flash,std::ios::binary);out << std::string(131072,'A');}
    {std::ofstream out(vm,std::ios::binary);out << std::string(131072,'B');}
    assert(flycast_banana::profile(profile,title));
    {std::ofstream out(vm,std::ios::binary);out << "bad";}
    assert(!flycast_banana::profile(profile,title));
    unlink(vm.c_str());assert(!symlink(flash.c_str(),vm.c_str())); assert(!flycast_banana::profile(profile,title));
    unlink(vm.c_str());assert(flycast_banana::profile(profile,title));
    assert(!symlink(profile.c_str(),(d+"/alias").c_str()));
    assert(!flycast_banana::directories(bios.c_str(),(d+"/alias").c_str()));
    assert(access((bios+"/dc_nvmem.bin").c_str(),F_OK)!=0);
    puts("PASS actual Flycast global/per-content VMU path, flash separation, missing/corrupt/linked profile fail-closed");
}
